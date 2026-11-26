from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
from typing import Any, cast

import pytest

from standailone.calibration.application import (
    CalibrationApplicationRecord,
    CalibrationApplicationResult,
    apply_calibration_authority_decision,
)
from standailone.calibration.application_errors import (
    CalibrationApplicationConflictError,
    InvalidCalibrationApplicationError,
)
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
from standailone.calibration.proposals import (
    CalibrationCellChange,
    CalibrationProposal,
)
from standailone.calibration.rules import (
    CalibrationRuleEvaluation,
    CalibrationRuleSet,
    MaximumCalibrationRule,
    RuleSeverity,
    evaluate_calibration_proposal,
)
from standailone.domain.automotive_quantities import ENGINE_SPEED
from standailone.domain.automotive_units import REVOLUTION_PER_MINUTE
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import (
    EngineeringIdentifier,
    ProvenanceKind,
)
from standailone.domain.quantities import QuantityValue

CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
BASE_REVISION_ID = EngineeringIdentifier("revision", "r1")
SUCCESSOR_REVISION_ID = EngineeringIdentifier("revision", "r2")

SCALAR_TABLE_ID = EngineeringIdentifier("table", "scalar-speed")
CURVE_TABLE_ID = EngineeringIdentifier("table", "curve-speed")
MAP_TABLE_ID = EngineeringIdentifier("table", "map-speed")

CURVE_AXIS_ID = EngineeringIdentifier("axis", "curve-breakpoint")
MAP_ROW_AXIS_ID = EngineeringIdentifier("axis", "map-row")
MAP_COLUMN_AXIS_ID = EngineeringIdentifier("axis", "map-column")

PROPOSAL_ID = EngineeringIdentifier(
    "calibration-proposal",
    "proposal-1",
)
RULE_SET_ID = EngineeringIdentifier(
    "calibration-rule-set",
    "limits-v1",
)
EVALUATION_ID = EngineeringIdentifier(
    "calibration-rule-evaluation",
    "evaluation-1",
)
DECISION_ID = EngineeringIdentifier(
    "calibration-authority-decision",
    "decision-1",
)
AUTHORITY_ID = EngineeringIdentifier(
    "authority",
    "calibration-reviewer",
)
APPLICATION_ID = EngineeringIdentifier(
    "calibration-application",
    "application-1",
)


def identifier(
    namespace: str,
    value: str,
) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def quantity(value: str) -> QuantityValue:
    return QuantityValue(
        Decimal(value),
        REVOLUTION_PER_MINUTE,
    )


def evidence(value: str) -> EvidenceReference:
    return EvidenceReference(
        evidence_id=identifier("evidence", value),
        evidence_type=EvidenceType.DOCUMENT,
    )


def axis(
    axis_id: EngineeringIdentifier,
    *breakpoints: str,
) -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=axis_id,
        quantity=ENGINE_SPEED,
        breakpoints=tuple(quantity(value) for value in breakpoints),
    )


def scalar_table(
    value: str = "3000",
) -> CalibrationTable:
    return CalibrationTable(
        definition=CalibrationTableDefinition(
            table_id=SCALAR_TABLE_ID,
            value_quantity=ENGINE_SPEED,
            axes=(),
            description="Scalar engine-speed calibration.",
        ),
        values=(quantity(value),),
    )


def curve_table(
    values: tuple[str, str] = ("2500", "3000"),
) -> CalibrationTable:
    return CalibrationTable(
        definition=CalibrationTableDefinition(
            table_id=CURVE_TABLE_ID,
            value_quantity=ENGINE_SPEED,
            axes=(
                axis(
                    CURVE_AXIS_ID,
                    "1000",
                    "2000",
                ),
            ),
            description="One-dimensional engine-speed curve.",
        ),
        values=tuple(quantity(value) for value in values),
    )


def map_table(
    values: tuple[str, str, str, str, str, str] = (
        "2100",
        "2200",
        "2300",
        "3100",
        "3200",
        "3300",
    ),
) -> CalibrationTable:
    return CalibrationTable(
        definition=CalibrationTableDefinition(
            table_id=MAP_TABLE_ID,
            value_quantity=ENGINE_SPEED,
            axes=(
                axis(
                    MAP_ROW_AXIS_ID,
                    "1000",
                    "2000",
                ),
                axis(
                    MAP_COLUMN_AXIS_ID,
                    "1000",
                    "2000",
                    "3000",
                ),
            ),
            description="Two-dimensional engine-speed map.",
        ),
        values=tuple(quantity(value) for value in values),
    )


def revision(
    *,
    revision_id: EngineeringIdentifier = BASE_REVISION_ID,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    scalar_value: str = "3000",
    curve_values: tuple[str, str] = ("2500", "3000"),
    map_values: tuple[str, str, str, str, str, str] = (
        "2100",
        "2200",
        "2300",
        "3100",
        "3200",
        "3300",
    ),
) -> CalibrationRevision:
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(
            scalar_table(scalar_value),
            curve_table(curve_values),
            map_table(map_values),
        ),
        description="Authoritative predecessor calibration.",
    )


def change(
    *,
    change_id: str,
    table_id: EngineeringIdentifier,
    coordinate: tuple[int, ...],
    expected: str,
    proposed: str,
) -> CalibrationCellChange:
    return CalibrationCellChange(
        change_id=identifier(
            "calibration-change",
            change_id,
        ),
        address=CalibrationCellAddress(
            table_id=table_id,
            coordinate=coordinate,
        ),
        expected_current_value=quantity(expected),
        proposed_value=quantity(proposed),
        provenance=ProvenanceKind.USER_PROVIDED,
        evidence=(evidence(f"{change_id}-evidence"),),
    )


def calibration_proposal(
    *changes: CalibrationCellChange,
    proposal_id: EngineeringIdentifier = PROPOSAL_ID,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    base_revision_id: EngineeringIdentifier = BASE_REVISION_ID,
) -> CalibrationProposal:
    selected_changes = changes or (
        change(
            change_id="scalar-change",
            table_id=SCALAR_TABLE_ID,
            coordinate=(),
            expected="3000",
            proposed="3500",
        ),
    )

    return CalibrationProposal(
        proposal_id=proposal_id,
        calibration_id=calibration_id,
        base_revision_id=base_revision_id,
        changes=tuple(selected_changes),
    )


def rule_set(
    maximum: str = "4000",
) -> CalibrationRuleSet:
    return CalibrationRuleSet(
        rule_set_id=RULE_SET_ID,
        rules=(
            MaximumCalibrationRule(
                rule_id=identifier(
                    "calibration-rule",
                    "maximum-engine-speed",
                ),
                name="Maximum engine speed",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.CRITICAL,
                rationale="Evaluate proposed engine-speed values.",
                maximum=quantity(maximum),
            ),
        ),
    )


def evaluation(
    selected_proposal: CalibrationProposal,
    base_revision: CalibrationRevision,
    *,
    maximum: str = "4000",
) -> CalibrationRuleEvaluation:
    return evaluate_calibration_proposal(
        rule_set(maximum),
        selected_proposal,
        base_revision,
        EVALUATION_ID,
    )


def authority_decision(
    *,
    selected_proposal: CalibrationProposal | None = None,
    base_revision: CalibrationRevision | None = None,
    disposition: CalibrationDecisionDisposition = (CalibrationDecisionDisposition.APPROVED),
    maximum: str = "4000",
) -> CalibrationAuthorityDecision:
    selected_base = base_revision or revision()
    selected_proposal = selected_proposal or calibration_proposal()

    return CalibrationAuthorityDecision(
        decision_id=DECISION_ID,
        authority_id=AUTHORITY_ID,
        proposal=selected_proposal,
        evaluation=evaluation(
            selected_proposal,
            selected_base,
            maximum=maximum,
        ),
        disposition=disposition,
        rationale="Reviewed for controlled authoritative application.",
        evidence=(evidence("authority-review"),),
    )


def apply(
    *,
    decision: CalibrationAuthorityDecision | None = None,
    base_revision: CalibrationRevision | None = None,
    application_id: EngineeringIdentifier = APPLICATION_ID,
    successor_revision_id: EngineeringIdentifier = (SUCCESSOR_REVISION_ID),
    description: str | None = "Applied approved calibration proposal.",
) -> CalibrationApplicationResult:
    selected_base = base_revision or revision()
    selected_decision = decision or authority_decision(base_revision=selected_base)

    return apply_calibration_authority_decision(
        application_id,
        selected_decision,
        selected_base,
        successor_revision_id,
        description=description,
    )


def test_approved_scalar_change_creates_successor_revision() -> None:
    base = revision()
    result = apply(base_revision=base)
    successor = result.successor_revision

    assert successor.revision_id == SUCCESSOR_REVISION_ID
    assert successor.calibration_id == CALIBRATION_ID
    assert successor.parent_revision_id == BASE_REVISION_ID
    assert successor.description == ("Applied approved calibration proposal.")

    scalar = successor.get_table(SCALAR_TABLE_ID)

    assert scalar.resolve(
        CalibrationCellAddress(
            SCALAR_TABLE_ID,
            (),
        )
    ).value == quantity("3500")


def test_scalar_application_does_not_mutate_predecessor() -> None:
    base = revision()
    base_before = base

    result = apply(base_revision=base)

    assert base is base_before
    assert base == base_before
    assert base.get_table(SCALAR_TABLE_ID).resolve(
        CalibrationCellAddress(
            SCALAR_TABLE_ID,
            (),
        )
    ).value == quantity("3000")
    assert result.successor_revision.get_table(SCALAR_TABLE_ID).resolve(
        CalibrationCellAddress(
            SCALAR_TABLE_ID,
            (),
        )
    ).value == quantity("3500")


def test_curve_change_updates_exact_one_dimensional_cell() -> None:
    base = revision()
    selected_proposal = calibration_proposal(
        change(
            change_id="curve-change",
            table_id=CURVE_TABLE_ID,
            coordinate=(1,),
            expected="3000",
            proposed="3600",
        )
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    result = apply(
        decision=decision,
        base_revision=base,
    )

    curve = result.successor_revision.get_table(CURVE_TABLE_ID)

    assert curve.values == (
        quantity("2500"),
        quantity("3600"),
    )
    assert curve.resolve(
        CalibrationCellAddress(
            CURVE_TABLE_ID,
            (1,),
        )
    ).value == quantity("3600")


def test_map_change_uses_frozen_row_major_addressing() -> None:
    base = revision()
    selected_proposal = calibration_proposal(
        change(
            change_id="map-change",
            table_id=MAP_TABLE_ID,
            coordinate=(1, 2),
            expected="3300",
            proposed="3900",
        )
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    result = apply(
        decision=decision,
        base_revision=base,
    )

    table = result.successor_revision.get_table(MAP_TABLE_ID)

    assert table.values == (
        quantity("2100"),
        quantity("2200"),
        quantity("2300"),
        quantity("3100"),
        quantity("3200"),
        quantity("3900"),
    )
    assert table.resolve(
        CalibrationCellAddress(
            MAP_TABLE_ID,
            (1, 2),
        )
    ).value == quantity("3900")


def test_multiple_tables_apply_atomically() -> None:
    base = revision()

    selected_proposal = calibration_proposal(
        change(
            change_id="scalar-change",
            table_id=SCALAR_TABLE_ID,
            coordinate=(),
            expected="3000",
            proposed="3500",
        ),
        change(
            change_id="curve-change",
            table_id=CURVE_TABLE_ID,
            coordinate=(0,),
            expected="2500",
            proposed="2600",
        ),
        change(
            change_id="map-change",
            table_id=MAP_TABLE_ID,
            coordinate=(1, 1),
            expected="3200",
            proposed="3700",
        ),
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    result = apply(
        decision=decision,
        base_revision=base,
    )
    successor = result.successor_revision

    assert successor.get_table(SCALAR_TABLE_ID).values == (quantity("3500"),)
    assert successor.get_table(CURVE_TABLE_ID).values == (
        quantity("2600"),
        quantity("3000"),
    )
    assert successor.get_table(MAP_TABLE_ID).values == (
        quantity("2100"),
        quantity("2200"),
        quantity("2300"),
        quantity("3100"),
        quantity("3700"),
        quantity("3300"),
    )


def test_untargeted_values_and_table_order_are_preserved() -> None:
    base = revision()
    base_table_ids = tuple(table.definition.table_id for table in base.tables)

    selected_proposal = calibration_proposal(
        change(
            change_id="curve-change",
            table_id=CURVE_TABLE_ID,
            coordinate=(1,),
            expected="3000",
            proposed="3600",
        )
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    result = apply(
        decision=decision,
        base_revision=base,
    )
    successor = result.successor_revision

    assert tuple(table.definition.table_id for table in successor.tables) == base_table_ids

    assert successor.get_table(SCALAR_TABLE_ID) is base.get_table(SCALAR_TABLE_ID)
    assert successor.get_table(MAP_TABLE_ID) is base.get_table(MAP_TABLE_ID)

    assert successor.get_table(CURVE_TABLE_ID).values == (
        quantity("2500"),
        quantity("3600"),
    )


def test_affected_table_definition_and_axes_are_preserved() -> None:
    base = revision()

    selected_proposal = calibration_proposal(
        change(
            change_id="map-change",
            table_id=MAP_TABLE_ID,
            coordinate=(0, 1),
            expected="2200",
            proposed="2800",
        )
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    result = apply(
        decision=decision,
        base_revision=base,
    )

    base_table = base.get_table(MAP_TABLE_ID)
    successor_table = result.successor_revision.get_table(MAP_TABLE_ID)

    assert successor_table is not base_table
    assert successor_table.definition is base_table.definition
    assert successor_table.definition.axes is base_table.definition.axes


def test_application_record_retains_exact_traceability() -> None:
    base = revision()
    decision = authority_decision(base_revision=base)

    result = apply(
        decision=decision,
        base_revision=base,
    )

    assert result.record.application_id == APPLICATION_ID
    assert result.record.decision is decision
    assert result.record.base_revision_id == base.revision_id
    assert result.record.successor_revision_id == result.successor_revision.revision_id


def test_application_record_and_result_are_immutable() -> None:
    result = apply()

    with pytest.raises(FrozenInstanceError):
        result.record.base_revision_id = identifier(
            "revision",
            "different-base",
        )

    with pytest.raises(FrozenInstanceError):
        result.successor_revision = revision(
            revision_id=identifier(
                "revision",
                "different-successor",
            )
        )


def test_application_does_not_mutate_governed_artifacts() -> None:
    base = revision()
    selected_proposal = calibration_proposal()
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )
    evaluation_before = decision.evaluation

    result = apply(
        decision=decision,
        base_revision=base,
    )

    assert result.record.decision is decision
    assert result.record.decision.proposal is selected_proposal
    assert result.record.decision.evaluation is evaluation_before
    assert decision.proposal == selected_proposal
    assert decision.evaluation == evaluation_before


@pytest.mark.parametrize(
    "disposition",
    (
        CalibrationDecisionDisposition.REJECTED,
        CalibrationDecisionDisposition.DEFERRED,
    ),
)
def test_nonapproved_decision_cannot_be_applied(
    disposition: CalibrationDecisionDisposition,
) -> None:
    base = revision()
    decision = authority_decision(
        base_revision=base,
        disposition=disposition,
    )

    with pytest.raises(CalibrationApplicationConflictError):
        apply(
            decision=decision,
            base_revision=base,
        )


def test_approved_violation_can_be_applied() -> None:
    base = revision()
    selected_proposal = calibration_proposal(
        change(
            change_id="violation-change",
            table_id=SCALAR_TABLE_ID,
            coordinate=(),
            expected="3000",
            proposed="4500",
        )
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
        disposition=CalibrationDecisionDisposition.APPROVED,
        maximum="4000",
    )

    assert any(finding.disposition.value == "violation" for finding in decision.evaluation.findings)

    result = apply(
        decision=decision,
        base_revision=base,
    )

    assert result.successor_revision.get_table(SCALAR_TABLE_ID).resolve(
        CalibrationCellAddress(
            SCALAR_TABLE_ID,
            (),
        )
    ).value == quantity("4500")


def test_rejected_passing_evaluation_cannot_be_applied() -> None:
    base = revision()
    decision = authority_decision(
        base_revision=base,
        disposition=CalibrationDecisionDisposition.REJECTED,
        maximum="4000",
    )

    assert decision.evaluation.findings
    assert all(finding.disposition.value == "pass" for finding in decision.evaluation.findings)

    with pytest.raises(CalibrationApplicationConflictError):
        apply(
            decision=decision,
            base_revision=base,
        )


def test_stale_expected_current_value_blocks_approved_application() -> None:
    approved_base = revision(scalar_value="3000")
    decision = authority_decision(base_revision=approved_base)

    changed_authoritative_base = revision(
        scalar_value="3100",
    )

    with pytest.raises(CalibrationApplicationConflictError):
        apply(
            decision=decision,
            base_revision=changed_authoritative_base,
        )

    assert changed_authoritative_base.get_table(SCALAR_TABLE_ID).resolve(
        CalibrationCellAddress(
            SCALAR_TABLE_ID,
            (),
        )
    ).value == quantity("3100")


def test_wrong_base_revision_identity_blocks_application() -> None:
    approved_base = revision()
    decision = authority_decision(base_revision=approved_base)

    wrong_base = revision(
        revision_id=identifier(
            "revision",
            "different-base",
        )
    )

    with pytest.raises(CalibrationApplicationConflictError):
        apply(
            decision=decision,
            base_revision=wrong_base,
        )


def test_wrong_calibration_identity_blocks_application() -> None:
    approved_base = revision()
    decision = authority_decision(base_revision=approved_base)

    wrong_base = revision(
        calibration_id=identifier(
            "calibration",
            "vehicle-b",
        )
    )

    with pytest.raises(CalibrationApplicationConflictError):
        apply(
            decision=decision,
            base_revision=wrong_base,
        )


def test_successor_identity_must_differ_from_base() -> None:
    base = revision()
    decision = authority_decision(base_revision=base)

    with pytest.raises(InvalidCalibrationApplicationError):
        apply(
            decision=decision,
            base_revision=base,
            successor_revision_id=BASE_REVISION_ID,
        )


@pytest.mark.parametrize(
    "description",
    (
        "",
        "   ",
        " leading whitespace",
        "trailing whitespace ",
    ),
)
def test_description_must_be_nonblank_and_trimmed(
    description: str,
) -> None:
    base = revision()
    decision = authority_decision(base_revision=base)

    with pytest.raises(InvalidCalibrationApplicationError):
        apply(
            decision=decision,
            base_revision=base,
            description=description,
        )


def test_description_may_be_none() -> None:
    result = apply(description=None)

    assert result.successor_revision.description is None


@pytest.mark.parametrize(
    ("field_name", "invalid_value"),
    (
        ("application_id", "application-1"),
        ("successor_revision_id", "revision-2"),
    ),
)
def test_application_requires_exact_identifier_types(
    field_name: str,
    invalid_value: object,
) -> None:
    base = revision()
    decision = authority_decision(base_revision=base)

    arguments: dict[str, Any] = {
        "application_id": APPLICATION_ID,
        "decision": decision,
        "base_revision": base,
        "successor_revision_id": SUCCESSOR_REVISION_ID,
    }
    arguments[field_name] = invalid_value

    with pytest.raises(InvalidCalibrationApplicationError):
        apply_calibration_authority_decision(**arguments)


def test_application_requires_exact_decision_type() -> None:
    base = revision()

    with pytest.raises(InvalidCalibrationApplicationError):
        apply_calibration_authority_decision(
            APPLICATION_ID,
            cast(
                CalibrationAuthorityDecision,
                object(),
            ),
            base,
            SUCCESSOR_REVISION_ID,
        )


def test_application_requires_exact_base_revision_type() -> None:
    decision = authority_decision()

    with pytest.raises(InvalidCalibrationApplicationError):
        apply_calibration_authority_decision(
            APPLICATION_ID,
            decision,
            cast(
                CalibrationRevision,
                object(),
            ),
            SUCCESSOR_REVISION_ID,
        )


def test_application_record_rejects_invalid_contract_types() -> None:
    decision = authority_decision()

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=cast(
                EngineeringIdentifier,
                "application-1",
            ),
            decision=decision,
            base_revision_id=BASE_REVISION_ID,
            successor_revision_id=SUCCESSOR_REVISION_ID,
        )

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=APPLICATION_ID,
            decision=cast(
                CalibrationAuthorityDecision,
                object(),
            ),
            base_revision_id=BASE_REVISION_ID,
            successor_revision_id=SUCCESSOR_REVISION_ID,
        )


def test_application_record_rejects_same_base_and_successor() -> None:
    decision = authority_decision()

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=APPLICATION_ID,
            decision=decision,
            base_revision_id=BASE_REVISION_ID,
            successor_revision_id=BASE_REVISION_ID,
        )


def test_application_result_rejects_successor_identity_mismatch() -> None:
    valid = apply()

    mismatched_successor = replace(
        valid.successor_revision,
        revision_id=identifier(
            "revision",
            "different-successor",
        ),
    )

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationResult(
            record=valid.record,
            successor_revision=mismatched_successor,
        )


def test_application_result_rejects_lineage_mismatch() -> None:
    valid = apply()

    mismatched_successor = replace(
        valid.successor_revision,
        parent_revision_id=identifier(
            "revision",
            "different-parent",
        ),
    )

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationResult(
            record=valid.record,
            successor_revision=mismatched_successor,
        )


def test_application_failure_returns_no_partial_successor() -> None:
    approved_base = revision()

    selected_proposal = calibration_proposal(
        change(
            change_id="valid-change",
            table_id=CURVE_TABLE_ID,
            coordinate=(0,),
            expected="2500",
            proposed="2600",
        ),
        change(
            change_id="stale-change",
            table_id=MAP_TABLE_ID,
            coordinate=(1, 2),
            expected="3300",
            proposed="3900",
        ),
    )
    decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=approved_base,
    )

    changed_base = revision(
        map_values=(
            "2100",
            "2200",
            "2300",
            "3100",
            "3200",
            "3350",
        )
    )

    result: CalibrationApplicationResult | None = None

    with pytest.raises(CalibrationApplicationConflictError):
        result = apply(
            decision=decision,
            base_revision=changed_base,
        )

    assert result is None
    assert changed_base.get_table(CURVE_TABLE_ID).values == (
        quantity("2500"),
        quantity("3000"),
    )
    assert changed_base.get_table(MAP_TABLE_ID).values[-1] == quantity("3350")


@pytest.mark.parametrize(
    "disposition",
    (
        CalibrationDecisionDisposition.REJECTED,
        CalibrationDecisionDisposition.DEFERRED,
    ),
)
def test_application_record_rejects_nonapproved_decision(
    disposition: CalibrationDecisionDisposition,
) -> None:
    decision = authority_decision(
        disposition=disposition,
    )

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=APPLICATION_ID,
            decision=decision,
            base_revision_id=BASE_REVISION_ID,
            successor_revision_id=SUCCESSOR_REVISION_ID,
        )


def test_application_record_rejects_governed_base_mismatch() -> None:
    decision = authority_decision()

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=APPLICATION_ID,
            decision=decision,
            base_revision_id=identifier(
                "revision",
                "different-base",
            ),
            successor_revision_id=SUCCESSOR_REVISION_ID,
        )


def test_application_record_rejects_authority_base_mismatch() -> None:
    base = revision()
    selected_proposal = calibration_proposal()

    valid_decision = authority_decision(
        selected_proposal=selected_proposal,
        base_revision=base,
    )

    with pytest.raises(InvalidCalibrationApplicationError):
        CalibrationApplicationRecord(
            application_id=APPLICATION_ID,
            decision=valid_decision,
            base_revision_id=identifier(
                "revision",
                "different-base",
            ),
            successor_revision_id=SUCCESSOR_REVISION_ID,
        )
