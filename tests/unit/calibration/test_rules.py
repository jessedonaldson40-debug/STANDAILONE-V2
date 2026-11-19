from dataclasses import FrozenInstanceError, fields, replace
from decimal import Decimal

import pytest

from standailone.calibration import (
    BoundedCalibrationRule,
    CalibrationAxis,
    CalibrationCellAddress,
    CalibrationCellChange,
    CalibrationProposal,
    CalibrationRevision,
    CalibrationRuleError,
    CalibrationRuleEvaluation,
    CalibrationRuleEvaluationError,
    CalibrationRuleFinding,
    CalibrationRuleSet,
    CalibrationTable,
    CalibrationTableDefinition,
    ExactCalibrationRule,
    InvalidCalibrationProposalError,
    InvalidCalibrationRuleError,
    MaximumCalibrationRule,
    MinimumCalibrationRule,
    RuleFindingDisposition,
    RuleSeverity,
    RuleValueRole,
    evaluate_calibration_cell,
    evaluate_calibration_proposal,
    evaluate_calibration_revision,
    evaluate_calibration_table,
)
from standailone.calibration.errors import InvalidCalibrationError
from standailone.calibration.proposal_errors import CalibrationProposalConflictError
from standailone.domain.automotive_quantities import (
    AUTOMOTIVE_QUANTITY_DEFINITIONS,
    BOOST_GAUGE_PRESSURE,
    COOLANT_TEMPERATURE,
    ENGINE_SPEED,
    FUEL_RAIL_PRESSURE,
    IGNITION_ADVANCE,
    MANIFOLD_ABSOLUTE_PRESSURE,
)
from standailone.domain.automotive_units import (
    DEGREE,
    DEGREE_CELSIUS,
    DELTA_DEGREE_CELSIUS,
    KELVIN,
    KILOPASCAL,
    RADIAN_PER_SECOND,
    REVOLUTION_PER_MINUTE,
)
from standailone.domain.errors import DomainError
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import TEMPERATURE, EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue
from standailone.domain.units import UnitDefinition

TABLE_ID = EngineeringIdentifier("table", "engine_speed")
CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
REVISION_ID = EngineeringIdentifier("revision", "r1")
RULE_SET_ID = EngineeringIdentifier("calibration-rule-set", "limits-v1")
EVALUATION_ID = EngineeringIdentifier("calibration-rule-evaluation", "eval-1")


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def quantity(magnitude: str | Decimal, unit: UnitDefinition) -> QuantityValue:
    return QuantityValue(Decimal(magnitude), unit)


def evidence(value: str, evidence_type: EvidenceType = EvidenceType.DOCUMENT) -> EvidenceReference:
    return EvidenceReference(
        evidence_id=identifier("evidence", value),
        evidence_type=evidence_type,
    )


def rule_metadata(
    *,
    rule_id: EngineeringIdentifier | None = None,
    quantity_definition=ENGINE_SPEED,
    severity: RuleSeverity = RuleSeverity.WARNING,
    evidence_items: tuple[EvidenceReference, ...] = (),
) -> dict[str, object]:
    return {
        "rule_id": rule_id or identifier("calibration-rule", "rule-1"),
        "name": "Engine speed limit",
        "quantity": quantity_definition,
        "severity": severity,
        "rationale": "Keep engine speed within an explicitly governed operating bound.",
        "evidence": evidence_items,
    }


def minimum_rule(
    value: str = "1000",
    unit: UnitDefinition = REVOLUTION_PER_MINUTE,
    *,
    rule_id: EngineeringIdentifier | None = None,
    quantity_definition=ENGINE_SPEED,
    severity: RuleSeverity = RuleSeverity.WARNING,
    evidence_items: tuple[EvidenceReference, ...] = (),
) -> MinimumCalibrationRule:
    return MinimumCalibrationRule(
        **rule_metadata(
            rule_id=rule_id,
            quantity_definition=quantity_definition,
            severity=severity,
            evidence_items=evidence_items,
        ),
        minimum=quantity(value, unit),
    )


def maximum_rule(
    value: str = "6000",
    unit: UnitDefinition = REVOLUTION_PER_MINUTE,
    *,
    rule_id: EngineeringIdentifier | None = None,
    quantity_definition=ENGINE_SPEED,
    severity: RuleSeverity = RuleSeverity.WARNING,
    evidence_items: tuple[EvidenceReference, ...] = (),
) -> MaximumCalibrationRule:
    return MaximumCalibrationRule(
        **rule_metadata(
            rule_id=rule_id,
            quantity_definition=quantity_definition,
            severity=severity,
            evidence_items=evidence_items,
        ),
        maximum=quantity(value, unit),
    )


def bounded_rule(
    minimum: str = "1000",
    maximum: str = "6000",
    unit: UnitDefinition = REVOLUTION_PER_MINUTE,
    *,
    rule_id: EngineeringIdentifier | None = None,
    quantity_definition=ENGINE_SPEED,
) -> BoundedCalibrationRule:
    return BoundedCalibrationRule(
        **rule_metadata(rule_id=rule_id, quantity_definition=quantity_definition),
        minimum=quantity(minimum, unit),
        maximum=quantity(maximum, unit),
    )


def exact_rule(
    value: str = "3000",
    unit: UnitDefinition = REVOLUTION_PER_MINUTE,
    *,
    rule_id: EngineeringIdentifier | None = None,
    quantity_definition=ENGINE_SPEED,
) -> ExactCalibrationRule:
    return ExactCalibrationRule(
        **rule_metadata(rule_id=rule_id, quantity_definition=quantity_definition),
        exact_value=quantity(value, unit),
    )


def rule_set(*rules) -> CalibrationRuleSet:
    return CalibrationRuleSet(rule_set_id=RULE_SET_ID, rules=rules)


def speed_axis() -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=identifier("axis", "engine_speed"),
        quantity=ENGINE_SPEED,
        breakpoints=(
            quantity("1000", REVOLUTION_PER_MINUTE),
            quantity("2000", REVOLUTION_PER_MINUTE),
        ),
    )


def pressure_axis() -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=identifier("axis", "manifold_pressure"),
        quantity=MANIFOLD_ABSOLUTE_PRESSURE,
        breakpoints=(
            quantity("40", KILOPASCAL),
            quantity("80", KILOPASCAL),
        ),
    )


def revision(
    values: tuple[QuantityValue, ...] = (quantity("3000", REVOLUTION_PER_MINUTE),),
    *,
    quantity_definition=ENGINE_SPEED,
    axes: tuple[CalibrationAxis, ...] = (),
    table_id: EngineeringIdentifier = TABLE_ID,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    revision_id: EngineeringIdentifier = REVISION_ID,
) -> CalibrationRevision:
    table_definition = CalibrationTableDefinition(
        table_id=table_id,
        value_quantity=quantity_definition,
        axes=axes,
    )
    table = CalibrationTable(definition=table_definition, values=values)
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(table,),
    )


def proposal_for(
    expected: QuantityValue,
    proposed: QuantityValue,
    *,
    address: CalibrationCellAddress | None = None,
    proposal_id: EngineeringIdentifier | None = None,
) -> CalibrationProposal:
    change = CalibrationCellChange(
        change_id=identifier("calibration-change", "change-1"),
        address=address or CalibrationCellAddress(TABLE_ID, ()),
        expected_current_value=expected,
        proposed_value=proposed,
        provenance=ProvenanceKind.USER_PROVIDED,
        evidence=(evidence("user-supplied-calibration"),),
    )
    return CalibrationProposal(
        proposal_id=proposal_id or identifier("calibration-proposal", "proposal-1"),
        calibration_id=CALIBRATION_ID,
        base_revision_id=REVISION_ID,
        changes=(change,),
    )


def eval_cell(
    rules: CalibrationRuleSet,
    source: CalibrationRevision,
    address: CalibrationCellAddress | None = None,
    eval_id: EngineeringIdentifier = EVALUATION_ID,
) -> CalibrationRuleEvaluation:
    return evaluate_calibration_cell(
        rules,
        source,
        address or CalibrationCellAddress(TABLE_ID, ()),
        eval_id,
    )


@pytest.mark.parametrize(
    ("rule", "rule_type", "threshold_fields"),
    [
        (minimum_rule(), MinimumCalibrationRule, {"minimum"}),
        (maximum_rule(), MaximumCalibrationRule, {"maximum"}),
        (bounded_rule(), BoundedCalibrationRule, {"minimum", "maximum"}),
        (exact_rule(), ExactCalibrationRule, {"exact_value"}),
    ],
)
def test_rule_types_expose_only_their_meaningful_thresholds(
    rule: object,
    rule_type: type,
    threshold_fields: set[str],
) -> None:
    assert type(rule) is rule_type
    names = {field.name for field in fields(rule)}
    assert names.intersection({"minimum", "maximum", "exact_value"}) == threshold_fields
    assert "callback" not in names
    assert "expression" not in names


def test_rule_constructors_require_only_their_explicit_threshold_fields() -> None:
    metadata = rule_metadata()
    with pytest.raises(TypeError):
        MinimumCalibrationRule(**metadata)
    with pytest.raises(TypeError):
        MaximumCalibrationRule(**metadata)
    with pytest.raises(TypeError):
        BoundedCalibrationRule(**metadata, minimum=quantity("1", REVOLUTION_PER_MINUTE))
    with pytest.raises(TypeError):
        ExactCalibrationRule(**metadata, minimum=quantity("1", REVOLUTION_PER_MINUTE))
    with pytest.raises(TypeError):
        MinimumCalibrationRule(
            **metadata,
            minimum=quantity("1", REVOLUTION_PER_MINUTE),
            maximum=quantity("2", REVOLUTION_PER_MINUTE),
        )


@pytest.mark.parametrize(
    ("rule_factory", "value", "expected"),
    [
        (lambda: minimum_rule("3000"), "2000", RuleFindingDisposition.VIOLATION),
        (lambda: minimum_rule("3000"), "3000", RuleFindingDisposition.PASS),
        (lambda: minimum_rule("3000"), "4000", RuleFindingDisposition.PASS),
        (lambda: maximum_rule("3000"), "2000", RuleFindingDisposition.PASS),
        (lambda: maximum_rule("3000"), "3000", RuleFindingDisposition.PASS),
        (lambda: maximum_rule("3000"), "4000", RuleFindingDisposition.VIOLATION),
    ],
)
def test_minimum_and_maximum_boundaries_are_exact(
    rule_factory,
    value: str,
    expected: RuleFindingDisposition,
) -> None:
    evaluated = eval_cell(
        rule_set(rule_factory()),
        revision((quantity(value, REVOLUTION_PER_MINUTE),)),
    )

    assert evaluated.findings[0].disposition is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("999", RuleFindingDisposition.VIOLATION),
        ("1000", RuleFindingDisposition.PASS),
        ("6000", RuleFindingDisposition.PASS),
        ("6001", RuleFindingDisposition.VIOLATION),
    ],
)
def test_bounded_rule_uses_inclusive_physical_interval(
    value: str,
    expected: RuleFindingDisposition,
) -> None:
    result = eval_cell(
        rule_set(bounded_rule()),
        revision((quantity(value, REVOLUTION_PER_MINUTE),)),
    )

    assert result.findings[0].disposition is expected


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        ("3000", REVOLUTION_PER_MINUTE, RuleFindingDisposition.PASS),
        ("4000", REVOLUTION_PER_MINUTE, RuleFindingDisposition.VIOLATION),
    ],
)
def test_exact_rule_compares_canonical_decimal_values(
    value: str,
    unit: UnitDefinition,
    expected: RuleFindingDisposition,
) -> None:
    result = eval_cell(
        rule_set(exact_rule("3000")),
        revision((quantity(value, unit),)),
    )

    assert result.findings[0].disposition is expected


def test_equivalent_compatible_units_produce_identical_findings() -> None:
    rules = rule_set(minimum_rule("1000", REVOLUTION_PER_MINUTE))
    rpm_value = quantity("3000", REVOLUTION_PER_MINUTE)
    rad_per_second_value = quantity(
        str(rpm_value.canonical_magnitude()),
        RADIAN_PER_SECOND,
    )

    rpm_result = eval_cell(rules, revision((rpm_value,)))
    canonical_result = eval_cell(rules, revision((rad_per_second_value,)))

    assert rpm_result.findings == canonical_result.findings
    assert rpm_result.findings[0].evaluated_value.unit is ENGINE_SPEED.canonical_unit
    assert rpm_result.findings[0].finding_key == canonical_result.findings[0].finding_key


def test_affine_absolute_temperature_thresholds_compare_in_canonical_units() -> None:
    maximum = MaximumCalibrationRule(
        **rule_metadata(quantity_definition=COOLANT_TEMPERATURE),
        maximum=quantity("273.15", KELVIN),
    )
    rules = rule_set(maximum)
    celsius_result = eval_cell(
        rules,
        revision(
            (quantity("0", DEGREE_CELSIUS),),
            quantity_definition=COOLANT_TEMPERATURE,
        ),
    )
    kelvin_result = eval_cell(
        rules,
        revision(
            (quantity("273.15", KELVIN),),
            quantity_definition=COOLANT_TEMPERATURE,
        ),
    )

    assert celsius_result.findings == kelvin_result.findings
    assert celsius_result.findings[0].evaluated_value == quantity("273.15", KELVIN)
    assert celsius_result.findings[0].disposition is RuleFindingDisposition.PASS


@pytest.mark.parametrize(
    ("unit", "magnitude"),
    [
        (KELVIN, "273.15"),
        (DEGREE_CELSIUS, "0"),
    ],
)
def test_absolute_temperature_accepts_only_canonical_or_preferred_units(
    unit: UnitDefinition,
    magnitude: str,
) -> None:
    rule = MaximumCalibrationRule(
        **rule_metadata(quantity_definition=COOLANT_TEMPERATURE),
        maximum=quantity(magnitude, unit),
    )
    result = eval_cell(
        rule_set(rule),
        revision(
            (quantity(magnitude, unit),),
            quantity_definition=COOLANT_TEMPERATURE,
        ),
    )

    assert result.findings[0].disposition is RuleFindingDisposition.PASS


def test_absolute_temperature_rule_rejects_delta_unit_threshold() -> None:
    with pytest.raises(InvalidCalibrationRuleError):
        MaximumCalibrationRule(
            **rule_metadata(quantity_definition=COOLANT_TEMPERATURE),
            maximum=quantity("20", DELTA_DEGREE_CELSIUS),
        )


def test_absolute_temperature_rejects_dimension_compatible_unauthorized_unit() -> None:
    fahrenheit = UnitDefinition(
        unit_id=identifier("unit", "fahrenheit"),
        symbol="degF",
        dimension=TEMPERATURE,
        scale_to_canonical=Decimal(5) / Decimal(9),
        offset_to_canonical=Decimal("255.3722222222222222222222222"),
    )

    with pytest.raises(InvalidCalibrationRuleError):
        MaximumCalibrationRule(
            **rule_metadata(quantity_definition=COOLANT_TEMPERATURE),
            maximum=quantity("32", fahrenheit),
        )

    rules = rule_set(maximum_rule("300", KELVIN, quantity_definition=COOLANT_TEMPERATURE))
    source = revision(
        (quantity("32", fahrenheit),),
        quantity_definition=COOLANT_TEMPERATURE,
    )
    with pytest.raises(CalibrationRuleEvaluationError):
        eval_cell(rules, source)


def test_absolute_temperature_evaluation_rejects_delta_unit_calibration_value() -> None:
    rules = rule_set(
        maximum_rule(
            "300",
            KELVIN,
            quantity_definition=COOLANT_TEMPERATURE,
        )
    )
    source = revision(
        (quantity("20", DELTA_DEGREE_CELSIUS),),
        quantity_definition=COOLANT_TEMPERATURE,
    )

    with pytest.raises(CalibrationRuleEvaluationError):
        eval_cell(rules, source)


def test_threshold_dimensions_must_match_canonical_rule_quantity() -> None:
    with pytest.raises(InvalidCalibrationRuleError):
        minimum_rule("10", KILOPASCAL)
    with pytest.raises(InvalidCalibrationRuleError):
        BoundedCalibrationRule(
            **rule_metadata(),
            minimum=quantity("1", REVOLUTION_PER_MINUTE),
            maximum=quantity("2", KILOPASCAL),
        )


def test_bounded_thresholds_are_ordered_by_canonical_magnitude() -> None:
    with pytest.raises(InvalidCalibrationRuleError):
        bounded_rule("4000", "3000")
    with pytest.raises(InvalidCalibrationRuleError):
        bounded_rule(
            "100",
            "1",
            unit=KILOPASCAL,
            quantity_definition=MANIFOLD_ABSOLUTE_PRESSURE,
        )


def test_rules_require_canonical_automotive_quantity_definitions() -> None:
    modified = replace(ENGINE_SPEED, description="A different meaning.")
    unlisted = replace(
        ENGINE_SPEED,
        quantity_id=identifier("quantity", "unlisted_speed"),
    )

    for quantity_definition in (modified, unlisted, object()):
        with pytest.raises(InvalidCalibrationRuleError):
            minimum_rule(quantity_definition=quantity_definition)

    assert any(item is ENGINE_SPEED for item in AUTOMOTIVE_QUANTITY_DEFINITIONS)


def test_same_dimension_different_quantity_identity_is_not_applicable() -> None:
    absolute_pressure_rule = minimum_rule(
        "50",
        KILOPASCAL,
        quantity_definition=MANIFOLD_ABSOLUTE_PRESSURE,
    )
    boost_revision = revision(
        (quantity("70", KILOPASCAL),),
        quantity_definition=BOOST_GAUGE_PRESSURE,
    )

    result = eval_cell(rule_set(absolute_pressure_rule), boost_revision)

    assert result.findings[0].disposition is RuleFindingDisposition.NOT_APPLICABLE
    assert result.findings[0].evaluated_value == quantity(
        quantity("70", KILOPASCAL).canonical_magnitude(),
        BOOST_GAUGE_PRESSURE.canonical_unit,
    )


def test_single_target_evaluation_reports_not_applicable_for_wrong_quantity() -> None:
    result = eval_cell(
        rule_set(minimum_rule()),
        revision(
            (quantity("70", KILOPASCAL),),
            quantity_definition=BOOST_GAUGE_PRESSURE,
        ),
    )

    assert len(result.findings) == 1
    assert result.findings[0].disposition is RuleFindingDisposition.NOT_APPLICABLE


@pytest.mark.parametrize(
    ("quantity_definition", "value"),
    [
        (IGNITION_ADVANCE, quantity("10", DEGREE)),
        (FUEL_RAIL_PRESSURE, quantity("100", KILOPASCAL)),
    ],
)
def test_missing_required_quantity_reference_is_indeterminate(
    quantity_definition,
    value: QuantityValue,
) -> None:
    rule = minimum_rule(
        "1",
        value.unit,
        quantity_definition=quantity_definition,
    )
    result = eval_cell(
        rule_set(rule),
        revision((value,), quantity_definition=quantity_definition),
    )

    assert result.findings[0].disposition is RuleFindingDisposition.INDETERMINATE
    assert "reference context" in result.findings[0].explanation


def test_scalar_curve_and_map_cells_are_evaluated_exactly() -> None:
    scalar = evaluate_calibration_table(
        rule_set(minimum_rule()),
        revision((quantity("3000", REVOLUTION_PER_MINUTE),)),
        TABLE_ID,
        EVALUATION_ID,
    )
    curve_source = revision(
        (
            quantity("500", REVOLUTION_PER_MINUTE),
            quantity("1500", REVOLUTION_PER_MINUTE),
        ),
        axes=(pressure_axis(),),
    )
    curve = evaluate_calibration_table(
        rule_set(minimum_rule()),
        curve_source,
        TABLE_ID,
        identifier("evaluation", "curve"),
    )
    map_source = revision(
        tuple(quantity(value, REVOLUTION_PER_MINUTE) for value in ("500", "1000", "1500", "2000")),
        axes=(speed_axis(), pressure_axis()),
    )
    map_result = evaluate_calibration_table(
        rule_set(minimum_rule()),
        map_source,
        TABLE_ID,
        identifier("evaluation", "map"),
    )

    assert len(scalar.findings) == 1
    assert [finding.address.coordinate for finding in curve.findings] == [(0,), (1,)]
    assert [finding.disposition for finding in curve.findings] == [
        RuleFindingDisposition.VIOLATION,
        RuleFindingDisposition.PASS,
    ]
    assert [finding.address.coordinate for finding in map_result.findings] == [
        (0, 0),
        (0, 1),
        (1, 0),
        (1, 1),
    ]
    assert [finding.evaluated_value.magnitude for finding in map_result.findings] == [
        quantity("500", REVOLUTION_PER_MINUTE).canonical_magnitude(),
        quantity("1000", REVOLUTION_PER_MINUTE).canonical_magnitude(),
        quantity("1500", REVOLUTION_PER_MINUTE).canonical_magnitude(),
        quantity("2000", REVOLUTION_PER_MINUTE).canonical_magnitude(),
    ]


def test_table_and_revision_bulk_evaluations_filter_unrelated_quantities() -> None:
    speed_table_id = identifier("table", "speed")
    pressure_table_id = identifier("table", "boost")
    speed_table = CalibrationTable(
        CalibrationTableDefinition(speed_table_id, ENGINE_SPEED),
        (quantity("2000", REVOLUTION_PER_MINUTE),),
    )
    pressure_table = CalibrationTable(
        CalibrationTableDefinition(pressure_table_id, BOOST_GAUGE_PRESSURE),
        (quantity("50", KILOPASCAL),),
    )
    source = CalibrationRevision(
        revision_id=REVISION_ID,
        calibration_id=CALIBRATION_ID,
        tables=(speed_table, pressure_table),
    )
    rules = rule_set(
        minimum_rule("1000", rule_id=identifier("rule", "speed")),
        minimum_rule(
            "40",
            KILOPASCAL,
            rule_id=identifier("rule", "boost"),
            quantity_definition=BOOST_GAUGE_PRESSURE,
        ),
    )

    revision_result = evaluate_calibration_revision(rules, source, EVALUATION_ID)
    pressure_result = evaluate_calibration_table(
        rules,
        source,
        pressure_table_id,
        identifier("evaluation", "boost-table"),
    )

    assert len(revision_result.findings) == 2
    assert [finding.address.table_id for finding in revision_result.findings] == [
        speed_table_id,
        pressure_table_id,
    ]
    assert len(pressure_result.findings) == 1
    assert all(
        finding.disposition is not RuleFindingDisposition.NOT_APPLICABLE
        for finding in revision_result.findings + pressure_result.findings
    )


def test_revision_evaluation_order_preserves_rule_and_row_major_cell_order() -> None:
    first_rule = minimum_rule("1000", rule_id=identifier("rule", "first"))
    second_rule = maximum_rule("9000", rule_id=identifier("rule", "second"))
    source = revision(
        tuple(quantity(value, REVOLUTION_PER_MINUTE) for value in ("1000", "2000", "3000", "4000")),
        axes=(speed_axis(), pressure_axis()),
    )

    result = evaluate_calibration_revision(
        rule_set(first_rule, second_rule),
        source,
        EVALUATION_ID,
    )

    assert [(finding.rule_id, finding.address.coordinate) for finding in result.findings] == [
        (first_rule.rule_id, (0, 0)),
        (first_rule.rule_id, (0, 1)),
        (first_rule.rule_id, (1, 0)),
        (first_rule.rule_id, (1, 1)),
        (second_rule.rule_id, (0, 0)),
        (second_rule.rule_id, (0, 1)),
        (second_rule.rule_id, (1, 0)),
        (second_rule.rule_id, (1, 1)),
    ]


def test_finding_identity_and_explanation_are_deterministic() -> None:
    rules = rule_set(minimum_rule())
    source = revision((quantity("500", REVOLUTION_PER_MINUTE),))
    first = eval_cell(rules, source)
    second = eval_cell(rules, source)

    assert first == second
    assert first.findings[0].finding_key == second.findings[0].finding_key
    assert first.findings[0].explanation == second.findings[0].explanation


def test_authoritative_findings_carry_no_proposal_context() -> None:
    result = eval_cell(rule_set(minimum_rule()), revision())
    finding = result.findings[0]

    assert result.value_role is RuleValueRole.AUTHORITATIVE
    assert finding.value_role is RuleValueRole.AUTHORITATIVE
    assert finding.calibration_id == CALIBRATION_ID
    assert finding.revision_id == REVISION_ID
    assert finding.address == CalibrationCellAddress(TABLE_ID, ())
    assert finding.proposal_id is None
    assert finding.change_id is None


def test_proposed_evaluation_validates_and_evaluates_proposed_value() -> None:
    source = revision((quantity("3000", REVOLUTION_PER_MINUTE),))
    proposal = proposal_for(
        quantity("3000", REVOLUTION_PER_MINUTE),
        quantity("7000", REVOLUTION_PER_MINUTE),
    )
    rules = rule_set(maximum_rule("6000"))

    result = evaluate_calibration_proposal(rules, proposal, source, EVALUATION_ID)
    finding = result.findings[0]

    assert result.value_role is RuleValueRole.PROPOSED
    assert result.proposal_id == proposal.proposal_id
    assert result.rule_set is rules
    assert finding.value_role is RuleValueRole.PROPOSED
    assert finding.proposal_id == proposal.proposal_id
    assert finding.change_id == proposal.changes[0].change_id
    assert finding.evaluated_value == quantity(
        quantity("7000", REVOLUTION_PER_MINUTE).canonical_magnitude(),
        ENGINE_SPEED.canonical_unit,
    )
    assert finding.disposition is RuleFindingDisposition.VIOLATION


def test_current_passes_while_proposed_value_violates() -> None:
    source = revision((quantity("3000", REVOLUTION_PER_MINUTE),))
    rules = rule_set(maximum_rule("4000"))
    proposal = proposal_for(
        quantity("3000", REVOLUTION_PER_MINUTE),
        quantity("5000", REVOLUTION_PER_MINUTE),
    )

    current = evaluate_calibration_revision(rules, source, EVALUATION_ID)
    proposed = evaluate_calibration_proposal(
        rules,
        proposal,
        source,
        identifier("evaluation", "proposed"),
    )

    assert current.findings[0].disposition is RuleFindingDisposition.PASS
    assert proposed.findings[0].disposition is RuleFindingDisposition.VIOLATION
    assert current.findings[0].value_role is RuleValueRole.AUTHORITATIVE
    assert proposed.findings[0].value_role is RuleValueRole.PROPOSED


def test_current_violates_while_proposed_value_passes() -> None:
    source = revision((quantity("5000", REVOLUTION_PER_MINUTE),))
    rules = rule_set(maximum_rule("4000"))
    proposal = proposal_for(
        quantity("5000", REVOLUTION_PER_MINUTE),
        quantity("3000", REVOLUTION_PER_MINUTE),
    )

    current = evaluate_calibration_revision(rules, source, EVALUATION_ID)
    proposed = evaluate_calibration_proposal(
        rules,
        proposal,
        source,
        identifier("evaluation", "proposed"),
    )

    assert current.findings[0].disposition is RuleFindingDisposition.VIOLATION
    assert proposed.findings[0].disposition is RuleFindingDisposition.PASS


def test_stale_proposal_error_is_preserved_before_rule_evaluation() -> None:
    source = revision((quantity("3000", REVOLUTION_PER_MINUTE),))
    stale = proposal_for(
        quantity("2500", REVOLUTION_PER_MINUTE),
        quantity("7000", REVOLUTION_PER_MINUTE),
    )

    with pytest.raises(CalibrationProposalConflictError) as error:
        evaluate_calibration_proposal(
            object(),
            stale,
            source,
            EVALUATION_ID,
        )
    assert type(error.value) is CalibrationProposalConflictError


def test_malformed_proposal_error_is_preserved() -> None:
    source = revision((quantity("3000", REVOLUTION_PER_MINUTE),))
    unknown_target = proposal_for(
        quantity("3000", REVOLUTION_PER_MINUTE),
        quantity("4000", REVOLUTION_PER_MINUTE),
        address=CalibrationCellAddress(identifier("table", "missing"), ()),
    )

    with pytest.raises(InvalidCalibrationProposalError) as error:
        evaluate_calibration_proposal(
            rule_set(maximum_rule()),
            unknown_target,
            source,
            EVALUATION_ID,
        )
    assert type(error.value) is InvalidCalibrationProposalError


def test_single_target_unknown_table_and_bad_coordinate_are_evaluation_errors() -> None:
    rules = rule_set(minimum_rule())
    source = revision(
        (quantity("1000", REVOLUTION_PER_MINUTE), quantity("2000", REVOLUTION_PER_MINUTE)),
        axes=(speed_axis(),),
    )
    for address in (
        CalibrationCellAddress(identifier("table", "missing"), (0,)),
        CalibrationCellAddress(TABLE_ID, ()),
        CalibrationCellAddress(TABLE_ID, (2,)),
    ):
        with pytest.raises(CalibrationRuleEvaluationError) as error:
            eval_cell(rules, source, address)
        assert type(error.value) is CalibrationRuleEvaluationError
        assert isinstance(error.value.__cause__, InvalidCalibrationError)


def test_evaluation_inputs_remain_unchanged_and_snapshot_is_retained() -> None:
    source = revision((quantity("3000", REVOLUTION_PER_MINUTE),))
    proposal = proposal_for(
        quantity("3000", REVOLUTION_PER_MINUTE),
        quantity("7000", REVOLUTION_PER_MINUTE),
    )
    rule = maximum_rule("6000", evidence_items=(evidence("rule-basis"),))
    rules = rule_set(rule)
    table = source.tables[0]
    original_revision_fields = tuple(getattr(source, field.name) for field in fields(source))
    original_table_fields = tuple(getattr(table, field.name) for field in fields(table))
    original_proposal_fields = tuple(getattr(proposal, field.name) for field in fields(proposal))
    original_change_fields = tuple(
        getattr(proposal.changes[0], field.name) for field in fields(proposal.changes[0])
    )
    original_rule_fields = tuple(getattr(rule, field.name) for field in fields(rule))
    original_ruleset_fields = tuple(getattr(rules, field.name) for field in fields(rules))

    result = evaluate_calibration_proposal(rules, proposal, source, EVALUATION_ID)

    assert result.rule_set is rules
    assert (
        tuple(getattr(source, field.name) for field in fields(source)) == original_revision_fields
    )
    assert tuple(getattr(table, field.name) for field in fields(table)) == original_table_fields
    assert (
        tuple(getattr(proposal, field.name) for field in fields(proposal))
        == original_proposal_fields
    )
    assert (
        tuple(getattr(proposal.changes[0], field.name) for field in fields(proposal.changes[0]))
        == original_change_fields
    )
    assert tuple(getattr(rule, field.name) for field in fields(rule)) == original_rule_fields
    assert tuple(getattr(rules, field.name) for field in fields(rules)) == original_ruleset_fields
    assert not hasattr(result, "candidate_revision")
    assert not hasattr(result, "apply")


def test_violations_are_findings_and_never_exceptions() -> None:
    result = eval_cell(
        rule_set(minimum_rule("5000")),
        revision((quantity("1000", REVOLUTION_PER_MINUTE),)),
    )

    assert isinstance(result.findings[0], CalibrationRuleFinding)
    assert result.findings[0].disposition is RuleFindingDisposition.VIOLATION
    assert not isinstance(result.findings[0], BaseException)


def test_severity_has_no_authority_or_release_policy_fields() -> None:
    assert {item.name for item in RuleSeverity} == {
        "ADVISORY",
        "WARNING",
        "ERROR",
        "CRITICAL",
    }
    rule = minimum_rule(severity=RuleSeverity.CRITICAL)
    result = eval_cell(rule_set(rule), revision((quantity("1", REVOLUTION_PER_MINUTE),)))
    evaluation_fields = {field.name for field in fields(result)}
    assert evaluation_fields.isdisjoint(
        {"safe", "is_safe", "approved", "can_release", "deployment_allowed"}
    )


def test_rule_evidence_remains_on_rule_and_is_not_copied_to_findings() -> None:
    basis = evidence("rule-source")
    rule = minimum_rule(evidence_items=(basis,))
    result = eval_cell(rule_set(rule), revision())

    assert result.rule_set.rules[0].evidence == (basis,)
    assert not hasattr(result.findings[0], "evidence")


def test_rule_evidence_ids_must_be_unique_and_tuples_immutable() -> None:
    duplicate = evidence("duplicate")
    with pytest.raises(InvalidCalibrationRuleError):
        minimum_rule(evidence_items=(duplicate, duplicate))
    with pytest.raises(InvalidCalibrationRuleError):
        MinimumCalibrationRule(
            **(rule_metadata() | {"evidence": [evidence("mutable")]}),
            minimum=quantity("1000", REVOLUTION_PER_MINUTE),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("rule_id", "not-an-id"),
        ("name", " "),
        ("name", " padded "),
        ("quantity", object()),
        ("severity", "warning"),
        ("rationale", ""),
        ("description", " padded "),
        ("minimum", object()),
    ],
)
def test_minimum_rule_rejects_invalid_runtime_fields(field: str, value: object) -> None:
    arguments = rule_metadata() | {"minimum": quantity("1000", REVOLUTION_PER_MINUTE)}
    with pytest.raises(InvalidCalibrationRuleError):
        MinimumCalibrationRule(**(arguments | {field: value}))


def test_rule_set_requires_nonempty_immutable_rules_and_unique_ids() -> None:
    with pytest.raises(InvalidCalibrationRuleError):
        CalibrationRuleSet(RULE_SET_ID, ())
    with pytest.raises(InvalidCalibrationRuleError):
        CalibrationRuleSet(RULE_SET_ID, [minimum_rule()])
    duplicate = identifier("calibration-rule", "duplicate")
    with pytest.raises(InvalidCalibrationRuleError):
        rule_set(
            minimum_rule(rule_id=duplicate),
            maximum_rule(rule_id=duplicate),
        )


def test_rule_set_preserves_caller_order_and_snapshot_identity() -> None:
    first = minimum_rule(rule_id=identifier("rule", "first"))
    second = maximum_rule(rule_id=identifier("rule", "second"))
    rules = rule_set(first, second)
    result = eval_cell(rules, revision())

    assert rules.rules == (first, second)
    assert result.rule_set is rules
    assert result.rule_set_id == rules.rule_set_id
    assert [finding.rule_id for finding in result.findings] == [
        first.rule_id,
        second.rule_id,
    ]


def test_all_public_rule_contracts_are_frozen() -> None:
    rules = rule_set(minimum_rule())
    evaluation = eval_cell(rules, revision())
    contracts_and_values = (
        (MinimumCalibrationRule, rules.rules[0]),
        (CalibrationRuleSet, rules),
        (CalibrationRuleFinding, evaluation.findings[0]),
        (CalibrationRuleEvaluation, evaluation),
    )
    for contract, value in contracts_and_values:
        assert "__dataclass_fields__" in contract.__dict__
        field_name = fields(value)[0].name
        with pytest.raises(FrozenInstanceError):
            setattr(value, field_name, getattr(value, field_name))


def test_rule_set_finding_and_evaluation_enforce_exact_runtime_types() -> None:
    rule = minimum_rule()
    rules = rule_set(rule)
    source = revision()
    result = eval_cell(rules, source)
    finding = result.findings[0]

    with pytest.raises(InvalidCalibrationRuleError):
        CalibrationRuleSet("rules", (rule,))
    with pytest.raises(InvalidCalibrationRuleError):
        CalibrationRuleSet(RULE_SET_ID, (object(),))
    with pytest.raises(InvalidCalibrationRuleError):
        replace(finding, address=object())
    with pytest.raises(InvalidCalibrationRuleError):
        replace(finding, evaluated_value=object())
    with pytest.raises(InvalidCalibrationRuleError):
        replace(finding, value_role="authoritative")
    with pytest.raises(InvalidCalibrationRuleError):
        replace(finding, disposition="pass")
    with pytest.raises(InvalidCalibrationRuleError):
        replace(finding, severity="warning")
    with pytest.raises(InvalidCalibrationRuleError):
        replace(result, evaluation_id="evaluation")
    with pytest.raises(InvalidCalibrationRuleError):
        replace(result, rule_set=object())
    with pytest.raises(InvalidCalibrationRuleError):
        replace(result, findings=[finding])
    with pytest.raises(InvalidCalibrationRuleError):
        replace(result, value_role="authoritative")


def test_evaluator_arguments_reject_wrong_exact_runtime_types() -> None:
    rules = rule_set(minimum_rule())
    source = revision()
    address = CalibrationCellAddress(TABLE_ID, ())
    for arguments in (
        (object(), source, address, EVALUATION_ID),
        (rules, object(), address, EVALUATION_ID),
        (rules, source, object(), EVALUATION_ID),
        (rules, source, address, "evaluation"),
    ):
        with pytest.raises(CalibrationRuleEvaluationError):
            evaluate_calibration_cell(*arguments)


def test_rule_types_and_evaluation_expose_no_forbidden_behavior() -> None:
    forbidden = {
        "callback",
        "expression",
        "apply",
        "candidate_revision",
        "approval",
        "authority",
        "is_blocking",
        "can_release",
        "deployment_allowed",
        "requires_approval",
        "ecu_address",
        "binary_offset",
        "byte_order",
        "checksum",
        "vendor_format",
        "telemetry",
        "ai_recommendation",
        "optimization",
        "basemap_equation",
    }
    contracts = (
        MinimumCalibrationRule,
        MaximumCalibrationRule,
        BoundedCalibrationRule,
        ExactCalibrationRule,
        CalibrationRuleSet,
        CalibrationRuleFinding,
        CalibrationRuleEvaluation,
    )
    names = {field.name for contract in contracts for field in fields(contract)}
    assert names.isdisjoint(forbidden)


def test_rule_error_hierarchy_is_specific_to_domain_failures() -> None:
    assert issubclass(CalibrationRuleError, DomainError)
    assert issubclass(InvalidCalibrationRuleError, CalibrationRuleError)
    assert issubclass(CalibrationRuleEvaluationError, CalibrationRuleError)
    assert not issubclass(CalibrationRuleError, InvalidCalibrationError)


def test_public_rule_contracts_and_operations_are_exported() -> None:
    import standailone.calibration as calibration

    for name in (
        "MinimumCalibrationRule",
        "MaximumCalibrationRule",
        "BoundedCalibrationRule",
        "ExactCalibrationRule",
        "RuleSeverity",
        "RuleFindingDisposition",
        "RuleValueRole",
        "CalibrationRuleSet",
        "CalibrationRuleFinding",
        "CalibrationRuleEvaluation",
        "CalibrationRuleError",
        "InvalidCalibrationRuleError",
        "CalibrationRuleEvaluationError",
        "evaluate_calibration_cell",
        "evaluate_calibration_table",
        "evaluate_calibration_revision",
        "evaluate_calibration_proposal",
    ):
        assert name in calibration.__all__
        assert getattr(calibration, name) is not None
