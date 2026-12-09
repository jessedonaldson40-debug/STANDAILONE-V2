"""Versioned, storage-neutral representation of retained calibration history."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, StrEnum

from standailone.calibration.application import (
    CalibrationApplicationRecord,
    CalibrationApplicationResult,
)
from standailone.calibration.authority import (
    CalibrationAuthorityDecision,
    CalibrationDecisionDisposition,
)
from standailone.calibration.history_representation_errors import (
    CalibrationHistoryCatalogCompatibilityError,
    CalibrationHistoryDomainConstructionError,
    CalibrationHistoryReconstructionError,
    CalibrationHistorySemanticDefinitionConflictError,
    InvalidCalibrationHistoryRepresentationError,
    UnsupportedCalibrationHistoryRepresentationTypeError,
    UnsupportedCalibrationHistoryRepresentationVersionError,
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
from standailone.calibration.revision_history_errors import CalibrationRevisionHistoryError
from standailone.calibration.rules import (
    BoundedCalibrationRule,
    CalibrationRuleEvaluation,
    CalibrationRuleFinding,
    CalibrationRuleSet,
    ExactCalibrationRule,
    MaximumCalibrationRule,
    MinimumCalibrationRule,
    RuleFindingDisposition,
    RuleSeverity,
    RuleValueRole,
)
from standailone.domain.automotive_quantities import (
    AUTOMOTIVE_QUANTITY_DEFINITIONS,
    AutomotiveQuantityDefinition,
)
from standailone.domain.automotive_units import AUTOMOTIVE_UNITS
from standailone.domain.errors import DomainError
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import (
    EngineeringIdentifier,
    PhysicalDimension,
    ProvenanceKind,
)
from standailone.domain.quantities import QuantityValue
from standailone.domain.semantic_types import QuantitySemanticStatus, TemperatureSemantic
from standailone.domain.units import PressureReference, UnitDefinition

REPRESENTATION_TYPE = "standailone.calibration-history"
REPRESENTATION_VERSION = 1

_CalibrationRuleValue = (
    MinimumCalibrationRule | MaximumCalibrationRule | BoundedCalibrationRule | ExactCalibrationRule
)


class CompatibilityIssueKind(StrEnum):
    """Stable categories reported while comparing embedded semantics to current catalogs."""

    EMBEDDED_UNIT_CONFLICT = "embedded-unit-conflict"
    EMBEDDED_QUANTITY_CONFLICT = "embedded-quantity-conflict"
    CURRENT_UNIT_CONFLICT = "current-unit-conflict"
    MISSING_CANONICAL_QUANTITY = "missing-canonical-quantity"
    CHANGED_CANONICAL_QUANTITY = "changed-canonical-quantity"


_ENUM_TOKENS: dict[type[Enum], dict[Enum, str]] = {
    PressureReference: {
        PressureReference.ABSOLUTE: "pressure-reference.absolute",
        PressureReference.GAUGE: "pressure-reference.gauge",
        PressureReference.DIFFERENTIAL: "pressure-reference.differential",
    },
    TemperatureSemantic: {
        TemperatureSemantic.ABSOLUTE: "temperature-semantic.absolute",
        TemperatureSemantic.DIFFERENCE: "temperature-semantic.difference",
    },
    QuantitySemanticStatus: {
        QuantitySemanticStatus.COMPLETE: "quantity-semantic-status.complete",
        QuantitySemanticStatus.REQUIRES_REFERENCE: ("quantity-semantic-status.requires-reference"),
    },
    EvidenceType: {
        EvidenceType.MEASUREMENT: "evidence-type.measurement",
        EvidenceType.DATASET: "evidence-type.dataset",
        EvidenceType.DOCUMENT: "evidence-type.document",
        EvidenceType.CALIBRATION: "evidence-type.calibration",
        EvidenceType.MODEL_RUN: "evidence-type.model-run",
        EvidenceType.TEST_RESULT: "evidence-type.test-result",
        EvidenceType.USER_ASSERTION: "evidence-type.user-assertion",
        EvidenceType.EXTERNAL_REFERENCE: "evidence-type.external-reference",
        EvidenceType.SOFTWARE_ARTIFACT: "evidence-type.software-artifact",
    },
    ProvenanceKind: {
        ProvenanceKind.MEASURED: "provenance.measured",
        ProvenanceKind.VERIFIED: "provenance.verified",
        ProvenanceKind.CALCULATED: "provenance.calculated",
        ProvenanceKind.SIMULATED: "provenance.simulated",
        ProvenanceKind.INFERRED: "provenance.inferred",
        ProvenanceKind.USER_PROVIDED: "provenance.user-provided",
        ProvenanceKind.MANUFACTURER_PROVIDED: "provenance.manufacturer-provided",
        ProvenanceKind.IMPORTED: "provenance.imported",
        ProvenanceKind.AI_PROPOSED: "provenance.ai-proposed",
        ProvenanceKind.UNKNOWN: "provenance.unknown",
    },
    RuleSeverity: {
        RuleSeverity.ADVISORY: "rule-severity.advisory",
        RuleSeverity.WARNING: "rule-severity.warning",
        RuleSeverity.ERROR: "rule-severity.error",
        RuleSeverity.CRITICAL: "rule-severity.critical",
    },
    RuleFindingDisposition: {
        RuleFindingDisposition.PASS: "rule-disposition.pass",
        RuleFindingDisposition.VIOLATION: "rule-disposition.violation",
        RuleFindingDisposition.NOT_APPLICABLE: "rule-disposition.not-applicable",
        RuleFindingDisposition.INDETERMINATE: "rule-disposition.indeterminate",
    },
    RuleValueRole: {
        RuleValueRole.AUTHORITATIVE: "rule-value-role.authoritative",
        RuleValueRole.PROPOSED: "rule-value-role.proposed",
    },
    CalibrationDecisionDisposition: {
        CalibrationDecisionDisposition.APPROVED: "decision-disposition.approved",
        CalibrationDecisionDisposition.REJECTED: "decision-disposition.rejected",
        CalibrationDecisionDisposition.DEFERRED: "decision-disposition.deferred",
    },
}
_ENUM_VALUES = {
    enum_type: {token: member for member, token in tokens.items()}
    for enum_type, tokens in _ENUM_TOKENS.items()
}


def _require_exact(value: object, expected_type: type[object], field_name: str) -> None:
    if type(value) is not expected_type:
        raise InvalidCalibrationHistoryRepresentationError(
            f"{field_name} must be exactly {expected_type.__name__}."
        )


def _require_optional(
    value: object,
    expected_type: type[object],
    field_name: str,
) -> None:
    if value is not None and type(value) is not expected_type:
        raise InvalidCalibrationHistoryRepresentationError(
            f"{field_name} must be None or exactly {expected_type.__name__}."
        )


def _require_tuple(
    value: object,
    item_type: type[object],
    field_name: str,
) -> None:
    if type(value) is not tuple or any(type(item) is not item_type for item in value):
        raise InvalidCalibrationHistoryRepresentationError(
            f"{field_name} must be an immutable tuple of {item_type.__name__} values."
        )


def _require_text(value: object, field_name: str, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if type(value) is not str:
        raise InvalidCalibrationHistoryRepresentationError(f"{field_name} must be a string.")


def _require_finite_decimal(value: object, field_name: str) -> None:
    if type(value) is not Decimal or not value.is_finite():
        raise InvalidCalibrationHistoryRepresentationError(
            f"{field_name} must be a finite Decimal."
        )


def _enum_token(value: Enum) -> str:
    try:
        return _ENUM_TOKENS[type(value)][value]
    except KeyError as error:
        raise InvalidCalibrationHistoryRepresentationError(
            f"Unsupported enum value for {type(value).__name__}."
        ) from error


def _enum_from_token[EnumType: Enum](enum_type: type[EnumType], token: str) -> EnumType:
    try:
        member = _ENUM_VALUES[enum_type][token]
    except KeyError as error:
        raise InvalidCalibrationHistoryRepresentationError(
            f"Unsupported {enum_type.__name__} representation token: {token!r}."
        ) from error
    if not isinstance(member, enum_type):
        raise InvalidCalibrationHistoryRepresentationError(
            f"Unsupported {enum_type.__name__} representation token: {token!r}."
        )
    return member


@dataclass(frozen=True, slots=True)
class EngineeringIdentifierRepresentation:
    """Namespaced engineering identity without Python object identity."""

    namespace: str
    value: str

    def __post_init__(self) -> None:
        _require_exact(self.namespace, str, "namespace")
        _require_exact(self.value, str, "value")
        if (
            not self.namespace
            or self.namespace != self.namespace.strip()
            or any(character.isspace() for character in self.namespace)
        ):
            raise InvalidCalibrationHistoryRepresentationError(
                "Identifier namespace must be nonempty, trimmed, and contain no whitespace."
            )
        if not self.value or self.value != self.value.strip():
            raise InvalidCalibrationHistoryRepresentationError(
                "Identifier value must be nonempty and trimmed."
            )


@dataclass(frozen=True, slots=True)
class PhysicalDimensionRepresentation:
    """Integer exponent vector over the domain's physical base dimensions."""

    length: int
    mass: int
    time: int
    electric_current: int
    thermodynamic_temperature: int
    amount_of_substance: int
    luminous_intensity: int
    angle: int

    def __post_init__(self) -> None:
        for field_name in (
            "length",
            "mass",
            "time",
            "electric_current",
            "thermodynamic_temperature",
            "amount_of_substance",
            "luminous_intensity",
            "angle",
        ):
            _require_exact(getattr(self, field_name), int, field_name)


@dataclass(frozen=True, slots=True)
class UnitDefinitionRepresentation:
    """Self-describing unit identity, dimension, scale, and affine offset."""

    unit_id: EngineeringIdentifierRepresentation
    symbol: str
    dimension: PhysicalDimensionRepresentation
    scale_to_canonical: Decimal
    offset_to_canonical: Decimal

    def __post_init__(self) -> None:
        _require_exact(self.unit_id, EngineeringIdentifierRepresentation, "unit_id")
        _require_exact(self.symbol, str, "symbol")
        _require_exact(self.dimension, PhysicalDimensionRepresentation, "dimension")
        _require_finite_decimal(self.scale_to_canonical, "scale_to_canonical")
        _require_finite_decimal(self.offset_to_canonical, "offset_to_canonical")


@dataclass(frozen=True, slots=True)
class AutomotiveQuantityDefinitionRepresentation:
    """Complete embedded automotive quantity semantics and typed qualifiers."""

    quantity_id: EngineeringIdentifierRepresentation
    dimension: PhysicalDimensionRepresentation
    canonical_unit: UnitDefinitionRepresentation
    preferred_display_unit: UnitDefinitionRepresentation
    description: str
    pressure_reference_token: str | None
    temperature_semantic_token: str | None
    semantic_status_token: str

    def __post_init__(self) -> None:
        _require_exact(self.quantity_id, EngineeringIdentifierRepresentation, "quantity_id")
        _require_exact(self.dimension, PhysicalDimensionRepresentation, "dimension")
        _require_exact(self.canonical_unit, UnitDefinitionRepresentation, "canonical_unit")
        _require_exact(
            self.preferred_display_unit,
            UnitDefinitionRepresentation,
            "preferred_display_unit",
        )
        _require_exact(self.description, str, "description")
        _require_text(self.pressure_reference_token, "pressure_reference_token", optional=True)
        _require_text(
            self.temperature_semantic_token,
            "temperature_semantic_token",
            optional=True,
        )
        _require_exact(self.semantic_status_token, str, "semantic_status_token")


@dataclass(frozen=True, slots=True)
class QuantityValueRepresentation:
    """Finite Decimal magnitude paired with its complete embedded unit."""

    magnitude: Decimal
    unit: UnitDefinitionRepresentation

    def __post_init__(self) -> None:
        _require_finite_decimal(self.magnitude, "magnitude")
        _require_exact(self.unit, UnitDefinitionRepresentation, "unit")


@dataclass(frozen=True, slots=True)
class EvidenceReferenceRepresentation:
    """Retained evidence reference fields without interpreting content hashes."""

    evidence_id: EngineeringIdentifierRepresentation
    evidence_type_token: str
    content_hash: str | None
    locator: str | None
    description: str | None

    def __post_init__(self) -> None:
        _require_exact(self.evidence_id, EngineeringIdentifierRepresentation, "evidence_id")
        _require_exact(self.evidence_type_token, str, "evidence_type_token")
        _require_text(self.content_hash, "content_hash", optional=True)
        _require_text(self.locator, "locator", optional=True)
        _require_text(self.description, "description", optional=True)


@dataclass(frozen=True, slots=True)
class CalibrationCellAddressRepresentation:
    """Table identity and ordered integer coordinate for one calibration cell."""

    table_id: EngineeringIdentifierRepresentation
    coordinate: tuple[int, ...]

    def __post_init__(self) -> None:
        _require_exact(self.table_id, EngineeringIdentifierRepresentation, "table_id")
        if type(self.coordinate) is not tuple or any(
            type(item) is not int for item in self.coordinate
        ):
            raise InvalidCalibrationHistoryRepresentationError(
                "coordinate must be an immutable tuple of integers."
            )


@dataclass(frozen=True, slots=True)
class CalibrationAxisRepresentation:
    """Ordered engineering axis definition and breakpoint values."""

    axis_id: EngineeringIdentifierRepresentation
    quantity: AutomotiveQuantityDefinitionRepresentation
    breakpoints: tuple[QuantityValueRepresentation, ...]
    description: str | None

    def __post_init__(self) -> None:
        _require_exact(self.axis_id, EngineeringIdentifierRepresentation, "axis_id")
        _require_exact(
            self.quantity,
            AutomotiveQuantityDefinitionRepresentation,
            "quantity",
        )
        _require_tuple(self.breakpoints, QuantityValueRepresentation, "breakpoints")
        _require_text(self.description, "description", optional=True)


@dataclass(frozen=True, slots=True)
class CalibrationTableDefinitionRepresentation:
    """Table identity, value semantics, axis order, and optional description."""

    table_id: EngineeringIdentifierRepresentation
    value_quantity: AutomotiveQuantityDefinitionRepresentation
    axes: tuple[CalibrationAxisRepresentation, ...]
    description: str | None

    def __post_init__(self) -> None:
        _require_exact(self.table_id, EngineeringIdentifierRepresentation, "table_id")
        _require_exact(
            self.value_quantity,
            AutomotiveQuantityDefinitionRepresentation,
            "value_quantity",
        )
        _require_tuple(self.axes, CalibrationAxisRepresentation, "axes")
        _require_text(self.description, "description", optional=True)


@dataclass(frozen=True, slots=True)
class CalibrationTableRepresentation:
    """Row-major table values paired with their complete table definition."""

    definition: CalibrationTableDefinitionRepresentation
    values: tuple[QuantityValueRepresentation, ...]

    def __post_init__(self) -> None:
        _require_exact(
            self.definition,
            CalibrationTableDefinitionRepresentation,
            "definition",
        )
        _require_tuple(self.values, QuantityValueRepresentation, "values")


@dataclass(frozen=True, slots=True)
class CalibrationRevisionRepresentation:
    """One immutable calibration revision, including parent and table state."""

    revision_id: EngineeringIdentifierRepresentation
    calibration_id: EngineeringIdentifierRepresentation
    tables: tuple[CalibrationTableRepresentation, ...]
    parent_revision_id: EngineeringIdentifierRepresentation | None
    description: str | None

    def __post_init__(self) -> None:
        _require_exact(self.revision_id, EngineeringIdentifierRepresentation, "revision_id")
        _require_exact(self.calibration_id, EngineeringIdentifierRepresentation, "calibration_id")
        _require_tuple(self.tables, CalibrationTableRepresentation, "tables")
        _require_optional(
            self.parent_revision_id,
            EngineeringIdentifierRepresentation,
            "parent_revision_id",
        )
        _require_text(self.description, "description", optional=True)


@dataclass(frozen=True, slots=True)
class CalibrationCellChangeRepresentation:
    """Proposal change, provenance, source evidence, assumptions, and notes."""

    change_id: EngineeringIdentifierRepresentation
    address: CalibrationCellAddressRepresentation
    expected_current_value: QuantityValueRepresentation
    proposed_value: QuantityValueRepresentation
    provenance_token: str
    evidence: tuple[EvidenceReferenceRepresentation, ...]
    source_result_ids: tuple[EngineeringIdentifierRepresentation, ...]
    assumptions: tuple[str, ...]
    notes: tuple[str, ...]

    def __post_init__(self) -> None:
        _require_exact(self.change_id, EngineeringIdentifierRepresentation, "change_id")
        _require_exact(self.address, CalibrationCellAddressRepresentation, "address")
        _require_exact(
            self.expected_current_value,
            QuantityValueRepresentation,
            "expected_current_value",
        )
        _require_exact(self.proposed_value, QuantityValueRepresentation, "proposed_value")
        _require_exact(self.provenance_token, str, "provenance_token")
        _require_tuple(self.evidence, EvidenceReferenceRepresentation, "evidence")
        _require_tuple(
            self.source_result_ids,
            EngineeringIdentifierRepresentation,
            "source_result_ids",
        )
        _require_tuple(self.assumptions, str, "assumptions")
        _require_tuple(self.notes, str, "notes")


@dataclass(frozen=True, slots=True)
class CalibrationProposalRepresentation:
    """Ordered proposed changes against one exact calibration revision."""

    proposal_id: EngineeringIdentifierRepresentation
    calibration_id: EngineeringIdentifierRepresentation
    base_revision_id: EngineeringIdentifierRepresentation
    changes: tuple[CalibrationCellChangeRepresentation, ...]

    def __post_init__(self) -> None:
        _require_exact(self.proposal_id, EngineeringIdentifierRepresentation, "proposal_id")
        _require_exact(self.calibration_id, EngineeringIdentifierRepresentation, "calibration_id")
        _require_exact(
            self.base_revision_id,
            EngineeringIdentifierRepresentation,
            "base_revision_id",
        )
        _require_tuple(self.changes, CalibrationCellChangeRepresentation, "changes")


@dataclass(frozen=True, slots=True)
class CalibrationRuleRepresentation:
    """Typed rule variant with only the threshold fields its kind requires."""

    rule_type_token: str
    rule_id: EngineeringIdentifierRepresentation
    name: str
    quantity: AutomotiveQuantityDefinitionRepresentation
    severity_token: str
    rationale: str
    description: str | None
    evidence: tuple[EvidenceReferenceRepresentation, ...]
    minimum: QuantityValueRepresentation | None
    maximum: QuantityValueRepresentation | None
    exact_value: QuantityValueRepresentation | None

    def __post_init__(self) -> None:
        _require_exact(self.rule_type_token, str, "rule_type_token")
        _require_exact(self.rule_id, EngineeringIdentifierRepresentation, "rule_id")
        _require_exact(self.name, str, "name")
        _require_exact(
            self.quantity,
            AutomotiveQuantityDefinitionRepresentation,
            "quantity",
        )
        _require_exact(self.severity_token, str, "severity_token")
        _require_exact(self.rationale, str, "rationale")
        _require_text(self.description, "description", optional=True)
        _require_tuple(self.evidence, EvidenceReferenceRepresentation, "evidence")
        _require_optional(self.minimum, QuantityValueRepresentation, "minimum")
        _require_optional(self.maximum, QuantityValueRepresentation, "maximum")
        _require_optional(self.exact_value, QuantityValueRepresentation, "exact_value")


@dataclass(frozen=True, slots=True)
class CalibrationRuleSetRepresentation:
    """Ordered immutable snapshot of the rules used for an evaluation."""

    rule_set_id: EngineeringIdentifierRepresentation
    rules: tuple[CalibrationRuleRepresentation, ...]
    description: str | None

    def __post_init__(self) -> None:
        _require_exact(self.rule_set_id, EngineeringIdentifierRepresentation, "rule_set_id")
        _require_tuple(self.rules, CalibrationRuleRepresentation, "rules")
        _require_text(self.description, "description", optional=True)


@dataclass(frozen=True, slots=True)
class CalibrationRuleFindingRepresentation:
    """Evaluation output for one rule, cell, and explicit value role."""

    evaluation_id: EngineeringIdentifierRepresentation
    rule_set_id: EngineeringIdentifierRepresentation
    rule_id: EngineeringIdentifierRepresentation
    calibration_id: EngineeringIdentifierRepresentation
    revision_id: EngineeringIdentifierRepresentation
    address: CalibrationCellAddressRepresentation
    evaluated_value: QuantityValueRepresentation
    value_role_token: str
    disposition_token: str
    severity_token: str
    explanation: str
    proposal_id: EngineeringIdentifierRepresentation | None
    change_id: EngineeringIdentifierRepresentation | None

    def __post_init__(self) -> None:
        for field_name in (
            "evaluation_id",
            "rule_set_id",
            "rule_id",
            "calibration_id",
            "revision_id",
        ):
            _require_exact(
                getattr(self, field_name),
                EngineeringIdentifierRepresentation,
                field_name,
            )
        _require_exact(self.address, CalibrationCellAddressRepresentation, "address")
        _require_exact(self.evaluated_value, QuantityValueRepresentation, "evaluated_value")
        for field_name in (
            "value_role_token",
            "disposition_token",
            "severity_token",
            "explanation",
        ):
            _require_exact(getattr(self, field_name), str, field_name)
        _require_optional(
            self.proposal_id,
            EngineeringIdentifierRepresentation,
            "proposal_id",
        )
        _require_optional(self.change_id, EngineeringIdentifierRepresentation, "change_id")


@dataclass(frozen=True, slots=True)
class CalibrationRuleEvaluationRepresentation:
    """Evaluation context, retained rule-set snapshot, and ordered findings."""

    evaluation_id: EngineeringIdentifierRepresentation
    rule_set: CalibrationRuleSetRepresentation
    calibration_id: EngineeringIdentifierRepresentation
    revision_id: EngineeringIdentifierRepresentation
    value_role_token: str
    findings: tuple[CalibrationRuleFindingRepresentation, ...]
    proposal_id: EngineeringIdentifierRepresentation | None

    def __post_init__(self) -> None:
        _require_exact(self.evaluation_id, EngineeringIdentifierRepresentation, "evaluation_id")
        _require_exact(self.rule_set, CalibrationRuleSetRepresentation, "rule_set")
        _require_exact(self.calibration_id, EngineeringIdentifierRepresentation, "calibration_id")
        _require_exact(self.revision_id, EngineeringIdentifierRepresentation, "revision_id")
        _require_exact(self.value_role_token, str, "value_role_token")
        _require_tuple(self.findings, CalibrationRuleFindingRepresentation, "findings")
        _require_optional(
            self.proposal_id,
            EngineeringIdentifierRepresentation,
            "proposal_id",
        )


@dataclass(frozen=True, slots=True)
class CalibrationAuthorityDecisionRepresentation:
    """Authority disposition and its exact proposal, evaluation, and evidence."""

    decision_id: EngineeringIdentifierRepresentation
    authority_id: EngineeringIdentifierRepresentation
    proposal: CalibrationProposalRepresentation
    evaluation: CalibrationRuleEvaluationRepresentation
    disposition_token: str
    rationale: str
    evidence: tuple[EvidenceReferenceRepresentation, ...]

    def __post_init__(self) -> None:
        _require_exact(self.decision_id, EngineeringIdentifierRepresentation, "decision_id")
        _require_exact(self.authority_id, EngineeringIdentifierRepresentation, "authority_id")
        _require_exact(self.proposal, CalibrationProposalRepresentation, "proposal")
        _require_exact(self.evaluation, CalibrationRuleEvaluationRepresentation, "evaluation")
        _require_exact(self.disposition_token, str, "disposition_token")
        _require_exact(self.rationale, str, "rationale")
        _require_tuple(self.evidence, EvidenceReferenceRepresentation, "evidence")


@dataclass(frozen=True, slots=True)
class CalibrationApplicationRecordRepresentation:
    """Trace from authority decision to base and successor revision identities."""

    application_id: EngineeringIdentifierRepresentation
    decision: CalibrationAuthorityDecisionRepresentation
    base_revision_id: EngineeringIdentifierRepresentation
    successor_revision_id: EngineeringIdentifierRepresentation

    def __post_init__(self) -> None:
        _require_exact(
            self.application_id,
            EngineeringIdentifierRepresentation,
            "application_id",
        )
        _require_exact(
            self.decision,
            CalibrationAuthorityDecisionRepresentation,
            "decision",
        )
        _require_exact(
            self.base_revision_id,
            EngineeringIdentifierRepresentation,
            "base_revision_id",
        )
        _require_exact(
            self.successor_revision_id,
            EngineeringIdentifierRepresentation,
            "successor_revision_id",
        )


@dataclass(frozen=True, slots=True)
class CalibrationApplicationResultRepresentation:
    """One retained DOMAIN-0010 application record and successor revision."""

    record: CalibrationApplicationRecordRepresentation
    successor_revision: CalibrationRevisionRepresentation

    def __post_init__(self) -> None:
        _require_exact(self.record, CalibrationApplicationRecordRepresentation, "record")
        _require_exact(
            self.successor_revision,
            CalibrationRevisionRepresentation,
            "successor_revision",
        )


@dataclass(frozen=True, slots=True)
class CalibrationHistoryRepresentation:
    """Versioned logical envelope for one retained calibration history."""

    representation_type: str
    representation_version: int
    calibration_id: EngineeringIdentifierRepresentation
    root_revision: CalibrationRevisionRepresentation
    application_results: tuple[CalibrationApplicationResultRepresentation, ...]

    def __post_init__(self) -> None:
        _require_exact(self.representation_type, str, "representation_type")
        _require_exact(self.representation_version, int, "representation_version")
        _require_exact(self.calibration_id, EngineeringIdentifierRepresentation, "calibration_id")
        _require_exact(self.root_revision, CalibrationRevisionRepresentation, "root_revision")
        _require_tuple(
            self.application_results,
            CalibrationApplicationResultRepresentation,
            "application_results",
        )
        successor_keys = tuple(
            (
                result.record.successor_revision_id.namespace,
                result.record.successor_revision_id.value,
            )
            for result in self.application_results
        )
        if successor_keys != tuple(sorted(successor_keys)):
            raise InvalidCalibrationHistoryRepresentationError(
                "application_results must be ordered by successor revision identity."
            )


@dataclass(frozen=True, slots=True)
class CalibrationHistorySnapshot:
    """Public logical view of the retained values needed to rebuild one history."""

    calibration_id: EngineeringIdentifier
    root_revision: CalibrationRevision
    application_results: tuple[CalibrationApplicationResult, ...]

    def __post_init__(self) -> None:
        if type(self.calibration_id) is not EngineeringIdentifier:
            raise InvalidCalibrationHistoryRepresentationError(
                "calibration_id must be an EngineeringIdentifier."
            )
        if type(self.root_revision) is not CalibrationRevision:
            raise InvalidCalibrationHistoryRepresentationError(
                "root_revision must be a CalibrationRevision."
            )
        if type(self.application_results) is not tuple or any(
            type(result) is not CalibrationApplicationResult for result in self.application_results
        ):
            raise InvalidCalibrationHistoryRepresentationError(
                "application_results must be an immutable tuple of application results."
            )
        object.__setattr__(
            self,
            "application_results",
            tuple(
                sorted(
                    self.application_results,
                    key=lambda result: (
                        result.record.successor_revision_id.namespace,
                        result.record.successor_revision_id.value,
                    ),
                )
            ),
        )
        if self.root_revision.calibration_id != self.calibration_id:
            raise InvalidCalibrationHistoryRepresentationError(
                "Snapshot calibration identity must match its root revision."
            )


@dataclass(frozen=True, slots=True)
class CompatibilityIssue:
    """One explicit embedded-definition or current-catalog incompatibility."""

    kind: CompatibilityIssueKind
    identifier: EngineeringIdentifierRepresentation
    detail: str

    def __post_init__(self) -> None:
        _require_exact(self.kind, CompatibilityIssueKind, "kind")
        _require_exact(self.identifier, EngineeringIdentifierRepresentation, "identifier")
        _require_exact(self.detail, str, "detail")


@dataclass(frozen=True, slots=True)
class CalibrationHistoryCompatibilityReport:
    """Catalog compatibility findings; it does not imply domain validity."""

    issues: tuple[CompatibilityIssue, ...]

    def __post_init__(self) -> None:
        _require_tuple(self.issues, CompatibilityIssue, "issues")

    @property
    def is_compatible(self) -> bool:
        return not self.issues


def _identifier_to_representation(
    value: EngineeringIdentifier,
) -> EngineeringIdentifierRepresentation:
    return EngineeringIdentifierRepresentation(value.namespace, value.value)


def _identifier_from_representation(
    value: EngineeringIdentifierRepresentation,
) -> EngineeringIdentifier:
    return EngineeringIdentifier(value.namespace, value.value)


def _dimension_to_representation(value: PhysicalDimension) -> PhysicalDimensionRepresentation:
    return PhysicalDimensionRepresentation(
        length=value.length,
        mass=value.mass,
        time=value.time,
        electric_current=value.electric_current,
        thermodynamic_temperature=value.thermodynamic_temperature,
        amount_of_substance=value.amount_of_substance,
        luminous_intensity=value.luminous_intensity,
        angle=value.angle,
    )


def _dimension_from_representation(
    value: PhysicalDimensionRepresentation,
) -> PhysicalDimension:
    return PhysicalDimension(
        length=value.length,
        mass=value.mass,
        time=value.time,
        electric_current=value.electric_current,
        thermodynamic_temperature=value.thermodynamic_temperature,
        amount_of_substance=value.amount_of_substance,
        luminous_intensity=value.luminous_intensity,
        angle=value.angle,
    )


def _unit_to_representation(value: UnitDefinition) -> UnitDefinitionRepresentation:
    return UnitDefinitionRepresentation(
        unit_id=_identifier_to_representation(value.unit_id),
        symbol=value.symbol,
        dimension=_dimension_to_representation(value.dimension),
        scale_to_canonical=value.scale_to_canonical,
        offset_to_canonical=value.offset_to_canonical,
    )


def _unit_from_representation(value: UnitDefinitionRepresentation) -> UnitDefinition:
    return UnitDefinition(
        unit_id=_identifier_from_representation(value.unit_id),
        symbol=value.symbol,
        dimension=_dimension_from_representation(value.dimension),
        scale_to_canonical=value.scale_to_canonical,
        offset_to_canonical=value.offset_to_canonical,
    )


def _automotive_quantity_to_representation(
    value: AutomotiveQuantityDefinition,
) -> AutomotiveQuantityDefinitionRepresentation:
    return AutomotiveQuantityDefinitionRepresentation(
        quantity_id=_identifier_to_representation(value.quantity_id),
        dimension=_dimension_to_representation(value.dimension),
        canonical_unit=_unit_to_representation(value.canonical_unit),
        preferred_display_unit=_unit_to_representation(value.preferred_display_unit),
        description=value.description,
        pressure_reference_token=(
            None if value.pressure_reference is None else _enum_token(value.pressure_reference)
        ),
        temperature_semantic_token=(
            None if value.temperature_semantic is None else _enum_token(value.temperature_semantic)
        ),
        semantic_status_token=_enum_token(value.semantic_status),
    )


def _automotive_quantity_from_representation(
    value: AutomotiveQuantityDefinitionRepresentation,
) -> AutomotiveQuantityDefinition:
    pressure_reference = (
        None
        if value.pressure_reference_token is None
        else _enum_from_token(PressureReference, value.pressure_reference_token)
    )
    temperature_semantic = (
        None
        if value.temperature_semantic_token is None
        else _enum_from_token(TemperatureSemantic, value.temperature_semantic_token)
    )
    semantic_status = _enum_from_token(
        QuantitySemanticStatus,
        value.semantic_status_token,
    )
    return AutomotiveQuantityDefinition(
        quantity_id=_identifier_from_representation(value.quantity_id),
        dimension=_dimension_from_representation(value.dimension),
        canonical_unit=_unit_from_representation(value.canonical_unit),
        preferred_display_unit=_unit_from_representation(value.preferred_display_unit),
        description=value.description,
        pressure_reference=pressure_reference,
        temperature_semantic=temperature_semantic,
        semantic_status=semantic_status,
    )


def _quantity_to_representation(value: QuantityValue) -> QuantityValueRepresentation:
    return QuantityValueRepresentation(
        magnitude=value.magnitude,
        unit=_unit_to_representation(value.unit),
    )


def _quantity_from_representation(value: QuantityValueRepresentation) -> QuantityValue:
    return QuantityValue(
        magnitude=value.magnitude,
        unit=_unit_from_representation(value.unit),
    )


def _evidence_to_representation(
    value: EvidenceReference,
) -> EvidenceReferenceRepresentation:
    return EvidenceReferenceRepresentation(
        evidence_id=_identifier_to_representation(value.evidence_id),
        evidence_type_token=_enum_token(value.evidence_type),
        content_hash=value.content_hash,
        locator=value.locator,
        description=value.description,
    )


def _evidence_from_representation(
    value: EvidenceReferenceRepresentation,
) -> EvidenceReference:
    evidence_type = _enum_from_token(EvidenceType, value.evidence_type_token)
    return EvidenceReference(
        evidence_id=_identifier_from_representation(value.evidence_id),
        evidence_type=evidence_type,
        content_hash=value.content_hash,
        locator=value.locator,
        description=value.description,
    )


def _address_to_representation(
    value: CalibrationCellAddress,
) -> CalibrationCellAddressRepresentation:
    return CalibrationCellAddressRepresentation(
        table_id=_identifier_to_representation(value.table_id),
        coordinate=value.coordinate,
    )


def _address_from_representation(
    value: CalibrationCellAddressRepresentation,
) -> CalibrationCellAddress:
    return CalibrationCellAddress(
        table_id=_identifier_from_representation(value.table_id),
        coordinate=value.coordinate,
    )


def _axis_to_representation(value: CalibrationAxis) -> CalibrationAxisRepresentation:
    return CalibrationAxisRepresentation(
        axis_id=_identifier_to_representation(value.axis_id),
        quantity=_automotive_quantity_to_representation(value.quantity),
        breakpoints=tuple(_quantity_to_representation(item) for item in value.breakpoints),
        description=value.description,
    )


def _axis_from_representation(value: CalibrationAxisRepresentation) -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=_identifier_from_representation(value.axis_id),
        quantity=_automotive_quantity_from_representation(value.quantity),
        breakpoints=tuple(_quantity_from_representation(item) for item in value.breakpoints),
        description=value.description,
    )


def _table_definition_to_representation(
    value: CalibrationTableDefinition,
) -> CalibrationTableDefinitionRepresentation:
    return CalibrationTableDefinitionRepresentation(
        table_id=_identifier_to_representation(value.table_id),
        value_quantity=_automotive_quantity_to_representation(value.value_quantity),
        axes=tuple(_axis_to_representation(item) for item in value.axes),
        description=value.description,
    )


def _table_definition_from_representation(
    value: CalibrationTableDefinitionRepresentation,
) -> CalibrationTableDefinition:
    return CalibrationTableDefinition(
        table_id=_identifier_from_representation(value.table_id),
        value_quantity=_automotive_quantity_from_representation(value.value_quantity),
        axes=tuple(_axis_from_representation(item) for item in value.axes),
        description=value.description,
    )


def _table_to_representation(value: CalibrationTable) -> CalibrationTableRepresentation:
    return CalibrationTableRepresentation(
        definition=_table_definition_to_representation(value.definition),
        values=tuple(_quantity_to_representation(item) for item in value.values),
    )


def _table_from_representation(value: CalibrationTableRepresentation) -> CalibrationTable:
    return CalibrationTable(
        definition=_table_definition_from_representation(value.definition),
        values=tuple(_quantity_from_representation(item) for item in value.values),
    )


def _revision_to_representation(
    value: CalibrationRevision,
) -> CalibrationRevisionRepresentation:
    return CalibrationRevisionRepresentation(
        revision_id=_identifier_to_representation(value.revision_id),
        calibration_id=_identifier_to_representation(value.calibration_id),
        tables=tuple(_table_to_representation(item) for item in value.tables),
        parent_revision_id=(
            None
            if value.parent_revision_id is None
            else _identifier_to_representation(value.parent_revision_id)
        ),
        description=value.description,
    )


def _revision_from_representation(
    value: CalibrationRevisionRepresentation,
) -> CalibrationRevision:
    return CalibrationRevision(
        revision_id=_identifier_from_representation(value.revision_id),
        calibration_id=_identifier_from_representation(value.calibration_id),
        tables=tuple(_table_from_representation(item) for item in value.tables),
        parent_revision_id=(
            None
            if value.parent_revision_id is None
            else _identifier_from_representation(value.parent_revision_id)
        ),
        description=value.description,
    )


def _change_to_representation(
    value: CalibrationCellChange,
) -> CalibrationCellChangeRepresentation:
    return CalibrationCellChangeRepresentation(
        change_id=_identifier_to_representation(value.change_id),
        address=_address_to_representation(value.address),
        expected_current_value=_quantity_to_representation(value.expected_current_value),
        proposed_value=_quantity_to_representation(value.proposed_value),
        provenance_token=_enum_token(value.provenance),
        evidence=tuple(_evidence_to_representation(item) for item in value.evidence),
        source_result_ids=tuple(
            _identifier_to_representation(item) for item in value.source_result_ids
        ),
        assumptions=value.assumptions,
        notes=value.notes,
    )


def _change_from_representation(
    value: CalibrationCellChangeRepresentation,
) -> CalibrationCellChange:
    return CalibrationCellChange(
        change_id=_identifier_from_representation(value.change_id),
        address=_address_from_representation(value.address),
        expected_current_value=_quantity_from_representation(value.expected_current_value),
        proposed_value=_quantity_from_representation(value.proposed_value),
        provenance=_enum_from_token(ProvenanceKind, value.provenance_token),
        evidence=tuple(_evidence_from_representation(item) for item in value.evidence),
        source_result_ids=tuple(
            _identifier_from_representation(item) for item in value.source_result_ids
        ),
        assumptions=value.assumptions,
        notes=value.notes,
    )


def _rule_to_representation(value: _CalibrationRuleValue) -> CalibrationRuleRepresentation:
    shared = {
        "rule_id": _identifier_to_representation(value.rule_id),
        "name": value.name,
        "quantity": _automotive_quantity_to_representation(value.quantity),
        "severity_token": _enum_token(value.severity),
        "rationale": value.rationale,
        "description": value.description,
        "evidence": tuple(_evidence_to_representation(item) for item in value.evidence),
    }
    if type(value) is MinimumCalibrationRule:
        return CalibrationRuleRepresentation(
            rule_type_token="calibration-rule.minimum",
            **shared,
            minimum=_quantity_to_representation(value.minimum),
            maximum=None,
            exact_value=None,
        )
    if type(value) is MaximumCalibrationRule:
        return CalibrationRuleRepresentation(
            rule_type_token="calibration-rule.maximum",
            **shared,
            minimum=None,
            maximum=_quantity_to_representation(value.maximum),
            exact_value=None,
        )
    if type(value) is BoundedCalibrationRule:
        return CalibrationRuleRepresentation(
            rule_type_token="calibration-rule.bounded",
            **shared,
            minimum=_quantity_to_representation(value.minimum),
            maximum=_quantity_to_representation(value.maximum),
            exact_value=None,
        )
    if type(value) is ExactCalibrationRule:
        return CalibrationRuleRepresentation(
            rule_type_token="calibration-rule.exact",
            **shared,
            minimum=None,
            maximum=None,
            exact_value=_quantity_to_representation(value.exact_value),
        )
    raise InvalidCalibrationHistoryRepresentationError(
        f"Unsupported calibration rule type: {type(value).__name__}."
    )


def _rule_from_representation(value: CalibrationRuleRepresentation) -> _CalibrationRuleValue:
    shared = {
        "rule_id": _identifier_from_representation(value.rule_id),
        "name": value.name,
        "quantity": _automotive_quantity_from_representation(value.quantity),
        "severity": _enum_from_token(RuleSeverity, value.severity_token),
        "rationale": value.rationale,
        "description": value.description,
        "evidence": tuple(_evidence_from_representation(item) for item in value.evidence),
    }
    if value.rule_type_token == "calibration-rule.minimum":
        if value.minimum is None or value.maximum is not None or value.exact_value is not None:
            raise InvalidCalibrationHistoryRepresentationError(
                "Minimum rule representation has invalid threshold fields."
            )
        return MinimumCalibrationRule(
            **shared,
            minimum=_quantity_from_representation(value.minimum),
        )
    if value.rule_type_token == "calibration-rule.maximum":
        if value.maximum is None or value.minimum is not None or value.exact_value is not None:
            raise InvalidCalibrationHistoryRepresentationError(
                "Maximum rule representation has invalid threshold fields."
            )
        return MaximumCalibrationRule(
            **shared,
            maximum=_quantity_from_representation(value.maximum),
        )
    if value.rule_type_token == "calibration-rule.bounded":
        if value.minimum is None or value.maximum is None or value.exact_value is not None:
            raise InvalidCalibrationHistoryRepresentationError(
                "Bounded rule representation has invalid threshold fields."
            )
        return BoundedCalibrationRule(
            **shared,
            minimum=_quantity_from_representation(value.minimum),
            maximum=_quantity_from_representation(value.maximum),
        )
    if value.rule_type_token == "calibration-rule.exact":
        if value.exact_value is None or value.minimum is not None or value.maximum is not None:
            raise InvalidCalibrationHistoryRepresentationError(
                "Exact rule representation has invalid threshold fields."
            )
        return ExactCalibrationRule(
            **shared,
            exact_value=_quantity_from_representation(value.exact_value),
        )
    raise InvalidCalibrationHistoryRepresentationError(
        f"Unsupported calibration rule token: {value.rule_type_token!r}."
    )


def _rule_set_to_representation(
    value: CalibrationRuleSet,
) -> CalibrationRuleSetRepresentation:
    return CalibrationRuleSetRepresentation(
        rule_set_id=_identifier_to_representation(value.rule_set_id),
        rules=tuple(_rule_to_representation(item) for item in value.rules),
        description=value.description,
    )


def _rule_set_from_representation(
    value: CalibrationRuleSetRepresentation,
) -> CalibrationRuleSet:
    return CalibrationRuleSet(
        rule_set_id=_identifier_from_representation(value.rule_set_id),
        rules=tuple(_rule_from_representation(item) for item in value.rules),
        description=value.description,
    )


def _finding_to_representation(
    value: CalibrationRuleFinding,
) -> CalibrationRuleFindingRepresentation:
    return CalibrationRuleFindingRepresentation(
        evaluation_id=_identifier_to_representation(value.evaluation_id),
        rule_set_id=_identifier_to_representation(value.rule_set_id),
        rule_id=_identifier_to_representation(value.rule_id),
        calibration_id=_identifier_to_representation(value.calibration_id),
        revision_id=_identifier_to_representation(value.revision_id),
        address=_address_to_representation(value.address),
        evaluated_value=_quantity_to_representation(value.evaluated_value),
        value_role_token=_enum_token(value.value_role),
        disposition_token=_enum_token(value.disposition),
        severity_token=_enum_token(value.severity),
        explanation=value.explanation,
        proposal_id=(
            None if value.proposal_id is None else _identifier_to_representation(value.proposal_id)
        ),
        change_id=(
            None if value.change_id is None else _identifier_to_representation(value.change_id)
        ),
    )


def _finding_from_representation(
    value: CalibrationRuleFindingRepresentation,
) -> CalibrationRuleFinding:
    return CalibrationRuleFinding(
        evaluation_id=_identifier_from_representation(value.evaluation_id),
        rule_set_id=_identifier_from_representation(value.rule_set_id),
        rule_id=_identifier_from_representation(value.rule_id),
        calibration_id=_identifier_from_representation(value.calibration_id),
        revision_id=_identifier_from_representation(value.revision_id),
        address=_address_from_representation(value.address),
        evaluated_value=_quantity_from_representation(value.evaluated_value),
        value_role=_enum_from_token(RuleValueRole, value.value_role_token),
        disposition=_enum_from_token(RuleFindingDisposition, value.disposition_token),
        severity=_enum_from_token(RuleSeverity, value.severity_token),
        explanation=value.explanation,
        proposal_id=(
            None
            if value.proposal_id is None
            else _identifier_from_representation(value.proposal_id)
        ),
        change_id=(
            None if value.change_id is None else _identifier_from_representation(value.change_id)
        ),
    )


def _evaluation_to_representation(
    value: CalibrationRuleEvaluation,
) -> CalibrationRuleEvaluationRepresentation:
    return CalibrationRuleEvaluationRepresentation(
        evaluation_id=_identifier_to_representation(value.evaluation_id),
        rule_set=_rule_set_to_representation(value.rule_set),
        calibration_id=_identifier_to_representation(value.calibration_id),
        revision_id=_identifier_to_representation(value.revision_id),
        value_role_token=_enum_token(value.value_role),
        findings=tuple(_finding_to_representation(item) for item in value.findings),
        proposal_id=(
            None if value.proposal_id is None else _identifier_to_representation(value.proposal_id)
        ),
    )


def _evaluation_from_representation(
    value: CalibrationRuleEvaluationRepresentation,
) -> CalibrationRuleEvaluation:
    return CalibrationRuleEvaluation(
        evaluation_id=_identifier_from_representation(value.evaluation_id),
        rule_set=_rule_set_from_representation(value.rule_set),
        calibration_id=_identifier_from_representation(value.calibration_id),
        revision_id=_identifier_from_representation(value.revision_id),
        value_role=_enum_from_token(RuleValueRole, value.value_role_token),
        findings=tuple(_finding_from_representation(item) for item in value.findings),
        proposal_id=(
            None
            if value.proposal_id is None
            else _identifier_from_representation(value.proposal_id)
        ),
    )


def _decision_to_representation(
    value: CalibrationAuthorityDecision,
) -> CalibrationAuthorityDecisionRepresentation:
    return CalibrationAuthorityDecisionRepresentation(
        decision_id=_identifier_to_representation(value.decision_id),
        authority_id=_identifier_to_representation(value.authority_id),
        proposal=CalibrationProposalRepresentation(
            proposal_id=_identifier_to_representation(value.proposal.proposal_id),
            calibration_id=_identifier_to_representation(value.proposal.calibration_id),
            base_revision_id=_identifier_to_representation(value.proposal.base_revision_id),
            changes=tuple(_change_to_representation(item) for item in value.proposal.changes),
        ),
        evaluation=_evaluation_to_representation(value.evaluation),
        disposition_token=_enum_token(value.disposition),
        rationale=value.rationale,
        evidence=tuple(_evidence_to_representation(item) for item in value.evidence),
    )


def _decision_from_representation(
    value: CalibrationAuthorityDecisionRepresentation,
) -> CalibrationAuthorityDecision:
    proposal = CalibrationProposal(
        proposal_id=_identifier_from_representation(value.proposal.proposal_id),
        calibration_id=_identifier_from_representation(value.proposal.calibration_id),
        base_revision_id=_identifier_from_representation(value.proposal.base_revision_id),
        changes=tuple(_change_from_representation(item) for item in value.proposal.changes),
    )
    return CalibrationAuthorityDecision(
        decision_id=_identifier_from_representation(value.decision_id),
        authority_id=_identifier_from_representation(value.authority_id),
        proposal=proposal,
        evaluation=_evaluation_from_representation(value.evaluation),
        disposition=_enum_from_token(CalibrationDecisionDisposition, value.disposition_token),
        rationale=value.rationale,
        evidence=tuple(_evidence_from_representation(item) for item in value.evidence),
    )


def _application_result_to_representation(
    value: CalibrationApplicationResult,
) -> CalibrationApplicationResultRepresentation:
    return CalibrationApplicationResultRepresentation(
        record=CalibrationApplicationRecordRepresentation(
            application_id=_identifier_to_representation(value.record.application_id),
            decision=_decision_to_representation(value.record.decision),
            base_revision_id=_identifier_to_representation(value.record.base_revision_id),
            successor_revision_id=_identifier_to_representation(value.record.successor_revision_id),
        ),
        successor_revision=_revision_to_representation(value.successor_revision),
    )


def _application_result_from_representation(
    value: CalibrationApplicationResultRepresentation,
) -> CalibrationApplicationResult:
    record = CalibrationApplicationRecord(
        application_id=_identifier_from_representation(value.record.application_id),
        decision=_decision_from_representation(value.record.decision),
        base_revision_id=_identifier_from_representation(value.record.base_revision_id),
        successor_revision_id=_identifier_from_representation(value.record.successor_revision_id),
    )
    return CalibrationApplicationResult(
        record=record,
        successor_revision=_revision_from_representation(value.successor_revision),
    )


def _issue(
    kind: CompatibilityIssueKind,
    identifier: EngineeringIdentifierRepresentation,
    detail: str,
) -> CompatibilityIssue:
    return CompatibilityIssue(kind=kind, identifier=identifier, detail=detail)


def _definition_inventory(
    representation: CalibrationHistoryRepresentation,
) -> tuple[
    tuple[AutomotiveQuantityDefinitionRepresentation, ...],
    tuple[UnitDefinitionRepresentation, ...],
]:
    quantities: list[AutomotiveQuantityDefinitionRepresentation] = []
    units: list[UnitDefinitionRepresentation] = []
    revisions = (
        representation.root_revision,
        *(result.successor_revision for result in representation.application_results),
    )

    for revision in revisions:
        for table in revision.tables:
            quantities.append(table.definition.value_quantity)
            units.extend(
                (
                    table.definition.value_quantity.canonical_unit,
                    table.definition.value_quantity.preferred_display_unit,
                )
            )
            for axis in table.definition.axes:
                quantities.append(axis.quantity)
                units.extend(
                    (
                        axis.quantity.canonical_unit,
                        axis.quantity.preferred_display_unit,
                    )
                )
                units.extend(item.unit for item in axis.breakpoints)
            units.extend(item.unit for item in table.values)

    for result in representation.application_results:
        proposal = result.record.decision.proposal
        for change in proposal.changes:
            units.extend((change.expected_current_value.unit, change.proposed_value.unit))
        evaluation = result.record.decision.evaluation
        for rule in evaluation.rule_set.rules:
            quantities.append(rule.quantity)
            units.extend((rule.quantity.canonical_unit, rule.quantity.preferred_display_unit))
            for threshold in (rule.minimum, rule.maximum, rule.exact_value):
                if threshold is not None:
                    units.append(threshold.unit)
        units.extend(item.evaluated_value.unit for item in evaluation.findings)

    return tuple(quantities), tuple(units)


def assess_calibration_history_compatibility(
    representation: CalibrationHistoryRepresentation,
) -> CalibrationHistoryCompatibilityReport:
    """Compare embedded definitions with one current catalog snapshot without substitution."""

    _require_supported_envelope(representation)
    _validate_representation_tokens(representation)
    quantities, units = _definition_inventory(representation)
    issues: list[CompatibilityIssue] = []
    quantities_by_id: dict[tuple[str, str], AutomotiveQuantityDefinitionRepresentation] = {}
    units_by_id: dict[tuple[str, str], UnitDefinitionRepresentation] = {}
    reported_conflicts: set[tuple[CompatibilityIssueKind, tuple[str, str]]] = set()

    for quantity in quantities:
        key = (quantity.quantity_id.namespace, quantity.quantity_id.value)
        previous = quantities_by_id.get(key)
        conflict_key = (CompatibilityIssueKind.EMBEDDED_QUANTITY_CONFLICT, key)
        if previous is not None and previous != quantity and conflict_key not in reported_conflicts:
            issues.append(
                _issue(
                    CompatibilityIssueKind.EMBEDDED_QUANTITY_CONFLICT,
                    quantity.quantity_id,
                    "One quantity identity has conflicting embedded definitions.",
                )
            )
            reported_conflicts.add(conflict_key)
        else:
            quantities_by_id.setdefault(key, quantity)

    for unit in units:
        key = (unit.unit_id.namespace, unit.unit_id.value)
        previous = units_by_id.get(key)
        conflict_key = (CompatibilityIssueKind.EMBEDDED_UNIT_CONFLICT, key)
        if previous is not None and previous != unit and conflict_key not in reported_conflicts:
            issues.append(
                _issue(
                    CompatibilityIssueKind.EMBEDDED_UNIT_CONFLICT,
                    unit.unit_id,
                    "One unit identity has conflicting embedded definitions.",
                )
            )
            reported_conflicts.add(conflict_key)
        else:
            units_by_id.setdefault(key, unit)

    current_units = {
        (unit.unit_id.namespace, unit.unit_id.value): unit for unit in AUTOMOTIVE_UNITS.units()
    }
    for key, embedded in units_by_id.items():
        current = current_units.get(key)
        if current is not None and _unit_to_representation(current) != embedded:
            issues.append(
                _issue(
                    CompatibilityIssueKind.CURRENT_UNIT_CONFLICT,
                    embedded.unit_id,
                    "The embedded unit definition differs from the current canonical unit.",
                )
            )

    current_quantities = {
        (item.quantity_id.namespace, item.quantity_id.value): item
        for item in AUTOMOTIVE_QUANTITY_DEFINITIONS
    }
    for key, embedded in quantities_by_id.items():
        current = current_quantities.get(key)
        if current is None:
            issues.append(
                _issue(
                    CompatibilityIssueKind.MISSING_CANONICAL_QUANTITY,
                    embedded.quantity_id,
                    "The embedded automotive quantity is absent from the current catalog.",
                )
            )
        elif _automotive_quantity_to_representation(current) != embedded:
            issues.append(
                _issue(
                    CompatibilityIssueKind.CHANGED_CANONICAL_QUANTITY,
                    embedded.quantity_id,
                    "The embedded automotive quantity differs from the current catalog.",
                )
            )

    return CalibrationHistoryCompatibilityReport(issues=tuple(issues))


def _validate_representation_tokens(representation: CalibrationHistoryRepresentation) -> None:
    quantities, _ = _definition_inventory(representation)
    for quantity in quantities:
        if quantity.pressure_reference_token is not None:
            _enum_from_token(PressureReference, quantity.pressure_reference_token)
        if quantity.temperature_semantic_token is not None:
            _enum_from_token(TemperatureSemantic, quantity.temperature_semantic_token)
        _enum_from_token(QuantitySemanticStatus, quantity.semantic_status_token)

    for result in representation.application_results:
        for change in result.record.decision.proposal.changes:
            _enum_from_token(ProvenanceKind, change.provenance_token)
            for evidence in change.evidence:
                _enum_from_token(EvidenceType, evidence.evidence_type_token)

        decision = result.record.decision
        _enum_from_token(CalibrationDecisionDisposition, decision.disposition_token)
        for evidence in decision.evidence:
            _enum_from_token(EvidenceType, evidence.evidence_type_token)

        evaluation = decision.evaluation
        _enum_from_token(RuleValueRole, evaluation.value_role_token)
        for rule in evaluation.rule_set.rules:
            _enum_from_token(RuleSeverity, rule.severity_token)
            if rule.rule_type_token not in {
                "calibration-rule.minimum",
                "calibration-rule.maximum",
                "calibration-rule.bounded",
                "calibration-rule.exact",
            }:
                raise InvalidCalibrationHistoryRepresentationError(
                    f"Unsupported calibration rule token: {rule.rule_type_token!r}."
                )
            for evidence in rule.evidence:
                _enum_from_token(EvidenceType, evidence.evidence_type_token)
        for finding in evaluation.findings:
            _enum_from_token(RuleValueRole, finding.value_role_token)
            _enum_from_token(RuleFindingDisposition, finding.disposition_token)
            _enum_from_token(RuleSeverity, finding.severity_token)


def _require_supported_envelope(
    representation: CalibrationHistoryRepresentation,
) -> None:
    if type(representation) is not CalibrationHistoryRepresentation:
        raise UnsupportedCalibrationHistoryRepresentationTypeError(
            "representation must be exactly a CalibrationHistoryRepresentation."
        )
    if representation.representation_type != REPRESENTATION_TYPE:
        raise UnsupportedCalibrationHistoryRepresentationTypeError(
            f"Unsupported calibration-history representation type: "
            f"{representation.representation_type!r}."
        )
    if representation.representation_version != REPRESENTATION_VERSION:
        raise UnsupportedCalibrationHistoryRepresentationVersionError(
            f"Unsupported calibration-history representation version: "
            f"{representation.representation_version!r}."
        )


def _history_revision_key(result: CalibrationApplicationResult) -> tuple[str, str]:
    return (
        result.record.successor_revision_id.namespace,
        result.record.successor_revision_id.value,
    )


def reconstruct_calibration_revision_history(
    snapshot: CalibrationHistorySnapshot,
) -> CalibrationRevisionHistory:
    """Rebuild retained history only through DOMAIN-0011 public operations."""

    if type(snapshot) is not CalibrationHistorySnapshot:
        raise CalibrationHistoryReconstructionError(
            "snapshot must be exactly a CalibrationHistorySnapshot."
        )
    if snapshot.calibration_id != snapshot.root_revision.calibration_id:
        raise CalibrationHistoryReconstructionError(
            "Snapshot calibration identity does not match the root revision."
        )

    try:
        history = CalibrationRevisionHistory.establish_root(snapshot.root_revision)
        pending = list(snapshot.application_results)
        while pending:
            ready = [
                result
                for result in pending
                if history.contains_revision(result.record.base_revision_id)
            ]
            if not ready:
                missing = ", ".join(
                    sorted(str(result.record.base_revision_id) for result in pending)
                )
                raise CalibrationHistoryReconstructionError(
                    "No retained successor is admissible from the established lineage; "
                    f"unresolved application bases: {missing}."
                )
            for result in sorted(ready, key=_history_revision_key):
                try:
                    history = history.admit_successor(result)
                except (CalibrationRevisionHistoryError, ArithmeticError) as error:
                    raise CalibrationHistoryReconstructionError(
                        f"DOMAIN-0011 rejected retained successor "
                        f"{result.record.successor_revision_id}."
                    ) from error
                pending.remove(result)
        return history
    except CalibrationHistoryReconstructionError:
        raise
    except CalibrationRevisionHistoryError as error:
        raise CalibrationHistoryReconstructionError(
            "DOMAIN-0011 could not establish the retained root history."
        ) from error


def calibration_history_to_representation(
    snapshot: CalibrationHistorySnapshot,
) -> CalibrationHistoryRepresentation:
    """Create the version-1 logical representation of a valid retained snapshot."""

    if type(snapshot) is not CalibrationHistorySnapshot:
        raise InvalidCalibrationHistoryRepresentationError(
            "snapshot must be exactly a CalibrationHistorySnapshot."
        )
    reconstruct_calibration_revision_history(snapshot)
    return CalibrationHistoryRepresentation(
        representation_type=REPRESENTATION_TYPE,
        representation_version=REPRESENTATION_VERSION,
        calibration_id=_identifier_to_representation(snapshot.calibration_id),
        root_revision=_revision_to_representation(snapshot.root_revision),
        application_results=tuple(
            _application_result_to_representation(result) for result in snapshot.application_results
        ),
    )


def calibration_history_from_representation(
    representation: CalibrationHistoryRepresentation,
) -> CalibrationHistorySnapshot:
    """Strictly construct domain values and validate reconstructed history."""

    _require_supported_envelope(representation)
    report = assess_calibration_history_compatibility(representation)
    embedded_conflicts = tuple(
        issue
        for issue in report.issues
        if issue.kind
        in (
            CompatibilityIssueKind.EMBEDDED_UNIT_CONFLICT,
            CompatibilityIssueKind.EMBEDDED_QUANTITY_CONFLICT,
        )
    )
    if embedded_conflicts:
        identifiers = ", ".join(
            f"{issue.identifier.namespace}:{issue.identifier.value}" for issue in embedded_conflicts
        )
        raise CalibrationHistorySemanticDefinitionConflictError(
            f"Conflicting embedded semantic definitions: {identifiers}."
        )
    if not report.is_compatible:
        details = "; ".join(
            f"{issue.kind.value} for {issue.identifier.namespace}:"
            f"{issue.identifier.value}: {issue.detail}"
            for issue in report.issues
        )
        raise CalibrationHistoryCatalogCompatibilityError(
            f"Embedded semantics are incompatible with current catalogs: {details}"
        )

    try:
        root_revision = _revision_from_representation(representation.root_revision)
        application_results = tuple(
            _application_result_from_representation(item)
            for item in representation.application_results
        )
        calibration_id = _identifier_from_representation(representation.calibration_id)
    except InvalidCalibrationHistoryRepresentationError:
        raise
    except (DomainError, ValueError, TypeError, ArithmeticError) as error:
        raise CalibrationHistoryDomainConstructionError(
            "Valid representation values failed frozen domain construction."
        ) from error

    if calibration_id != root_revision.calibration_id:
        raise CalibrationHistoryDomainConstructionError(
            "Envelope calibration identity does not match the root revision."
        )
    try:
        snapshot = CalibrationHistorySnapshot(
            calibration_id=calibration_id,
            root_revision=root_revision,
            application_results=application_results,
        )
    except InvalidCalibrationHistoryRepresentationError as error:
        raise CalibrationHistoryDomainConstructionError(
            "Constructed snapshot violates its calibration identity contract."
        ) from error
    reconstruct_calibration_revision_history(snapshot)
    return snapshot


__all__ = [
    "REPRESENTATION_TYPE",
    "REPRESENTATION_VERSION",
    "AutomotiveQuantityDefinitionRepresentation",
    "CalibrationApplicationRecordRepresentation",
    "CalibrationApplicationResultRepresentation",
    "CalibrationAuthorityDecisionRepresentation",
    "CalibrationAxisRepresentation",
    "CalibrationCellAddressRepresentation",
    "CalibrationCellChangeRepresentation",
    "CalibrationHistoryCompatibilityReport",
    "CalibrationHistoryRepresentation",
    "CalibrationHistorySnapshot",
    "CalibrationProposalRepresentation",
    "CalibrationRevisionRepresentation",
    "CalibrationRuleEvaluationRepresentation",
    "CalibrationRuleFindingRepresentation",
    "CalibrationRuleRepresentation",
    "CalibrationRuleSetRepresentation",
    "CalibrationTableDefinitionRepresentation",
    "CalibrationTableRepresentation",
    "CompatibilityIssue",
    "CompatibilityIssueKind",
    "EngineeringIdentifierRepresentation",
    "EvidenceReferenceRepresentation",
    "PhysicalDimensionRepresentation",
    "QuantityValueRepresentation",
    "UnitDefinitionRepresentation",
    "assess_calibration_history_compatibility",
    "calibration_history_from_representation",
    "calibration_history_to_representation",
    "reconstruct_calibration_revision_history",
]
