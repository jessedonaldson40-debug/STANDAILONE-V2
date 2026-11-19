"""Immutable governed calibration cell-change proposals."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.calibration.errors import InvalidCalibrationError
from standailone.calibration.model import (
    CalibrationCellAddress,
    CalibrationRevision,
)
from standailone.calibration.proposal_errors import (
    CalibrationProposalConflictError,
    InvalidCalibrationProposalError,
)
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue


def _require_identifier(value: object, field_name: str) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise InvalidCalibrationProposalError(f"{field_name} must be an EngineeringIdentifier.")
    return value


def _require_text_tuple(values: object, field_name: str) -> tuple[str, ...]:
    if type(values) is not tuple:
        raise InvalidCalibrationProposalError(f"{field_name} must be an immutable tuple.")
    if any(
        type(value) is not str or not value.strip() or value != value.strip() for value in values
    ):
        raise InvalidCalibrationProposalError(
            f"{field_name} entries must be nonempty trimmed strings."
        )
    return values


@dataclass(frozen=True, slots=True)
class CalibrationCellChange:
    """Immutable request to replace one existing calibration-cell value."""

    change_id: EngineeringIdentifier
    address: CalibrationCellAddress
    expected_current_value: QuantityValue
    proposed_value: QuantityValue
    provenance: ProvenanceKind
    evidence: tuple[EvidenceReference, ...] = ()
    source_result_ids: tuple[EngineeringIdentifier, ...] = ()
    assumptions: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_identifier(self.change_id, "change_id")
        if type(self.address) is not CalibrationCellAddress:
            raise InvalidCalibrationProposalError("address must be a CalibrationCellAddress.")
        if type(self.expected_current_value) is not QuantityValue:
            raise InvalidCalibrationProposalError("expected_current_value must be a QuantityValue.")
        if type(self.proposed_value) is not QuantityValue:
            raise InvalidCalibrationProposalError("proposed_value must be a QuantityValue.")
        if type(self.provenance) is not ProvenanceKind:
            raise InvalidCalibrationProposalError("provenance must be a ProvenanceKind.")

        if (
            self.expected_current_value.dimension == self.proposed_value.dimension
            and self.expected_current_value.canonical_magnitude()
            == self.proposed_value.canonical_magnitude()
        ):
            raise InvalidCalibrationProposalError(
                "A calibration change must alter the physical cell value."
            )

        if type(self.evidence) is not tuple:
            raise InvalidCalibrationProposalError("evidence must be an immutable tuple.")
        if any(type(item) is not EvidenceReference for item in self.evidence):
            raise InvalidCalibrationProposalError(
                "Every evidence item must be an EvidenceReference."
            )
        if any(type(item.evidence_type) is not EvidenceType for item in self.evidence):
            raise InvalidCalibrationProposalError("Every evidence type must be an EvidenceType.")
        evidence_ids = tuple(item.evidence_id for item in self.evidence)
        if any(type(item) is not EngineeringIdentifier for item in evidence_ids):
            raise InvalidCalibrationProposalError(
                "Every evidence identity must be an EngineeringIdentifier."
            )
        if len(set(evidence_ids)) != len(evidence_ids):
            raise InvalidCalibrationProposalError(
                "Evidence identities must be unique within a change."
            )

        if type(self.source_result_ids) is not tuple:
            raise InvalidCalibrationProposalError("source_result_ids must be an immutable tuple.")
        for result_id in self.source_result_ids:
            _require_identifier(result_id, "source_result_id")
        if len(set(self.source_result_ids)) != len(self.source_result_ids):
            raise InvalidCalibrationProposalError(
                "Source-result identities must be unique within a change."
            )

        _require_text_tuple(self.assumptions, "assumptions")
        _require_text_tuple(self.notes, "notes")

        has_evidence = bool(self.evidence)
        has_source_results = bool(self.source_result_ids)
        has_measurement_evidence = any(
            item.evidence_type is EvidenceType.MEASUREMENT for item in self.evidence
        )
        has_model_run_evidence = any(
            item.evidence_type is EvidenceType.MODEL_RUN for item in self.evidence
        )

        if self.provenance is ProvenanceKind.VERIFIED and not has_evidence:
            raise InvalidCalibrationProposalError("Verified calibration changes require evidence.")
        if (
            self.provenance
            in (
                ProvenanceKind.CALCULATED,
                ProvenanceKind.INFERRED,
                ProvenanceKind.AI_PROPOSED,
            )
            and not has_evidence
            and not has_source_results
        ):
            raise InvalidCalibrationProposalError(
                f"{self.provenance.value.capitalize()} calibration changes require evidence "
                "or source results."
            )
        if self.provenance is ProvenanceKind.SIMULATED and not has_model_run_evidence:
            raise InvalidCalibrationProposalError(
                "Simulated calibration changes require model-run evidence."
            )
        if (
            self.provenance is ProvenanceKind.MEASURED
            and not has_measurement_evidence
            and not has_source_results
        ):
            raise InvalidCalibrationProposalError(
                "Measured calibration changes require measurement evidence or source results."
            )
        if (
            self.provenance
            in (
                ProvenanceKind.USER_PROVIDED,
                ProvenanceKind.MANUFACTURER_PROVIDED,
                ProvenanceKind.IMPORTED,
            )
            and not has_evidence
        ):
            raise InvalidCalibrationProposalError(
                f"{self.provenance.value.replace('_', ' ').capitalize()} calibration "
                "changes require source-artifact evidence."
            )


@dataclass(frozen=True, slots=True)
class CalibrationProposal:
    """Immutable set of cell changes against one exact calibration revision."""

    proposal_id: EngineeringIdentifier
    calibration_id: EngineeringIdentifier
    base_revision_id: EngineeringIdentifier
    changes: tuple[CalibrationCellChange, ...]

    def __post_init__(self) -> None:
        _require_identifier(self.proposal_id, "proposal_id")
        _require_identifier(self.calibration_id, "calibration_id")
        _require_identifier(self.base_revision_id, "base_revision_id")

        if type(self.changes) is not tuple or not self.changes:
            raise InvalidCalibrationProposalError("changes must be a nonempty immutable tuple.")
        if any(type(change) is not CalibrationCellChange for change in self.changes):
            raise InvalidCalibrationProposalError(
                "Every proposal member must be a CalibrationCellChange."
            )

        change_ids = tuple(change.change_id for change in self.changes)
        if len(set(change_ids)) != len(change_ids):
            raise InvalidCalibrationProposalError(
                "Change identities must be unique within a proposal."
            )

        addresses = tuple(change.address for change in self.changes)
        if len(set(addresses)) != len(addresses):
            raise InvalidCalibrationProposalError(
                "A proposal cannot target the same cell more than once."
            )


def validate_calibration_proposal(
    proposal: CalibrationProposal,
    base_revision: CalibrationRevision,
) -> None:
    """Validate all proposed changes against their exact immutable base revision."""

    if type(proposal) is not CalibrationProposal:
        raise InvalidCalibrationProposalError("proposal must be a CalibrationProposal.")
    if type(base_revision) is not CalibrationRevision:
        raise InvalidCalibrationProposalError("base_revision must be a CalibrationRevision.")

    if proposal.calibration_id != base_revision.calibration_id:
        raise CalibrationProposalConflictError(
            "Proposal calibration identity does not match the base revision."
        )
    if proposal.base_revision_id != base_revision.revision_id:
        raise CalibrationProposalConflictError(
            "Proposal base revision identity does not match the supplied revision."
        )

    for change in proposal.changes:
        try:
            table = base_revision.get_table(change.address.table_id)
            current_cell = table.resolve(change.address)
        except InvalidCalibrationError as error:
            raise InvalidCalibrationProposalError(
                "A proposal change does not address a cell in the base revision."
            ) from error

        required_dimension = table.definition.value_dimension
        if change.expected_current_value.dimension != required_dimension:
            raise InvalidCalibrationProposalError(
                "Expected-current-value dimension does not match the table."
            )
        if change.proposed_value.dimension != required_dimension:
            raise InvalidCalibrationProposalError(
                "Proposed-value dimension does not match the table."
            )
        if (
            change.expected_current_value.canonical_magnitude()
            != current_cell.value.canonical_magnitude()
        ):
            raise CalibrationProposalConflictError(
                "Expected-current-value does not match the base revision cell."
            )
