from dataclasses import FrozenInstanceError, replace
from decimal import Decimal

import pytest

from standailone.calibration.authority import (
    CalibrationAuthorityDecision,
    CalibrationDecisionDisposition,
    validate_calibration_authority_decision,
)
from standailone.calibration.authority_errors import (
    CalibrationAuthorityConflictError,
    InvalidCalibrationAuthorityError,
)
from standailone.calibration.model import (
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
    RuleValueRole,
    evaluate_calibration_proposal,
)
from standailone.domain.automotive_quantities import ENGINE_SPEED
from standailone.domain.automotive_units import REVOLUTION_PER_MINUTE
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue

TABLE_ID = EngineeringIdentifier("table", "engine_speed")
CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
REVISION_ID = EngineeringIdentifier("revision", "r1")
PROPOSAL_ID = EngineeringIdentifier("calibration-proposal", "proposal-1")
RULE_SET_ID = EngineeringIdentifier("calibration-rule-set", "limits-v1")
EVALUATION_ID = EngineeringIdentifier("calibration-rule-evaluation", "eval-1")
DECISION_ID = EngineeringIdentifier("calibration-authority-decision", "decision-1")
AUTHORITY_ID = EngineeringIdentifier("authority", "calibration-reviewer")


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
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


def revision(
    *,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    revision_id: EngineeringIdentifier = REVISION_ID,
) -> CalibrationRevision:
    definition = CalibrationTableDefinition(
        table_id=TABLE_ID,
        value_quantity=ENGINE_SPEED,
        axes=(),
    )
    table = CalibrationTable(
        definition=definition,
        values=(quantity("3000"),),
    )
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(table,),
    )


def proposal(
    *,
    proposal_id: EngineeringIdentifier = PROPOSAL_ID,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    base_revision_id: EngineeringIdentifier = REVISION_ID,
    proposed_value: str = "3500",
) -> CalibrationProposal:
    change = CalibrationCellChange(
        change_id=identifier("calibration-change", "change-1"),
        address=CalibrationCellAddress(TABLE_ID, ()),
        expected_current_value=quantity("3000"),
        proposed_value=quantity(proposed_value),
        provenance=ProvenanceKind.USER_PROVIDED,
        evidence=(evidence("user-supplied-calibration"),),
    )

    return CalibrationProposal(
        proposal_id=proposal_id,
        calibration_id=calibration_id,
        base_revision_id=base_revision_id,
        changes=(change,),
    )


def maximum_rule(
    maximum: str = "4000",
) -> MaximumCalibrationRule:
    return MaximumCalibrationRule(
        rule_id=identifier("calibration-rule", "maximum-engine-speed"),
        name="Maximum engine speed",
        quantity=ENGINE_SPEED,
        severity=RuleSeverity.CRITICAL,
        rationale="Evaluate the proposed engine-speed value.",
        maximum=quantity(maximum),
    )


def rule_set(
    maximum: str = "4000",
) -> CalibrationRuleSet:
    return CalibrationRuleSet(
        rule_set_id=RULE_SET_ID,
        rules=(maximum_rule(maximum),),
    )


def proposed_evaluation(
    *,
    selected_proposal: CalibrationProposal | None = None,
    base_revision: CalibrationRevision | None = None,
    maximum: str = "4000",
) -> CalibrationRuleEvaluation:
    selected_proposal = selected_proposal or proposal()
    base_revision = base_revision or revision()

    return evaluate_calibration_proposal(
        rule_set(maximum),
        selected_proposal,
        base_revision,
        EVALUATION_ID,
    )


def empty_evaluation(
    *,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    revision_id: EngineeringIdentifier = REVISION_ID,
    value_role: RuleValueRole = RuleValueRole.PROPOSED,
    proposal_id: EngineeringIdentifier | None = PROPOSAL_ID,
) -> CalibrationRuleEvaluation:
    return CalibrationRuleEvaluation(
        evaluation_id=EVALUATION_ID,
        rule_set=rule_set(),
        calibration_id=calibration_id,
        revision_id=revision_id,
        value_role=value_role,
        findings=(),
        proposal_id=proposal_id,
    )


def decision(
    *,
    selected_proposal: CalibrationProposal | None = None,
    evaluation: CalibrationRuleEvaluation | None = None,
    disposition: CalibrationDecisionDisposition = CalibrationDecisionDisposition.APPROVED,
    evidence_items: tuple[EvidenceReference, ...] = (),
) -> CalibrationAuthorityDecision:
    selected_proposal = selected_proposal or proposal()
    selected_evaluation = evaluation or proposed_evaluation(selected_proposal=selected_proposal)

    return CalibrationAuthorityDecision(
        decision_id=DECISION_ID,
        authority_id=AUTHORITY_ID,
        proposal=selected_proposal,
        evaluation=selected_evaluation,
        disposition=disposition,
        rationale="Reviewed against the exact governed proposal and evaluation.",
        evidence=evidence_items,
    )


def test_decision_disposition_vocabulary_is_exact() -> None:
    assert tuple(CalibrationDecisionDisposition) == (
        CalibrationDecisionDisposition.APPROVED,
        CalibrationDecisionDisposition.REJECTED,
        CalibrationDecisionDisposition.DEFERRED,
    )


@pytest.mark.parametrize(
    ("field_name", "value"),
    (
        ("decision_id", "decision-1"),
        ("authority_id", "calibration-reviewer"),
    ),
)
def test_decision_requires_exact_engineering_identifiers(
    field_name: str,
    value: object,
) -> None:
    arguments = {
        "decision_id": DECISION_ID,
        "authority_id": AUTHORITY_ID,
        "proposal": proposal(),
        "evaluation": proposed_evaluation(),
        "disposition": CalibrationDecisionDisposition.APPROVED,
        "rationale": "Reviewed.",
    }
    arguments[field_name] = value

    with pytest.raises(InvalidCalibrationAuthorityError):
        CalibrationAuthorityDecision(**arguments)


def test_decision_is_immutable() -> None:
    selected = decision()

    with pytest.raises(FrozenInstanceError):
        selected.authority_id = identifier(
            "authority",
            "different-authority",
        )


@pytest.mark.parametrize(
    "rationale",
    (
        "",
        "   ",
        " leading whitespace",
        "trailing whitespace ",
    ),
)
def test_decision_requires_nonblank_trimmed_rationale(
    rationale: str,
) -> None:
    with pytest.raises(InvalidCalibrationAuthorityError):
        CalibrationAuthorityDecision(
            decision_id=DECISION_ID,
            authority_id=AUTHORITY_ID,
            proposal=proposal(),
            evaluation=proposed_evaluation(),
            disposition=CalibrationDecisionDisposition.APPROVED,
            rationale=rationale,
        )


def test_decision_requires_immutable_evidence_tuple() -> None:
    with pytest.raises(InvalidCalibrationAuthorityError):
        CalibrationAuthorityDecision(
            decision_id=DECISION_ID,
            authority_id=AUTHORITY_ID,
            proposal=proposal(),
            evaluation=proposed_evaluation(),
            disposition=CalibrationDecisionDisposition.APPROVED,
            rationale="Reviewed.",
            evidence=[evidence("review-record")],
        )


def test_decision_rejects_duplicate_evidence_identity() -> None:
    review_evidence = evidence("review-record")

    with pytest.raises(InvalidCalibrationAuthorityError):
        decision(
            evidence_items=(
                review_evidence,
                review_evidence,
            )
        )


def test_matching_proposal_and_evaluation_validate() -> None:
    selected = decision()

    assert validate_calibration_authority_decision(selected) is None


def test_authoritative_evaluation_cannot_support_proposal_decision() -> None:
    authoritative = empty_evaluation(
        value_role=RuleValueRole.AUTHORITATIVE,
        proposal_id=None,
    )
    selected = decision(evaluation=authoritative)

    with pytest.raises(CalibrationAuthorityConflictError):
        validate_calibration_authority_decision(selected)


def test_mismatched_proposal_identity_is_conflict() -> None:
    selected_proposal = proposal()
    mismatched = empty_evaluation(
        proposal_id=identifier(
            "calibration-proposal",
            "different-proposal",
        )
    )
    selected = decision(
        selected_proposal=selected_proposal,
        evaluation=mismatched,
    )

    with pytest.raises(CalibrationAuthorityConflictError):
        validate_calibration_authority_decision(selected)


def test_mismatched_calibration_identity_is_conflict() -> None:
    mismatched = empty_evaluation(
        calibration_id=identifier(
            "calibration",
            "vehicle-b",
        )
    )
    selected = decision(evaluation=mismatched)

    with pytest.raises(CalibrationAuthorityConflictError):
        validate_calibration_authority_decision(selected)


def test_mismatched_base_revision_identity_is_conflict() -> None:
    mismatched = empty_evaluation(
        revision_id=identifier(
            "revision",
            "different-revision",
        )
    )
    selected = decision(evaluation=mismatched)

    with pytest.raises(CalibrationAuthorityConflictError):
        validate_calibration_authority_decision(selected)


def test_approved_decision_can_coexist_with_rule_violation() -> None:
    selected_proposal = proposal(proposed_value="4500")
    evaluation = proposed_evaluation(
        selected_proposal=selected_proposal,
        maximum="4000",
    )
    selected = decision(
        selected_proposal=selected_proposal,
        evaluation=evaluation,
        disposition=CalibrationDecisionDisposition.APPROVED,
    )

    assert any(finding.disposition.value == "violation" for finding in evaluation.findings)
    assert validate_calibration_authority_decision(selected) is None


def test_rejected_decision_can_coexist_with_passing_findings() -> None:
    selected_proposal = proposal(proposed_value="3500")
    evaluation = proposed_evaluation(
        selected_proposal=selected_proposal,
        maximum="4000",
    )
    selected = decision(
        selected_proposal=selected_proposal,
        evaluation=evaluation,
        disposition=CalibrationDecisionDisposition.REJECTED,
    )

    assert evaluation.findings
    assert all(finding.disposition.value == "pass" for finding in evaluation.findings)
    assert validate_calibration_authority_decision(selected) is None


def test_validation_does_not_mutate_proposal_or_evaluation() -> None:
    selected_proposal = proposal()
    evaluation = proposed_evaluation(selected_proposal=selected_proposal)
    selected = decision(
        selected_proposal=selected_proposal,
        evaluation=evaluation,
    )

    proposal_before = selected_proposal
    evaluation_before = evaluation

    validate_calibration_authority_decision(selected)

    assert selected.proposal is proposal_before
    assert selected.evaluation is evaluation_before
    assert selected.proposal == proposal_before
    assert selected.evaluation == evaluation_before


def test_decision_rejects_invalid_contract_types() -> None:
    valid = decision()

    with pytest.raises(InvalidCalibrationAuthorityError):
        replace(
            valid,
            disposition="approved",
        )

    with pytest.raises(InvalidCalibrationAuthorityError):
        replace(
            valid,
            proposal=object(),
        )

    with pytest.raises(InvalidCalibrationAuthorityError):
        replace(
            valid,
            evaluation=object(),
        )


def test_validator_requires_exact_decision_type() -> None:
    with pytest.raises(InvalidCalibrationAuthorityError):
        validate_calibration_authority_decision(object())
