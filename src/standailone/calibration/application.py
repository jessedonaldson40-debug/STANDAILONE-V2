"""Controlled application of approved calibration authority decisions."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.calibration.application_errors import (
    CalibrationApplicationConflictError,
    InvalidCalibrationApplicationError,
)
from standailone.calibration.authority import (
    CalibrationAuthorityDecision,
    CalibrationDecisionDisposition,
    validate_calibration_authority_decision,
)
from standailone.calibration.authority_errors import CalibrationAuthorityError
from standailone.calibration.errors import InvalidCalibrationError
from standailone.calibration.model import (
    CalibrationRevision,
    CalibrationTable,
)
from standailone.calibration.proposal_errors import CalibrationProposalError
from standailone.calibration.proposals import validate_calibration_proposal
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.quantities import QuantityValue


def _require_identifier(
    value: object,
    field_name: str,
) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise InvalidCalibrationApplicationError(f"{field_name} must be an EngineeringIdentifier.")
    return value


def _require_description(
    value: object,
) -> str | None:
    if value is None:
        return None

    if type(value) is not str or not value.strip():
        raise InvalidCalibrationApplicationError("description must be nonblank text when provided.")

    if value != value.strip():
        raise InvalidCalibrationApplicationError("description must be trimmed.")

    return value


def _flat_index(
    table: CalibrationTable,
    coordinate: tuple[int, ...],
) -> int:
    if type(coordinate) is not tuple:
        raise CalibrationApplicationConflictError(
            "Application cell coordinate must be an immutable tuple."
        )

    shape = table.definition.shape

    if len(coordinate) != len(shape):
        raise CalibrationApplicationConflictError(
            "Application cell coordinate dimensionality does not match the table."
        )

    flat_index = 0

    for index, axis_length in zip(
        coordinate,
        shape,
        strict=True,
    ):
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise CalibrationApplicationConflictError(
                "Application cell coordinates must be nonnegative integers."
            )

        if index >= axis_length:
            raise CalibrationApplicationConflictError(
                "Application cell coordinate is outside the table."
            )

        flat_index = (flat_index * axis_length) + index

    return flat_index


@dataclass(frozen=True, slots=True)
class CalibrationApplicationRecord:
    """Immutable trace connecting authority to successor calibration truth."""

    application_id: EngineeringIdentifier
    decision: CalibrationAuthorityDecision
    base_revision_id: EngineeringIdentifier
    successor_revision_id: EngineeringIdentifier

    def __post_init__(self) -> None:
        _require_identifier(self.application_id, "application_id")
        _require_identifier(self.base_revision_id, "base_revision_id")
        _require_identifier(
            self.successor_revision_id,
            "successor_revision_id",
        )

        if type(self.decision) is not CalibrationAuthorityDecision:
            raise InvalidCalibrationApplicationError(
                "decision must be a CalibrationAuthorityDecision."
            )

        if self.base_revision_id == self.successor_revision_id:
            raise InvalidCalibrationApplicationError(
                "Successor revision identity must differ from the base revision."
            )

        if self.decision.disposition is not CalibrationDecisionDisposition.APPROVED:
            raise InvalidCalibrationApplicationError(
                "Application records require an APPROVED authority decision."
            )

        try:
            validate_calibration_authority_decision(self.decision)
        except CalibrationAuthorityError as error:
            raise InvalidCalibrationApplicationError(
                "Application record requires a coherent authority decision."
            ) from error

        if self.base_revision_id != self.decision.proposal.base_revision_id:
            raise InvalidCalibrationApplicationError(
                "Application record base identity must match the governed proposal base revision."
            )


@dataclass(frozen=True, slots=True)
class CalibrationApplicationResult:
    """Immutable result of one successful authoritative state transition."""

    record: CalibrationApplicationRecord
    successor_revision: CalibrationRevision

    def __post_init__(self) -> None:
        if type(self.record) is not CalibrationApplicationRecord:
            raise InvalidCalibrationApplicationError(
                "record must be a CalibrationApplicationRecord."
            )

        if type(self.successor_revision) is not CalibrationRevision:
            raise InvalidCalibrationApplicationError(
                "successor_revision must be a CalibrationRevision."
            )

        if self.record.successor_revision_id != self.successor_revision.revision_id:
            raise InvalidCalibrationApplicationError(
                "Application record successor identity must match the successor revision."
            )

        if self.record.base_revision_id != self.successor_revision.parent_revision_id:
            raise InvalidCalibrationApplicationError(
                "Application record base identity must match successor lineage."
            )

        if self.record.decision.proposal.calibration_id != self.successor_revision.calibration_id:
            raise InvalidCalibrationApplicationError(
                "Application result calibration identity must match the governed proposal."
            )


def apply_calibration_authority_decision(
    application_id: EngineeringIdentifier,
    decision: CalibrationAuthorityDecision,
    base_revision: CalibrationRevision,
    successor_revision_id: EngineeringIdentifier,
    *,
    description: str | None = None,
) -> CalibrationApplicationResult:
    """Apply one approved decision as an atomic immutable successor transition."""

    _require_identifier(application_id, "application_id")
    _require_identifier(
        successor_revision_id,
        "successor_revision_id",
    )
    description = _require_description(description)

    if type(decision) is not CalibrationAuthorityDecision:
        raise InvalidCalibrationApplicationError("decision must be a CalibrationAuthorityDecision.")

    if type(base_revision) is not CalibrationRevision:
        raise InvalidCalibrationApplicationError("base_revision must be a CalibrationRevision.")

    if successor_revision_id == base_revision.revision_id:
        raise InvalidCalibrationApplicationError(
            "Successor revision identity must differ from the base revision."
        )

    if decision.disposition is not CalibrationDecisionDisposition.APPROVED:
        raise CalibrationApplicationConflictError(
            "Only an APPROVED calibration authority decision may be applied."
        )

    try:
        validate_calibration_authority_decision(decision)
    except CalibrationAuthorityError as error:
        raise CalibrationApplicationConflictError(
            "Authority decision is not coherent with its governed proposal and evaluation."
        ) from error

    proposal = decision.proposal

    if proposal.calibration_id != base_revision.calibration_id:
        raise CalibrationApplicationConflictError(
            "Governed proposal calibration identity does not match the supplied base revision."
        )

    if proposal.base_revision_id != base_revision.revision_id:
        raise CalibrationApplicationConflictError(
            "Governed proposal base revision does not match the supplied base revision."
        )

    try:
        validate_calibration_proposal(
            proposal,
            base_revision,
        )
    except CalibrationProposalError as error:
        raise CalibrationApplicationConflictError(
            "Governed proposal is no longer applicable to the supplied authoritative base revision."
        ) from error

    changes_by_table: dict[
        EngineeringIdentifier,
        list[tuple[int, QuantityValue]],
    ] = {}

    for change in proposal.changes:
        try:
            table = base_revision.get_table(change.address.table_id)
            table.resolve(change.address)
        except InvalidCalibrationError as error:
            raise CalibrationApplicationConflictError(
                "Governed proposal addresses a cell that cannot be resolved in the base revision."
            ) from error

        flat_index = _flat_index(
            table,
            change.address.coordinate,
        )

        changes_by_table.setdefault(
            change.address.table_id,
            [],
        ).append(
            (
                flat_index,
                change.proposed_value,
            )
        )

    successor_tables: list[CalibrationTable] = []

    for base_table in base_revision.tables:
        table_changes = changes_by_table.get(base_table.definition.table_id)

        if not table_changes:
            successor_tables.append(base_table)
            continue

        successor_values = list(base_table.values)

        for flat_index, proposed_value in table_changes:
            successor_values[flat_index] = proposed_value

        successor_tables.append(
            CalibrationTable(
                definition=base_table.definition,
                values=tuple(successor_values),
            )
        )

    successor_revision = CalibrationRevision(
        revision_id=successor_revision_id,
        calibration_id=base_revision.calibration_id,
        tables=tuple(successor_tables),
        parent_revision_id=base_revision.revision_id,
        description=description,
    )

    record = CalibrationApplicationRecord(
        application_id=application_id,
        decision=decision,
        base_revision_id=base_revision.revision_id,
        successor_revision_id=successor_revision.revision_id,
    )

    return CalibrationApplicationResult(
        record=record,
        successor_revision=successor_revision,
    )
