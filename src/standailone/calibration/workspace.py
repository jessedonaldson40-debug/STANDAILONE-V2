"""Calibration Workspace application boundary over governed calibration domain services."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from standailone.calibration.application import (
    CalibrationApplicationResult,
    apply_calibration_authority_decision,
)
from standailone.calibration.application_errors import CalibrationApplicationConflictError
from standailone.calibration.authority import (
    CalibrationAuthorityDecision,
    CalibrationDecisionDisposition,
)
from standailone.calibration.model import (
    CalibrationAxis,
    CalibrationCellAddress,
    CalibrationRevision,
    CalibrationTable,
    CalibrationTableDefinition,
)
from standailone.calibration.proposals import CalibrationCellChange, CalibrationProposal
from standailone.calibration.revision_history import CalibrationRevisionHistory
from standailone.calibration.revision_history_repository import (
    CalibrationRevisionHistoryRepository,
)
from standailone.calibration.revision_history_repository_errors import (
    InvalidCalibrationRevisionHistoryRepositoryError,
    StaleCalibrationRevisionHistoryVersionError,
)
from standailone.calibration.rules import (
    BoundedCalibrationRule,
    CalibrationRuleEvaluation,
    CalibrationRuleSet,
    RuleFindingDisposition,
    RuleSeverity,
    evaluate_calibration_proposal,
)
from standailone.domain.automotive_quantities import (
    ENGINE_SPEED,
    MANIFOLD_ABSOLUTE_PRESSURE,
    THROTTLE_POSITION,
)
from standailone.domain.automotive_units import (
    KILOPASCAL,
    PERCENT,
    REVOLUTION_PER_MINUTE,
)
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue

PROJECT_ID = EngineeringIdentifier("calibration-project", "representative-offline")
CALIBRATION_ID = EngineeringIdentifier("calibration", "representative-two-axis")
ROOT_REVISION_ID = EngineeringIdentifier("revision", "representative-r1")
TABLE_ID = EngineeringIdentifier("table", "representative-synthetic-position")
X_AXIS_ID = EngineeringIdentifier("axis", "engine-speed-rpm")
Y_AXIS_ID = EngineeringIdentifier("axis", "manifold-pressure-kpa")


class WorkspaceValidationError(RuntimeError):
    """Raised only for invalid workspace operation state."""


class CommitCoordinationConflictError(WorkspaceValidationError):
    """Raised when a request identity conflicts with different durable evidence."""


class CommitCoordinationCorruptionError(RuntimeError):
    """Raised when durable commit evidence is contradictory or incomplete."""


class CommitCoordinationIndeterminateError(RuntimeError):
    """Raised when commit outcome cannot be proven safely."""


class ProposalLifecycleState(StrEnum):
    NO_PROPOSAL = "no_proposal"
    DRAFT = "draft"
    VALIDATED = "validated"
    VALIDATION_STALE = "validation_stale"
    REJECTED = "rejected"
    DISCARDED = "discarded"
    COMMITTED = "committed"


class ValidationLifecycleState(StrEnum):
    NOT_EVALUATED = "not_evaluated"
    VALID = "valid"
    INVALID = "invalid"
    STALE = "stale"


class CommitLifecycleState(StrEnum):
    NOT_STARTED = "not_started"
    COMMITTED = "committed"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    CORRUPTION = "corruption"


class RepositoryProjectionState(StrEnum):
    AVAILABLE = "available"


@dataclass(frozen=True, slots=True)
class CellProjection:
    coordinate: tuple[int, ...]
    axis_values: tuple[str, ...]
    authoritative_value: str
    proposed_value: str
    delta: str
    absolute_delta: str
    relative_delta_percent: str | None
    state: str


@dataclass(frozen=True, slots=True)
class TableProjection:
    table_id: str
    description: str
    x_axis: str
    x_axis_unit: str
    y_axis: str
    y_axis_unit: str
    x_breakpoints: tuple[str, ...]
    y_breakpoints: tuple[str, ...]
    value_unit: str
    cells: tuple[tuple[CellProjection, ...], ...]


@dataclass(frozen=True, slots=True)
class ExplorerProjection:
    project_id: str
    project_name: str
    calibration_id: str
    revision_id: str
    table_id: str
    table_name: str


@dataclass(frozen=True, slots=True)
class ValidationFindingProjection:
    rule_id: str
    severity: str
    disposition: str
    coordinate: tuple[int, ...]
    explanation: str


@dataclass(frozen=True, slots=True)
class ValidationProjection:
    status: ValidationLifecycleState
    proposal_fingerprint: str
    evaluation_id: str | None
    evaluated_proposal_version: int | None
    validated_proposal_version: int | None
    error_count: int
    warning_count: int
    not_evaluated_count: int
    findings: tuple[ValidationFindingProjection, ...]


@dataclass(frozen=True, slots=True)
class ChangeSetProjection:
    proposal_id: str | None
    proposal_version: int
    validated_proposal_version: int | None
    parent_revision_id: str
    operation_count: int
    changed_cell_count: int
    affected_object_ids: tuple[str, ...]
    cells: tuple[tuple[str, str, str, str], ...]
    validation_status: ValidationLifecycleState
    proposal_state: ProposalLifecycleState


@dataclass(frozen=True, slots=True)
class CommitProjection:
    status: CommitLifecycleState
    request_id: str | None
    proposal_id: str | None
    proposal_version: int | None
    resulting_revision_id: str | None
    message: str | None


@dataclass(frozen=True, slots=True)
class RevisionSummaryProjection:
    revision_id: EngineeringIdentifier
    parent_revision_id: EngineeringIdentifier | None
    description: str | None


@dataclass(frozen=True, slots=True)
class ComparisonProjection:
    before_revision_id: EngineeringIdentifier
    after_revision_id: EngineeringIdentifier
    changed_cells: tuple[tuple[int, int, str, str, str], ...]


@dataclass(frozen=True, slots=True)
class WorkspaceReadModel:
    explorer: ExplorerProjection
    table: TableProjection
    change_set: ChangeSetProjection
    validation: ValidationProjection
    commit: CommitProjection
    repository_state: RepositoryProjectionState
    history: tuple[RevisionSummaryProjection, ...]
    comparison: ComparisonProjection | None


class CommitIdempotencyRepository(Protocol):
    def get_successful_commit(
        self,
        request_id: str,
        request_fingerprint: str | None = None,
    ) -> CalibrationApplicationResult | None: ...

    def remember_successful_commit(
        self,
        request_id: str,
        request_fingerprint: str,
        result: CalibrationApplicationResult,
        *,
        parent_revision_id: EngineeringIdentifier | None = None,
        result_fingerprint: str | None = None,
        commit_reason: str | None = None,
    ) -> None: ...


def representative_fixture_revision() -> CalibrationRevision:
    """Build deterministic synthetic test data; not an engine startup calibration."""

    x_axis = CalibrationAxis(
        axis_id=X_AXIS_ID,
        quantity=ENGINE_SPEED,
        breakpoints=tuple(
            QuantityValue(Decimal(value), REVOLUTION_PER_MINUTE)
            for value in ("1500", "2500", "3500")
        ),
        description="Synthetic engine-speed axis.",
    )
    y_axis = CalibrationAxis(
        axis_id=Y_AXIS_ID,
        quantity=MANIFOLD_ABSOLUTE_PRESSURE,
        breakpoints=tuple(
            QuantityValue(Decimal(value), KILOPASCAL) for value in ("50", "100", "150")
        ),
        description="Synthetic absolute manifold-pressure axis.",
    )
    definition = CalibrationTableDefinition(
        table_id=TABLE_ID,
        value_quantity=THROTTLE_POSITION,
        axes=(x_axis, y_axis),
        description="Synthetic test surface: representative numerical table fixture.",
    )
    values = tuple(
        QuantityValue(Decimal(value), PERCENT)
        for value in (
            "25",
            "35",
            "45",
            "30",
            "42",
            "55",
            "38",
            "52",
            "68",
        )
    )
    table = CalibrationTable(definition=definition, values=values)
    return CalibrationRevision(
        revision_id=ROOT_REVISION_ID,
        calibration_id=CALIBRATION_ID,
        tables=(table,),
        description="Synthetic DOMAIN-0014 offline parent revision.",
    )


def workspace_rule_set() -> CalibrationRuleSet:
    minimum = QuantityValue(Decimal("0"), PERCENT)
    maximum = QuantityValue(Decimal("100"), PERCENT)
    rule = BoundedCalibrationRule(
        rule_id=EngineeringIdentifier("calibration-rule", "synthetic-position-bounds"),
        name="Synthetic position bounds",
        quantity=THROTTLE_POSITION,
        severity=RuleSeverity.ERROR,
        rationale="The fixture uses bounded percentage values.",
        minimum=minimum,
        maximum=maximum,
    )
    return CalibrationRuleSet(
        rule_set_id=EngineeringIdentifier("calibration-rule-set", "domain-0014-fixture"),
        rules=(rule,),
        description="Deterministic fixture validation.",
    )


@dataclass(frozen=True, slots=True)
class _PendingChange:
    address: CalibrationCellAddress
    proposed_value: QuantityValue


@dataclass(frozen=True, slots=True)
class ProposedOperation:
    operation_id: str
    kind: str
    description: str
    changes: tuple[_PendingChange, ...]


class CalibrationWorkspaceService:
    """Application service with proposal state isolated from authoritative state."""

    def __init__(
        self,
        repository: CalibrationRevisionHistoryRepository,
        idempotency_repository: CommitIdempotencyRepository | None = None,
    ) -> None:
        self._repository = repository
        self._idempotency = idempotency_repository
        self._fixture = representative_fixture_revision()
        self._ensure_history()
        self._parent_revision_id = ROOT_REVISION_ID
        self._parent_revision = self._fixture
        self._operations: list[ProposedOperation] = []
        self._redo_operations: list[ProposedOperation] = []
        self._pending: dict[CalibrationCellAddress, QuantityValue] = {}
        self._validation: CalibrationRuleEvaluation | None = None
        self._validation_proposal_version: int | None = None
        self._validated_proposal_version: int | None = None
        self._proposal: CalibrationProposal | None = None
        self._proposal_version = 0
        self._proposal_state = ProposalLifecycleState.NO_PROPOSAL
        self._commit_projection = CommitProjection(
            status=CommitLifecycleState.NOT_STARTED,
            request_id=None,
            proposal_id=None,
            proposal_version=None,
            resulting_revision_id=None,
            message=None,
        )

    def _ensure_history(self) -> None:
        if self._repository.get(CALIBRATION_ID) is None:
            self._repository.establish_root(self._fixture)

    def open_revision(self, revision_id: EngineeringIdentifier) -> WorkspaceReadModel:
        versioned = self._repository.get(CALIBRATION_ID)
        if versioned is None:
            raise WorkspaceValidationError("No retained calibration history exists.")
        history = versioned.history
        revision = history.get_revision(revision_id)
        self._parent_revision_id = revision.revision_id
        self._parent_revision = revision
        self._proposal_version += 1
        self._operations = []
        self._redo_operations = []
        self._pending = {}
        self._validation = None
        self._validation_proposal_version = None
        self._validated_proposal_version = None
        self._proposal = None
        self._proposal_state = ProposalLifecycleState.NO_PROPOSAL
        self._commit_projection = CommitProjection(
            status=CommitLifecycleState.NOT_STARTED,
            request_id=None,
            proposal_id=None,
            proposal_version=None,
            resulting_revision_id=None,
            message=None,
        )
        return self.query()

    def open_table(self, table_id: EngineeringIdentifier) -> WorkspaceReadModel:
        self._parent_revision.get_table(table_id)
        return self.query()

    def begin_change_set(self) -> WorkspaceReadModel:
        if self._pending or self._operations:
            raise WorkspaceValidationError("A proposed change set is already active.")
        self._proposal_state = ProposalLifecycleState.NO_PROPOSAL
        return self.query()

    def _operation(
        self,
        kind: str,
        description: str,
        changes: tuple[_PendingChange, ...],
    ) -> None:
        if not changes:
            raise WorkspaceValidationError("Operation must affect at least one cell.")
        operation = ProposedOperation(
            operation_id=f"operation-{len(self._operations) + 1}",
            kind=kind,
            description=description,
            changes=changes,
        )
        for change in changes:
            self._pending[change.address] = change.proposed_value
        self._operations.append(operation)
        self._redo_operations = []
        self._proposal_version += 1
        self._reset_commit_projection()
        self._invalidate_validation()
        if self._validation_status() is ValidationLifecycleState.NOT_EVALUATED:
            self._proposal_state = ProposalLifecycleState.DRAFT
        elif self._validation_status() is ValidationLifecycleState.STALE:
            self._proposal_state = ProposalLifecycleState.VALIDATION_STALE

    def propose_unit_offset(
        self,
        coordinates: tuple[tuple[int, ...], ...],
        offset_percent: Decimal,
    ) -> WorkspaceReadModel:
        changes: list[_PendingChange] = []
        for coordinate in coordinates:
            address = self._address(coordinate)
            current = self._current_value(address)
            proposed = QuantityValue(
                current.magnitude + offset_percent,
                PERCENT,
            )
            changes.append(_PendingChange(address, proposed))
        self._operation(
            "engineering-unit-offset",
            f"+{offset_percent}% points",
            tuple(changes),
        )
        return self.query()

    def propose_relative_scale(
        self,
        coordinates: tuple[tuple[int, ...], ...],
        percent: Decimal,
    ) -> WorkspaceReadModel:
        changes: list[_PendingChange] = []
        factor = Decimal("1") + percent / Decimal("100")
        for coordinate in coordinates:
            address = self._address(coordinate)
            current = self._current_value(address)
            proposed = QuantityValue(current.magnitude * factor, PERCENT)
            changes.append(_PendingChange(address, proposed))
        self._operation(
            "relative-percentage-scale",
            f"{percent}% relative",
            tuple(changes),
        )
        return self.query()

    def propose_deterministic_interpolation(
        self,
        coordinates: tuple[tuple[int, ...], ...],
    ) -> WorkspaceReadModel:
        """Fill sorted 1D coordinates by linear interpolation in table-flat order."""

        if len(coordinates) < 2:
            raise WorkspaceValidationError("Interpolation requires at least two cells.")
        ordered = sorted(set(coordinates))
        if len(set(y for x, y in ordered)) != 1 and len(set(x for x, y in ordered)) != 1:
            raise WorkspaceValidationError(
                "Interpolation is supported only along one selected row or column."
            )
        horizontal = len(set(y for x, y in ordered)) == 1
        start, end = ordered[0], ordered[-1]
        start_address = self._address(start)
        end_address = self._address(end)
        start_value = self._current_value(start_address).canonical_magnitude()
        end_value = self._current_value(end_address).canonical_magnitude()
        span = end[0] - start[0] if horizontal else end[1] - start[1]
        if span == 0:
            raise WorkspaceValidationError("Interpolation endpoints must differ.")
        changes: list[_PendingChange] = []
        for coordinate in ordered:
            offset = coordinate[0] - start[0] if horizontal else coordinate[1] - start[1]
            fraction = Decimal(offset) / Decimal(span)
            magnitude = start_value + (end_value - start_value) * fraction
            changes.append(
                _PendingChange(
                    self._address(coordinate),
                    QuantityValue(magnitude, PERCENT),
                )
            )
        self._operation(
            "deterministic-linear-interpolation",
            "Linear interpolation; inclusive endpoints; row/column axis only",
            tuple(changes),
        )
        return self.query()

    def propose_deterministic_smoothing(
        self,
        coordinates: tuple[tuple[int, ...], ...],
    ) -> WorkspaceReadModel:
        """Apply a reproducible 3x3 arithmetic-neighbour average to selected cells."""

        if not coordinates:
            raise WorkspaceValidationError("Smoothing requires at least one selected cell.")
        table = self._parent_revision.get_table(TABLE_ID)
        max_x = table.definition.shape[0] - 1
        max_y = table.definition.shape[1] - 1
        changes: list[_PendingChange] = []
        for coordinate in coordinates:
            x, y = coordinate
            values: list[Decimal] = []
            for neighbour_y in range(max(0, y - 1), min(max_y, y + 1) + 1):
                for neighbour_x in range(max(0, x - 1), min(max_x, x + 1) + 1):
                    neighbour_address = CalibrationCellAddress(
                        TABLE_ID,
                        (neighbour_x, neighbour_y),
                    )
                    values.append(
                        self._pending.get(
                            neighbour_address,
                            self._current_value(neighbour_address),
                        ).canonical_magnitude()
                    )
            smoothed = sum(values, Decimal("0")) / Decimal(len(values))
            changes.append(
                _PendingChange(
                    self._address(coordinate),
                    QuantityValue(smoothed, PERCENT),
                )
            )
        self._operation(
            "deterministic-3x3-smoothing",
            "Arithmetic mean of in-domain 3x3 neighbours",
            tuple(changes),
        )
        return self.query()

    def propose_replacement(
        self,
        coordinate: tuple[int, ...],
        proposed_percent: Decimal,
    ) -> WorkspaceReadModel:
        address = self._address(coordinate)
        proposed = QuantityValue(proposed_percent, PERCENT)
        self._operation(
            "cell-replacement",
            f"Replace with {proposed_percent}%",
            (_PendingChange(address, proposed),),
        )
        return self.query()

    def undo(self) -> WorkspaceReadModel:
        if not self._operations:
            raise WorkspaceValidationError("No proposed operation can be undone.")
        operation = self._operations.pop()
        self._pending = {}
        for earlier in self._operations:
            for change in earlier.changes:
                self._pending[change.address] = change.proposed_value
        self._redo_operations.append(operation)
        self._proposal_version += 1
        self._reset_commit_projection()
        self._invalidate_validation()
        return self.query()

    def redo(self) -> WorkspaceReadModel:
        if not self._redo_operations:
            raise WorkspaceValidationError("No proposed operation can be redone.")
        operation = self._redo_operations.pop()
        for change in operation.changes:
            self._pending[change.address] = change.proposed_value
        self._operations.append(operation)
        self._proposal_version += 1
        self._reset_commit_projection()
        self._invalidate_validation()
        return self.query()

    def discard(self) -> WorkspaceReadModel:
        self._proposal_version += 1
        self._operations = []
        self._redo_operations = []
        self._pending = {}
        self._validation = None
        self._validation_proposal_version = None
        self._validated_proposal_version = None
        self._proposal = None
        self._proposal_state = ProposalLifecycleState.DISCARDED
        self._reset_commit_projection()
        return self.query()

    def validate(self) -> WorkspaceReadModel:
        if not self._pending:
            raise WorkspaceValidationError("No proposed changes exist to validate.")
        proposal = self._build_proposal()
        evaluation = evaluate_calibration_proposal(
            workspace_rule_set(),
            proposal,
            self._parent_revision,
            EngineeringIdentifier(
                "calibration-rule-evaluation",
                f"eval-{proposal.proposal_id.value}",
            ),
        )
        self._proposal = proposal
        self._validation = evaluation
        self._validation_proposal_version = self._proposal_version
        if self._validation_status() is ValidationLifecycleState.VALID:
            self._validated_proposal_version = self._proposal_version
            self._proposal_state = ProposalLifecycleState.VALIDATED
        else:
            self._proposal_state = ProposalLifecycleState.REJECTED
        return self.query()

    def commit_with_outcome(self, reason: str, request_id: str) -> WorkspaceReadModel:
        try:
            return self.commit(reason, request_id)
        except CommitCoordinationConflictError as error:
            status = CommitLifecycleState.CONFLICT
            message = str(error)
        except CommitCoordinationIndeterminateError as error:
            status = CommitLifecycleState.INDETERMINATE
            message = str(error)
        except CommitCoordinationCorruptionError as error:
            status = CommitLifecycleState.CORRUPTION
            message = str(error)
        except OSError as error:
            status = CommitLifecycleState.INDETERMINATE
            message = f"Commit persistence outcome is indeterminate: {error}"
        except InvalidCalibrationRevisionHistoryRepositoryError as error:
            status = CommitLifecycleState.CORRUPTION
            message = f"Commit evidence is invalid: {error}"
        self._commit_projection = CommitProjection(
            status=status,
            request_id=request_id,
            proposal_id=self._active_proposal_id(),
            proposal_version=self._proposal_version if self._pending else None,
            resulting_revision_id=None,
            message=message,
        )
        return self.query()

    def commit(self, reason: str, request_id: str) -> WorkspaceReadModel:
        if not reason.strip():
            raise WorkspaceValidationError("Commit reason must be nonblank.")
        if self._idempotency is not None:
            try:
                prior = self._idempotency.get_successful_commit(request_id)
            except InvalidCalibrationRevisionHistoryRepositoryError as error:
                raise CommitCoordinationCorruptionError(
                    f"Incompatible or malformed commit idempotency evidence: {error}"
                ) from error
            if prior is not None:
                return self._resolve_success_record(request_id, reason, prior)
        if (
            self._proposal is None
            or self._validation is None
            or self._validation_proposal_version != self._proposal_version
        ):
            raise WorkspaceValidationError("The exact proposal must be validated before commit.")
        if self._validation_status() is not ValidationLifecycleState.VALID:
            raise WorkspaceValidationError("Invalid proposals cannot be committed.")

        fingerprint = self._proposal_fingerprint()
        if self._idempotency is not None:
            try:
                prior = self._idempotency.get_successful_commit(request_id, fingerprint)
            except InvalidCalibrationRevisionHistoryRepositoryError as error:
                raise CommitCoordinationConflictError(
                    f"Commit request identity conflict: {error}"
                ) from error
            if prior is not None:
                return self._resolve_success_record(request_id, reason, prior)

        decision = CalibrationAuthorityDecision(
            decision_id=EngineeringIdentifier(
                "calibration-authority-decision",
                f"decision-{request_id}",
            ),
            authority_id=EngineeringIdentifier("authority", "offline-workspace-user"),
            proposal=self._proposal,
            evaluation=self._validation,
            disposition=CalibrationDecisionDisposition.APPROVED,
            rationale=reason.strip(),
        )
        versioned = self._repository.get(CALIBRATION_ID)
        if versioned is None:
            raise WorkspaceValidationError("No retained history is available.")
        successor_id = EngineeringIdentifier("revision", f"representative-{request_id}")
        try:
            expected_result = apply_calibration_authority_decision(
                EngineeringIdentifier("calibration-application", f"application-{request_id}"),
                decision,
                self._parent_revision,
                successor_id,
                description=reason.strip(),
            )
        except CalibrationApplicationConflictError as error:
            raise CommitCoordinationConflictError(
                f"Commit request conflicts with authoritative state: {error}"
            ) from error

        retained_result = self._find_application_result(successor_id)
        if retained_result is not None:
            if not self._application_results_equivalent(retained_result, expected_result):
                raise CommitCoordinationConflictError(
                    "Deterministic revision identity collision has non-equivalent durable evidence."
                )
            if self._idempotency is not None:
                try:
                    self._idempotency.remember_successful_commit(
                        request_id,
                        fingerprint,
                        retained_result,
                        parent_revision_id=self._parent_revision_id,
                        result_fingerprint=self._result_fingerprint(
                            retained_result.successor_revision
                        ),
                        commit_reason=reason.strip(),
                    )
                except (
                    OSError,
                    InvalidCalibrationRevisionHistoryRepositoryError,
                ) as error:
                    raise CommitCoordinationIndeterminateError(
                        "Matching child exists, but commit success backfill failed."
                    ) from error
            return self._open_committed_result(retained_result, request_id)

        try:
            committed = self._repository.commit_successor(
                CALIBRATION_ID,
                versioned.version,
                expected_result,
            )
        except (
            StaleCalibrationRevisionHistoryVersionError,
            CalibrationApplicationConflictError,
        ) as error:
            raise CommitCoordinationConflictError(f"Commit conflict: {error}") from error

        if self._idempotency is not None:
            self._idempotency.remember_successful_commit(
                request_id,
                fingerprint,
                expected_result,
                parent_revision_id=self._parent_revision_id,
                result_fingerprint=self._result_fingerprint(expected_result.successor_revision),
                commit_reason=reason.strip(),
            )
        committed_proposal_id = str(self._proposal.proposal_id)
        committed_proposal_version = self._proposal_version
        self._parent_revision_id = expected_result.successor_revision.revision_id
        self._parent_revision = committed.history.get_revision(self._parent_revision_id)
        self._operations = []
        self._redo_operations = []
        self._pending = {}
        self._proposal = None
        self._validation = None
        self._validation_proposal_version = None
        self._validated_proposal_version = None
        self._proposal_state = ProposalLifecycleState.COMMITTED
        self._commit_projection = CommitProjection(
            status=CommitLifecycleState.COMMITTED,
            request_id=request_id,
            proposal_id=committed_proposal_id,
            proposal_version=committed_proposal_version,
            resulting_revision_id=str(self._parent_revision_id),
            message=None,
        )
        return self.query()

    def _open_committed_result(
        self,
        result: CalibrationApplicationResult,
        request_id: str,
    ) -> WorkspaceReadModel:
        proposal_id = str(result.record.decision.proposal.proposal_id)
        proposal_version = self._proposal_version if self._pending else None
        revision_id = result.successor_revision.revision_id
        self._parent_revision_id = revision_id
        self._parent_revision = result.successor_revision
        self._operations = []
        self._redo_operations = []
        self._pending = {}
        self._proposal = None
        self._validation = None
        self._validation_proposal_version = None
        self._validated_proposal_version = None
        self._proposal_state = ProposalLifecycleState.COMMITTED
        self._commit_projection = CommitProjection(
            status=CommitLifecycleState.COMMITTED,
            request_id=request_id,
            proposal_id=proposal_id,
            proposal_version=proposal_version,
            resulting_revision_id=str(revision_id),
            message=None,
        )
        return self.query()

    def _find_application_result(
        self,
        successor_revision_id: EngineeringIdentifier,
    ) -> CalibrationApplicationResult | None:
        finder = getattr(self._repository, "find_application_result", None)
        if callable(finder):
            return finder(CALIBRATION_ID, successor_revision_id)
        raise CommitCoordinationIndeterminateError(
            "The revision-history repository cannot reconcile committed application evidence."
        )

    def _application_results_equivalent(
        self,
        first: CalibrationApplicationResult,
        second: CalibrationApplicationResult,
    ) -> bool:
        return (
            first.record.application_id == second.record.application_id
            and first.record.decision.decision_id == second.record.decision.decision_id
            and first.record.base_revision_id == second.record.base_revision_id
            and first.record.successor_revision_id == second.record.successor_revision_id
            and first.record.decision.proposal == second.record.decision.proposal
            and first.record.decision.evaluation == second.record.decision.evaluation
            and first.record.decision.rationale == second.record.decision.rationale
            and first.successor_revision == second.successor_revision
        )

    def _result_fingerprint(self, revision: CalibrationRevision) -> str:
        parts: list[str] = [str(revision.revision_id), str(revision.parent_revision_id)]
        for table in revision.tables:
            parts.append(str(table.definition.table_id))
            parts.extend(str(value.canonical_magnitude()) for value in table.values)
        return "|".join(parts)

    def _proposal_fingerprint_from_result(
        self,
        result: CalibrationApplicationResult,
    ) -> str:
        changes = result.record.decision.proposal.changes
        parts = [
            f"{change.address.coordinate}:{change.proposed_value.canonical_magnitude()}"
            for change in sorted(changes, key=lambda item: item.address.coordinate)
        ]
        return "-".join(parts) or "empty"

    def _resolve_success_record(
        self,
        request_id: str,
        reason: str,
        prior: CalibrationApplicationResult,
    ) -> WorkspaceReadModel:
        metadata_getter = getattr(self._idempotency, "get_commit_metadata", None)
        if callable(metadata_getter):
            try:
                metadata = metadata_getter(request_id)
            except InvalidCalibrationRevisionHistoryRepositoryError as error:
                raise CommitCoordinationCorruptionError(
                    f"Malformed commit idempotency evidence: {error}"
                ) from error
            if metadata is not None:
                retained_parent = metadata.get("parent_revision_id")
                retained_result_fingerprint = metadata.get("result_fingerprint")
                retained_reason = metadata.get("commit_reason")
                retained_request_fingerprint = metadata.get("fingerprint")
                expected_request_fingerprint = self._proposal_fingerprint_from_result(prior)
                if retained_request_fingerprint is not None and (
                    retained_request_fingerprint != expected_request_fingerprint
                ):
                    raise CommitCoordinationCorruptionError(
                        "Idempotency success fingerprint disagrees with the durable proposal."
                    )
                if retained_parent is not None and retained_parent != str(
                    prior.record.base_revision_id
                ):
                    raise CommitCoordinationCorruptionError(
                        "Idempotency success metadata disagrees with its child parent."
                    )
                if retained_result_fingerprint is not None and retained_result_fingerprint != (
                    self._result_fingerprint(prior.successor_revision)
                ):
                    raise CommitCoordinationCorruptionError(
                        "Idempotency success metadata disagrees with the durable result."
                    )
                if retained_reason is not None and retained_reason != reason.strip():
                    raise CommitCoordinationConflictError(
                        "Commit request identity was reused with a different commit reason."
                    )

        if self._proposal is not None:
            try:
                if self._idempotency is not None:
                    self._idempotency.get_successful_commit(
                        request_id,
                        self._proposal_fingerprint(),
                    )
            except InvalidCalibrationRevisionHistoryRepositoryError as error:
                raise CommitCoordinationConflictError(
                    f"Commit request identity conflict: {error}"
                ) from error

        if prior.record.decision.rationale != reason.strip():
            raise CommitCoordinationConflictError(
                "Commit request identity was reused with a different commit reason."
            )
        allowed_parent_ids = {
            prior.record.base_revision_id,
            prior.successor_revision.revision_id,
        }
        if self._proposal_state is ProposalLifecycleState.COMMITTED:
            if prior.successor_revision.revision_id != self._parent_revision_id:
                raise CommitCoordinationConflictError(
                    "Commit request identity was reused with a different parent revision."
                )
        elif self._proposal is not None:
            if prior.record.base_revision_id != self._parent_revision_id:
                raise CommitCoordinationConflictError(
                    "Commit request identity was reused with a different parent revision."
                )
        elif self._parent_revision_id not in allowed_parent_ids:
            raise CommitCoordinationConflictError(
                "Commit request identity was reused with a different parent revision."
            )

        successor_id = prior.successor_revision.revision_id
        expected_application_id = EngineeringIdentifier(
            "calibration-application",
            f"application-{request_id}",
        )
        expected_decision_id = EngineeringIdentifier(
            "calibration-authority-decision",
            f"decision-{request_id}",
        )
        expected_successor_id = EngineeringIdentifier(
            "revision",
            f"representative-{request_id}",
        )
        if (
            prior.record.application_id != expected_application_id
            or prior.record.decision.decision_id != expected_decision_id
            or successor_id != expected_successor_id
        ):
            raise CommitCoordinationCorruptionError(
                "Idempotency success evidence has inconsistent request identities."
            )

        durable_result = self._find_application_result(successor_id)
        if durable_result is None:
            raise CommitCoordinationCorruptionError(
                "Idempotency success references no durable child revision."
            )
        if not self._application_results_equivalent(prior, durable_result):
            raise CommitCoordinationCorruptionError(
                "Idempotency success evidence disagrees with the durable child."
            )

        return self._open_committed_result(durable_result, request_id)

    def compare(
        self,
        before_revision_id: EngineeringIdentifier,
        after_revision_id: EngineeringIdentifier,
    ) -> ComparisonProjection:
        versioned = self._repository.get(CALIBRATION_ID)
        if versioned is None:
            raise WorkspaceValidationError("No retained history exists.")
        before = versioned.history.get_revision(before_revision_id)
        after = versioned.history.get_revision(after_revision_id)
        before_table = before.get_table(TABLE_ID)
        after_table = after.get_table(TABLE_ID)
        changed: list[tuple[int, int, str, str, str]] = []
        for flat_index, (before_value, after_value) in enumerate(
            zip(before_table.values, after_table.values, strict=True)
        ):
            if before_value.canonical_magnitude() != after_value.canonical_magnitude():
                y, x = divmod(flat_index, 3)
                delta = after_value.canonical_magnitude() - before_value.canonical_magnitude()
                changed.append(
                    (
                        x,
                        y,
                        str(before_value.magnitude),
                        str(after_value.magnitude),
                        str(delta),
                    )
                )
        return ComparisonProjection(
            before_revision_id=before_revision_id,
            after_revision_id=after_revision_id,
            changed_cells=tuple(changed),
        )

    def query(self) -> WorkspaceReadModel:
        table = self._parent_revision.get_table(TABLE_ID)
        table_projection = self._table_projection(table)
        history = tuple(
            RevisionSummaryProjection(
                revision_id=revision.revision_id,
                parent_revision_id=revision.parent_revision_id,
                description=revision.description,
            )
            for revision in self._history().revisions
        )
        return WorkspaceReadModel(
            explorer=ExplorerProjection(
                project_id=str(PROJECT_ID),
                project_name="Representative Offline Project",
                calibration_id=str(CALIBRATION_ID),
                revision_id=str(self._parent_revision_id),
                table_id=str(TABLE_ID),
                table_name="Synthetic 2-Axis Position Surface",
            ),
            table=table_projection,
            change_set=self._change_set_projection(),
            validation=self._validation_projection(),
            commit=self._commit_projection,
            repository_state=RepositoryProjectionState.AVAILABLE,
            history=history,
            comparison=None,
        )

    def _active_proposal_id(self) -> str | None:
        if self._proposal is not None:
            return str(self._proposal.proposal_id)
        if self._pending:
            return str(self._build_proposal().proposal_id)
        return None

    def _reset_commit_projection(self) -> None:
        self._commit_projection = CommitProjection(
            status=CommitLifecycleState.NOT_STARTED,
            request_id=None,
            proposal_id=None,
            proposal_version=None,
            resulting_revision_id=None,
            message=None,
        )

    def _history(self) -> CalibrationRevisionHistory:
        versioned = self._repository.get(CALIBRATION_ID)
        if versioned is None:
            raise WorkspaceValidationError("No retained history exists.")
        return versioned.history

    def _address(self, coordinate: tuple[int, ...]) -> CalibrationCellAddress:
        table = self._parent_revision.get_table(TABLE_ID)
        domain_coordinate = (coordinate[1], coordinate[0]) if len(coordinate) == 2 else coordinate
        address = CalibrationCellAddress(TABLE_ID, domain_coordinate)
        table.resolve(address)
        return address

    def _current_value(self, address: CalibrationCellAddress) -> QuantityValue:
        table = self._parent_revision.get_table(TABLE_ID)
        return table.resolve(address).value

    def _build_proposal(self) -> CalibrationProposal:
        changes: list[CalibrationCellChange] = []
        evidence = EvidenceReference(
            evidence_id=EngineeringIdentifier("evidence", "domain-0014-user-operation"),
            evidence_type=EvidenceType.USER_ASSERTION,
        )
        for index, (address, proposed) in enumerate(
            sorted(
                self._pending.items(),
                key=lambda item: item[0].coordinate,
            ),
            start=1,
        ):
            authoritative = self._current_value(address)
            changes.append(
                CalibrationCellChange(
                    change_id=EngineeringIdentifier("calibration-cell-change", f"change-{index}"),
                    address=address,
                    expected_current_value=authoritative,
                    proposed_value=proposed,
                    provenance=ProvenanceKind.USER_PROVIDED,
                    evidence=(evidence,),
                )
            )
        proposal_id = EngineeringIdentifier(
            "calibration-proposal",
            f"proposal-{len(changes)}-{self._proposal_fingerprint()}",
        )
        return CalibrationProposal(
            proposal_id=proposal_id,
            calibration_id=CALIBRATION_ID,
            base_revision_id=self._parent_revision_id,
            changes=tuple(changes),
        )

    def _proposal_fingerprint(self) -> str:
        parts = []
        for address, value in sorted(
            self._pending.items(),
            key=lambda item: item[0].coordinate,
        ):
            parts.append(f"{address.coordinate}:{value.canonical_magnitude()}")
        return "-".join(parts) or "empty"

    def _invalidate_validation(self) -> None:
        self._proposal = None
        if not self._pending:
            self._proposal_state = ProposalLifecycleState.NO_PROPOSAL
        elif self._validation is not None:
            self._proposal_state = ProposalLifecycleState.VALIDATION_STALE
        else:
            self._proposal_state = ProposalLifecycleState.DRAFT

    def _validation_status(self) -> ValidationLifecycleState:
        if self._validation is None:
            return ValidationLifecycleState.NOT_EVALUATED
        if self._validation_proposal_version != self._proposal_version:
            return ValidationLifecycleState.STALE
        violations = [
            finding
            for finding in self._validation.findings
            if finding.disposition
            in (
                RuleFindingDisposition.VIOLATION,
                RuleFindingDisposition.INDETERMINATE,
            )
        ]
        return ValidationLifecycleState.INVALID if violations else ValidationLifecycleState.VALID

    def _validation_projection(self) -> ValidationProjection:
        findings = (
            tuple(
                ValidationFindingProjection(
                    rule_id=str(finding.rule_id),
                    severity=finding.severity.value,
                    disposition=finding.disposition.value,
                    coordinate=finding.address.coordinate,
                    explanation=finding.explanation,
                )
                for finding in self._validation.findings
            )
            if self._validation is not None
            else ()
        )
        error_count = sum(
            finding.severity in (RuleSeverity.ERROR.value, RuleSeverity.CRITICAL.value)
            and finding.disposition == RuleFindingDisposition.VIOLATION.value
            for finding in findings
        )
        warning_count = sum(
            finding.severity == RuleSeverity.WARNING.value
            and finding.disposition == RuleFindingDisposition.VIOLATION.value
            for finding in findings
        )
        not_evaluated_count = sum(
            finding.disposition == RuleFindingDisposition.INDETERMINATE.value
            for finding in findings
        )
        return ValidationProjection(
            self._validation_status(),
            self._proposal_fingerprint(),
            str(self._validation.evaluation_id) if self._validation is not None else None,
            self._validation_proposal_version,
            self._validated_proposal_version,
            error_count,
            warning_count,
            not_evaluated_count,
            findings,
        )

    def _change_set_projection(self) -> ChangeSetProjection:
        cells = tuple(
            (
                str(address.coordinate),
                str(self._current_value(address).magnitude),
                str(value.magnitude),
                str(
                    value.canonical_magnitude() - self._current_value(address).canonical_magnitude()
                ),
            )
            for address, value in sorted(
                self._pending.items(),
                key=lambda item: item[0].coordinate,
            )
        )
        proposal_id = self._active_proposal_id()
        return ChangeSetProjection(
            proposal_id=proposal_id,
            proposal_version=self._proposal_version,
            validated_proposal_version=self._validated_proposal_version,
            parent_revision_id=str(self._parent_revision_id),
            operation_count=len(self._operations),
            changed_cell_count=len(cells),
            affected_object_ids=(str(TABLE_ID),) if cells else (),
            cells=cells,
            validation_status=self._validation_status(),
            proposal_state=self._proposal_state,
        )

    def _table_projection(self, table: CalibrationTable) -> TableProjection:
        authoritative_table = self._parent_revision.get_table(TABLE_ID)
        x_axis = table.definition.axes[0]
        y_axis = table.definition.axes[1]
        rows: list[tuple[CellProjection, ...]] = []
        for y_index in range(table.definition.shape[1]):
            row: list[CellProjection] = []
            for x_index in range(table.definition.shape[0]):
                coordinate = (x_index, y_index)
                address = self._address(coordinate)
                authoritative = authoritative_table.resolve(address).value
                proposed = self._pending.get(address, authoritative)
                delta = proposed.canonical_magnitude() - authoritative.canonical_magnitude()
                proposed_in_authoritative_unit = proposed.convert_to(authoritative.unit)
                absolute_delta = proposed_in_authoritative_unit.magnitude - authoritative.magnitude
                state = "proposed" if address in self._pending else "authoritative"
                row.append(
                    CellProjection(
                        coordinate=coordinate,
                        axis_values=(
                            str(x_axis.breakpoints[x_index].magnitude),
                            str(y_axis.breakpoints[y_index].magnitude),
                        ),
                        authoritative_value=str(authoritative.magnitude),
                        proposed_value=str(proposed.magnitude),
                        delta=str(delta),
                        absolute_delta=str(absolute_delta),
                        relative_delta_percent=(
                            str(absolute_delta / authoritative.magnitude * Decimal("100"))
                            if authoritative.magnitude != 0
                            else None
                        ),
                        state=state,
                    )
                )
            rows.append(tuple(row))
        return TableProjection(
            table_id=str(TABLE_ID),
            description=table.definition.description or "",
            x_axis="Engine speed",
            x_axis_unit=x_axis.breakpoints[0].unit.symbol,
            y_axis="Manifold pressure",
            y_axis_unit=y_axis.breakpoints[0].unit.symbol,
            x_breakpoints=tuple(str(value.magnitude) for value in x_axis.breakpoints),
            y_breakpoints=tuple(str(value.magnitude) for value in y_axis.breakpoints),
            value_unit=table.values[0].unit.symbol,
            cells=tuple(rows),
        )
