"""Immutable calibration rules and deterministic evaluation operations."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from itertools import product

from standailone.calibration.errors import InvalidCalibrationError
from standailone.calibration.model import (
    CalibrationCell,
    CalibrationCellAddress,
    CalibrationRevision,
    CalibrationTable,
)
from standailone.calibration.proposals import (
    CalibrationProposal,
    validate_calibration_proposal,
)
from standailone.calibration.rule_errors import (
    CalibrationRuleEvaluationError,
    InvalidCalibrationRuleError,
)
from standailone.domain.automotive_quantities import (
    AUTOMOTIVE_QUANTITY_DEFINITIONS,
    AutomotiveQuantityDefinition,
)
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import TEMPERATURE, EngineeringIdentifier
from standailone.domain.quantities import QuantityValue
from standailone.domain.semantic_types import QuantitySemanticStatus, TemperatureSemantic


class RuleSeverity(StrEnum):
    """Engineering significance of a finding; not an authority decision."""

    ADVISORY = "advisory"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class RuleFindingDisposition(StrEnum):
    """Outcome of evaluating one rule against one explicit target."""

    PASS = "pass"
    VIOLATION = "violation"
    NOT_APPLICABLE = "not_applicable"
    INDETERMINATE = "indeterminate"


class RuleValueRole(StrEnum):
    """Whether an evaluated value is authoritative or proposed."""

    AUTHORITATIVE = "authoritative"
    PROPOSED = "proposed"


def _require_identifier(value: object, field_name: str) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise InvalidCalibrationRuleError(f"{field_name} must be an EngineeringIdentifier.")
    return value


def _require_text(value: object, field_name: str, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if type(value) is not str or not value.strip() or value != value.strip():
        requirement = "nonempty trimmed text when provided" if optional else "nonempty trimmed text"
        raise InvalidCalibrationRuleError(f"{field_name} must be {requirement}.")


def _require_quantity_definition(value: object) -> AutomotiveQuantityDefinition:
    if type(value) is not AutomotiveQuantityDefinition:
        raise InvalidCalibrationRuleError("quantity must be an AutomotiveQuantityDefinition.")

    for definition in AUTOMOTIVE_QUANTITY_DEFINITIONS:
        if definition.quantity_id == value.quantity_id:
            if definition != value:
                raise InvalidCalibrationRuleError(
                    "quantity conflicts with its canonical automotive definition."
                )
            return definition

    raise InvalidCalibrationRuleError(
        "quantity is not present in the canonical automotive quantity catalog."
    )


def _validate_rule_evidence(evidence: object) -> None:
    if type(evidence) is not tuple:
        raise InvalidCalibrationRuleError("evidence must be an immutable tuple.")
    if any(type(item) is not EvidenceReference for item in evidence):
        raise InvalidCalibrationRuleError("Every evidence item must be an EvidenceReference.")
    if any(type(item.evidence_type) is not EvidenceType for item in evidence):
        raise InvalidCalibrationRuleError("Every evidence type must be an EvidenceType.")
    evidence_ids = tuple(item.evidence_id for item in evidence)
    if any(type(item) is not EngineeringIdentifier for item in evidence_ids):
        raise InvalidCalibrationRuleError(
            "Every evidence identity must be an EngineeringIdentifier."
        )
    if len(set(evidence_ids)) != len(evidence_ids):
        raise InvalidCalibrationRuleError("Rule evidence identities must be unique.")


@dataclass(frozen=True, slots=True, kw_only=True)
class _CalibrationRule:
    rule_id: EngineeringIdentifier
    name: str
    quantity: AutomotiveQuantityDefinition
    severity: RuleSeverity
    rationale: str
    description: str | None = None
    evidence: tuple[EvidenceReference, ...] = ()

    def __post_init__(self) -> None:
        _require_identifier(self.rule_id, "rule_id")
        _require_text(self.name, "name")
        _require_text(self.rationale, "rationale")
        _require_text(self.description, "description", optional=True)
        if type(self.severity) is not RuleSeverity:
            raise InvalidCalibrationRuleError("severity must be a RuleSeverity.")
        object.__setattr__(self, "quantity", _require_quantity_definition(self.quantity))
        _validate_rule_evidence(self.evidence)

    def _require_threshold(self, value: object, field_name: str) -> QuantityValue:
        if type(value) is not QuantityValue:
            raise InvalidCalibrationRuleError(f"{field_name} must be a QuantityValue.")
        if value.dimension != self.quantity.dimension:
            raise InvalidCalibrationRuleError(
                f"{field_name} dimension must match the rule quantity."
            )
        if not _temperature_unit_is_compatible(value, self.quantity):
            raise InvalidCalibrationRuleError(
                f"{field_name} unit semantics must match the rule temperature semantics."
            )
        return value


def _temperature_unit_is_compatible(
    value: QuantityValue,
    quantity: AutomotiveQuantityDefinition,
) -> bool:
    if quantity.dimension != TEMPERATURE:
        return True

    semantic = quantity.temperature_semantic
    if semantic is TemperatureSemantic.ABSOLUTE:
        return value.unit.unit_id in {
            quantity.canonical_unit.unit_id,
            quantity.preferred_display_unit.unit_id,
        }
    if semantic is TemperatureSemantic.DIFFERENCE:
        return value.unit.offset_to_canonical == 0
    return False


@dataclass(frozen=True, slots=True, kw_only=True)
class MinimumCalibrationRule(_CalibrationRule):
    """Require a calibration value to be greater than or equal to a minimum."""

    minimum: QuantityValue

    def __post_init__(self) -> None:
        _CalibrationRule.__post_init__(self)
        self._require_threshold(self.minimum, "minimum")


@dataclass(frozen=True, slots=True, kw_only=True)
class MaximumCalibrationRule(_CalibrationRule):
    """Require a calibration value to be less than or equal to a maximum."""

    maximum: QuantityValue

    def __post_init__(self) -> None:
        _CalibrationRule.__post_init__(self)
        self._require_threshold(self.maximum, "maximum")


@dataclass(frozen=True, slots=True, kw_only=True)
class BoundedCalibrationRule(_CalibrationRule):
    """Require a calibration value to lie within an inclusive interval."""

    minimum: QuantityValue
    maximum: QuantityValue

    def __post_init__(self) -> None:
        _CalibrationRule.__post_init__(self)
        minimum = self._require_threshold(self.minimum, "minimum")
        maximum = self._require_threshold(self.maximum, "maximum")
        if minimum.canonical_magnitude() > maximum.canonical_magnitude():
            raise InvalidCalibrationRuleError("A bounded rule minimum cannot exceed its maximum.")


@dataclass(frozen=True, slots=True, kw_only=True)
class ExactCalibrationRule(_CalibrationRule):
    """Require canonical physical equality with one exact value."""

    exact_value: QuantityValue

    def __post_init__(self) -> None:
        _CalibrationRule.__post_init__(self)
        self._require_threshold(self.exact_value, "exact_value")


_RULE_TYPES = (
    MinimumCalibrationRule,
    MaximumCalibrationRule,
    BoundedCalibrationRule,
    ExactCalibrationRule,
)

_Rule = (
    MinimumCalibrationRule | MaximumCalibrationRule | BoundedCalibrationRule | ExactCalibrationRule
)


@dataclass(frozen=True, slots=True)
class CalibrationRuleSet:
    """Immutable ordered snapshot of uniquely identified calibration rules."""

    rule_set_id: EngineeringIdentifier
    rules: tuple[_Rule, ...]
    description: str | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.rule_set_id, "rule_set_id")
        _require_text(self.description, "description", optional=True)
        if type(self.rules) is not tuple or not self.rules:
            raise InvalidCalibrationRuleError("rules must be a nonempty immutable tuple.")
        if any(type(rule) not in _RULE_TYPES for rule in self.rules):
            raise InvalidCalibrationRuleError(
                "Every rule must be a supported immutable calibration rule."
            )
        rule_ids = tuple(rule.rule_id for rule in self.rules)
        if len(set(rule_ids)) != len(rule_ids):
            raise InvalidCalibrationRuleError("Rule identities must be unique within a rule set.")


@dataclass(frozen=True, slots=True)
class CalibrationRuleFinding:
    """Deterministic immutable finding for one rule and exact cell target."""

    evaluation_id: EngineeringIdentifier
    rule_set_id: EngineeringIdentifier
    rule_id: EngineeringIdentifier
    calibration_id: EngineeringIdentifier
    revision_id: EngineeringIdentifier
    address: CalibrationCellAddress
    evaluated_value: QuantityValue
    value_role: RuleValueRole
    disposition: RuleFindingDisposition
    severity: RuleSeverity
    explanation: str
    proposal_id: EngineeringIdentifier | None = None
    change_id: EngineeringIdentifier | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "evaluation_id",
            "rule_set_id",
            "rule_id",
            "calibration_id",
            "revision_id",
        ):
            _require_identifier(getattr(self, field_name), field_name)
        if type(self.address) is not CalibrationCellAddress:
            raise InvalidCalibrationRuleError("address must be a CalibrationCellAddress.")
        if type(self.evaluated_value) is not QuantityValue:
            raise InvalidCalibrationRuleError("evaluated_value must be a QuantityValue.")
        if type(self.value_role) is not RuleValueRole:
            raise InvalidCalibrationRuleError("value_role must be a RuleValueRole.")
        if type(self.disposition) is not RuleFindingDisposition:
            raise InvalidCalibrationRuleError("disposition must be a RuleFindingDisposition.")
        if type(self.severity) is not RuleSeverity:
            raise InvalidCalibrationRuleError("severity must be a RuleSeverity.")
        _require_text(self.explanation, "explanation")
        _require_identifier(
            self.proposal_id, "proposal_id"
        ) if self.proposal_id is not None else None
        _require_identifier(self.change_id, "change_id") if self.change_id is not None else None
        if self.value_role is RuleValueRole.AUTHORITATIVE:
            if self.proposal_id is not None or self.change_id is not None:
                raise InvalidCalibrationRuleError(
                    "Authoritative findings cannot carry proposal or change identities."
                )
        elif self.proposal_id is None or self.change_id is None:
            raise InvalidCalibrationRuleError(
                "Proposed findings require proposal and change identities."
            )

    @property
    def finding_key(self) -> tuple[object, ...]:
        """Return the deterministic composite identity of this finding."""

        return (
            self.evaluation_id,
            self.rule_set_id,
            self.rule_id,
            self.calibration_id,
            self.revision_id,
            self.value_role,
            self.address.table_id,
            self.address.coordinate,
            self.proposal_id,
            self.change_id,
        )


@dataclass(frozen=True, slots=True)
class CalibrationRuleEvaluation:
    """Immutable evaluation output retaining the exact rule-set snapshot."""

    evaluation_id: EngineeringIdentifier
    rule_set: CalibrationRuleSet
    calibration_id: EngineeringIdentifier
    revision_id: EngineeringIdentifier
    value_role: RuleValueRole
    findings: tuple[CalibrationRuleFinding, ...]
    proposal_id: EngineeringIdentifier | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.evaluation_id, "evaluation_id")
        _require_identifier(self.calibration_id, "calibration_id")
        _require_identifier(self.revision_id, "revision_id")
        if type(self.rule_set) is not CalibrationRuleSet:
            raise InvalidCalibrationRuleError("rule_set must be a CalibrationRuleSet.")
        if type(self.value_role) is not RuleValueRole:
            raise InvalidCalibrationRuleError("value_role must be a RuleValueRole.")
        if type(self.findings) is not tuple:
            raise InvalidCalibrationRuleError("findings must be an immutable tuple.")
        if any(type(item) is not CalibrationRuleFinding for item in self.findings):
            raise InvalidCalibrationRuleError("Every finding must be a CalibrationRuleFinding.")
        if self.proposal_id is not None:
            _require_identifier(self.proposal_id, "proposal_id")
        if self.value_role is RuleValueRole.AUTHORITATIVE and self.proposal_id is not None:
            raise InvalidCalibrationRuleError(
                "Authoritative evaluations cannot carry a proposal identity."
            )
        if self.value_role is RuleValueRole.PROPOSED and self.proposal_id is None:
            raise InvalidCalibrationRuleError("Proposed evaluations require a proposal identity.")

        rules_by_id = {rule.rule_id: rule for rule in self.rule_set.rules}
        finding_keys = []
        for finding in self.findings:
            if (
                finding.evaluation_id != self.evaluation_id
                or finding.rule_set_id != self.rule_set.rule_set_id
                or finding.calibration_id != self.calibration_id
                or finding.revision_id != self.revision_id
                or finding.value_role is not self.value_role
                or finding.proposal_id != self.proposal_id
            ):
                raise InvalidCalibrationRuleError(
                    "Finding context must exactly match its rule evaluation."
                )
            rule = rules_by_id.get(finding.rule_id)
            if rule is None or rule.severity is not finding.severity:
                raise InvalidCalibrationRuleError(
                    "Finding rule identity and severity must match the retained rule set."
                )
            finding_keys.append(finding.finding_key)
        if len(set(finding_keys)) != len(finding_keys):
            raise InvalidCalibrationRuleError(
                "Finding identities must be unique within an evaluation."
            )

    @property
    def rule_set_id(self) -> EngineeringIdentifier:
        """Return the identity of the retained immutable rule-set snapshot."""

        return self.rule_set.rule_set_id


def _require_rule_set(value: object) -> CalibrationRuleSet:
    if type(value) is not CalibrationRuleSet:
        raise CalibrationRuleEvaluationError("rule_set must be a CalibrationRuleSet.")
    return value


def _require_evaluation_id(value: object) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise CalibrationRuleEvaluationError("evaluation_id must be an EngineeringIdentifier.")
    return value


def _require_revision(value: object) -> CalibrationRevision:
    if type(value) is not CalibrationRevision:
        raise CalibrationRuleEvaluationError("revision must be a CalibrationRevision.")
    return value


def _resolve_table(
    revision: CalibrationRevision,
    table_id: EngineeringIdentifier,
) -> CalibrationTable:
    try:
        table = revision.get_table(table_id)
    except InvalidCalibrationError as error:
        raise CalibrationRuleEvaluationError(
            "The requested table does not exist in the supplied revision."
        ) from error
    if type(table) is not CalibrationTable:
        raise CalibrationRuleEvaluationError(
            "The supplied revision contains an unsupported calibration table type."
        )
    return table


def _resolve_cell(
    table: CalibrationTable,
    address: CalibrationCellAddress,
) -> CalibrationCell:
    try:
        return table.resolve(address)
    except InvalidCalibrationError as error:
        raise CalibrationRuleEvaluationError(
            "The requested cell cannot be resolved in the supplied table."
        ) from error


def _coordinates(table: CalibrationTable) -> Iterator[tuple[int, ...]]:
    return product(*(range(length) for length in table.definition.shape))


def _decimal_text(value: Decimal) -> str:
    if value.is_zero():
        return "0"
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _finding_for_value(
    *,
    evaluation_id: EngineeringIdentifier,
    rule_set: CalibrationRuleSet,
    rule: _Rule,
    calibration_id: EngineeringIdentifier,
    revision_id: EngineeringIdentifier,
    table: CalibrationTable,
    address: CalibrationCellAddress,
    value: QuantityValue,
    value_role: RuleValueRole,
    proposal_id: EngineeringIdentifier | None = None,
    change_id: EngineeringIdentifier | None = None,
) -> CalibrationRuleFinding:
    quantity = table.definition.value_quantity
    if value.dimension != quantity.dimension:
        raise CalibrationRuleEvaluationError(
            "Evaluated value dimension does not match the table's canonical quantity."
        )
    if not _temperature_unit_is_compatible(value, quantity):
        raise CalibrationRuleEvaluationError(
            "Evaluated temperature unit semantics do not match the table quantity."
        )

    canonical_value = value.canonical_magnitude()
    evaluated_value = QuantityValue(
        magnitude=canonical_value,
        unit=quantity.canonical_unit,
    )

    if rule.quantity.quantity_id != quantity.quantity_id:
        disposition = RuleFindingDisposition.NOT_APPLICABLE
        explanation = "Rule quantity identity does not match the target quantity identity."
    elif quantity.semantic_status is QuantitySemanticStatus.REQUIRES_REFERENCE:
        disposition = RuleFindingDisposition.INDETERMINATE
        explanation = "The applicable quantity requires semantic reference context that is absent."
    else:
        disposition, explanation = _compare_value(rule, canonical_value)

    return CalibrationRuleFinding(
        evaluation_id=evaluation_id,
        rule_set_id=rule_set.rule_set_id,
        rule_id=rule.rule_id,
        calibration_id=calibration_id,
        revision_id=revision_id,
        address=address,
        evaluated_value=evaluated_value,
        value_role=value_role,
        disposition=disposition,
        severity=rule.severity,
        explanation=explanation,
        proposal_id=proposal_id,
        change_id=change_id,
    )


def _compare_value(rule: _Rule, value: Decimal) -> tuple[RuleFindingDisposition, str]:
    unit_symbol = rule.quantity.canonical_unit.symbol
    value_text = _decimal_text(value)
    if type(rule) is MinimumCalibrationRule:
        threshold = rule.minimum.canonical_magnitude()
        threshold_text = _decimal_text(threshold)
        if value < threshold:
            return (
                RuleFindingDisposition.VIOLATION,
                f"{value_text} {unit_symbol} is below the minimum {threshold_text} {unit_symbol}.",
            )
        return (
            RuleFindingDisposition.PASS,
            f"{value_text} {unit_symbol} meets the minimum {threshold_text} {unit_symbol}.",
        )
    if type(rule) is MaximumCalibrationRule:
        threshold = rule.maximum.canonical_magnitude()
        threshold_text = _decimal_text(threshold)
        if value > threshold:
            return (
                RuleFindingDisposition.VIOLATION,
                f"{value_text} {unit_symbol} exceeds the maximum {threshold_text} {unit_symbol}.",
            )
        return (
            RuleFindingDisposition.PASS,
            f"{value_text} {unit_symbol} meets the maximum {threshold_text} {unit_symbol}.",
        )
    if type(rule) is BoundedCalibrationRule:
        minimum = rule.minimum.canonical_magnitude()
        maximum = rule.maximum.canonical_magnitude()
        if value < minimum or value > maximum:
            return (
                RuleFindingDisposition.VIOLATION,
                f"{value_text} {unit_symbol} is outside the inclusive bounds "
                f"{_decimal_text(minimum)} to {_decimal_text(maximum)} {unit_symbol}.",
            )
        return (
            RuleFindingDisposition.PASS,
            f"{value_text} {unit_symbol} is within the inclusive bounds "
            f"{_decimal_text(minimum)} to {_decimal_text(maximum)} {unit_symbol}.",
        )

    exact_value = rule.exact_value.canonical_magnitude()
    if value == exact_value:
        return (
            RuleFindingDisposition.PASS,
            f"{value_text} {unit_symbol} equals the exact value "
            f"{_decimal_text(exact_value)} {unit_symbol}.",
        )
    return (
        RuleFindingDisposition.VIOLATION,
        f"{value_text} {unit_symbol} differs from the exact value "
        f"{_decimal_text(exact_value)} {unit_symbol}.",
    )


def _make_evaluation(
    *,
    evaluation_id: EngineeringIdentifier,
    rule_set: CalibrationRuleSet,
    revision: CalibrationRevision,
    findings: tuple[CalibrationRuleFinding, ...],
    value_role: RuleValueRole,
    proposal_id: EngineeringIdentifier | None = None,
) -> CalibrationRuleEvaluation:
    return CalibrationRuleEvaluation(
        evaluation_id=evaluation_id,
        rule_set=rule_set,
        calibration_id=revision.calibration_id,
        revision_id=revision.revision_id,
        value_role=value_role,
        findings=findings,
        proposal_id=proposal_id,
    )


def evaluate_calibration_cell(
    rule_set: CalibrationRuleSet,
    revision: CalibrationRevision,
    address: CalibrationCellAddress,
    evaluation_id: EngineeringIdentifier,
) -> CalibrationRuleEvaluation:
    """Evaluate every rule against one exact authoritative cell."""

    selected_rules = _require_rule_set(rule_set)
    selected_revision = _require_revision(revision)
    selected_evaluation_id = _require_evaluation_id(evaluation_id)
    if type(address) is not CalibrationCellAddress:
        raise CalibrationRuleEvaluationError("address must be a CalibrationCellAddress.")
    table = _resolve_table(selected_revision, address.table_id)
    cell = _resolve_cell(table, address)
    findings = tuple(
        _finding_for_value(
            evaluation_id=selected_evaluation_id,
            rule_set=selected_rules,
            rule=rule,
            calibration_id=selected_revision.calibration_id,
            revision_id=selected_revision.revision_id,
            table=table,
            address=address,
            value=cell.value,
            value_role=RuleValueRole.AUTHORITATIVE,
        )
        for rule in selected_rules.rules
    )
    return _make_evaluation(
        evaluation_id=selected_evaluation_id,
        rule_set=selected_rules,
        revision=selected_revision,
        findings=findings,
        value_role=RuleValueRole.AUTHORITATIVE,
    )


def evaluate_calibration_table(
    rule_set: CalibrationRuleSet,
    revision: CalibrationRevision,
    table_id: EngineeringIdentifier,
    evaluation_id: EngineeringIdentifier,
) -> CalibrationRuleEvaluation:
    """Evaluate only quantity-applicable rules over one table's exact cells."""

    selected_rules = _require_rule_set(rule_set)
    selected_revision = _require_revision(revision)
    selected_evaluation_id = _require_evaluation_id(evaluation_id)
    _require_identifier(table_id, "table_id")
    table = _resolve_table(selected_revision, table_id)
    findings = []
    for rule in selected_rules.rules:
        if rule.quantity.quantity_id != table.definition.value_quantity_id:
            continue
        for coordinate in _coordinates(table):
            address = CalibrationCellAddress(table_id=table_id, coordinate=coordinate)
            cell = _resolve_cell(table, address)
            findings.append(
                _finding_for_value(
                    evaluation_id=selected_evaluation_id,
                    rule_set=selected_rules,
                    rule=rule,
                    calibration_id=selected_revision.calibration_id,
                    revision_id=selected_revision.revision_id,
                    table=table,
                    address=address,
                    value=cell.value,
                    value_role=RuleValueRole.AUTHORITATIVE,
                )
            )
    return _make_evaluation(
        evaluation_id=selected_evaluation_id,
        rule_set=selected_rules,
        revision=selected_revision,
        findings=tuple(findings),
        value_role=RuleValueRole.AUTHORITATIVE,
    )


def evaluate_calibration_revision(
    rule_set: CalibrationRuleSet,
    revision: CalibrationRevision,
    evaluation_id: EngineeringIdentifier,
) -> CalibrationRuleEvaluation:
    """Evaluate each applicable rule independently over all revision cells."""

    selected_rules = _require_rule_set(rule_set)
    selected_revision = _require_revision(revision)
    selected_evaluation_id = _require_evaluation_id(evaluation_id)
    findings = []
    for rule in selected_rules.rules:
        for table in selected_revision.tables:
            if table.definition.value_quantity_id != rule.quantity.quantity_id:
                continue
            if type(table) is not CalibrationTable:
                raise CalibrationRuleEvaluationError(
                    "The supplied revision contains an unsupported calibration table type."
                )
            for coordinate in _coordinates(table):
                address = CalibrationCellAddress(
                    table_id=table.definition.table_id,
                    coordinate=coordinate,
                )
                cell = _resolve_cell(table, address)
                findings.append(
                    _finding_for_value(
                        evaluation_id=selected_evaluation_id,
                        rule_set=selected_rules,
                        rule=rule,
                        calibration_id=selected_revision.calibration_id,
                        revision_id=selected_revision.revision_id,
                        table=table,
                        address=address,
                        value=cell.value,
                        value_role=RuleValueRole.AUTHORITATIVE,
                    )
                )
    return _make_evaluation(
        evaluation_id=selected_evaluation_id,
        rule_set=selected_rules,
        revision=selected_revision,
        findings=tuple(findings),
        value_role=RuleValueRole.AUTHORITATIVE,
    )


def evaluate_calibration_proposal(
    rule_set: CalibrationRuleSet,
    proposal: CalibrationProposal,
    base_revision: CalibrationRevision,
    evaluation_id: EngineeringIdentifier,
) -> CalibrationRuleEvaluation:
    """Evaluate proposed values only after DOMAIN-0007 exact-base validation."""

    validate_calibration_proposal(proposal, base_revision)
    selected_rules = _require_rule_set(rule_set)
    selected_evaluation_id = _require_evaluation_id(evaluation_id)
    findings = []
    for rule in selected_rules.rules:
        for change in proposal.changes:
            table = _resolve_table(base_revision, change.address.table_id)
            if table.definition.value_quantity_id != rule.quantity.quantity_id:
                continue
            findings.append(
                _finding_for_value(
                    evaluation_id=selected_evaluation_id,
                    rule_set=selected_rules,
                    rule=rule,
                    calibration_id=base_revision.calibration_id,
                    revision_id=base_revision.revision_id,
                    table=table,
                    address=change.address,
                    value=change.proposed_value,
                    value_role=RuleValueRole.PROPOSED,
                    proposal_id=proposal.proposal_id,
                    change_id=change.change_id,
                )
            )
    return _make_evaluation(
        evaluation_id=selected_evaluation_id,
        rule_set=selected_rules,
        revision=base_revision,
        findings=tuple(findings),
        value_role=RuleValueRole.PROPOSED,
        proposal_id=proposal.proposal_id,
    )
