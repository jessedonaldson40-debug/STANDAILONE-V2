"""Governed calibration authority decisions and validation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from standailone.calibration.authority_errors import (
    CalibrationAuthorityConflictError,
    InvalidCalibrationAuthorityError,
)
from standailone.calibration.proposals import CalibrationProposal
from standailone.calibration.rules import CalibrationRuleEvaluation, RuleValueRole
from standailone.domain.evidence import EvidenceReference
from standailone.domain.primitives import EngineeringIdentifier


def _require_identifier(
    value: object,
    field_name: str,
) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise InvalidCalibrationAuthorityError(f"{field_name} must be an EngineeringIdentifier.")
    return value


def _require_evidence(
    value: object,
) -> tuple[EvidenceReference, ...]:
    if type(value) is not tuple:
        raise InvalidCalibrationAuthorityError("evidence must be an immutable tuple.")

    if any(type(item) is not EvidenceReference for item in value):
        raise InvalidCalibrationAuthorityError(
            "Every decision evidence item must be an EvidenceReference."
        )

    evidence_ids = tuple(item.evidence_id for item in value)

    if len(set(evidence_ids)) != len(evidence_ids):
        raise InvalidCalibrationAuthorityError(
            "Evidence identities must be unique within a decision."
        )

    return value


class CalibrationDecisionDisposition(StrEnum):
    """Governance disposition without application or calibration mutation."""

    APPROVED = "approved"
    REJECTED = "rejected"
    DEFERRED = "deferred"


@dataclass(frozen=True, slots=True)
class CalibrationAuthorityDecision:
    """Immutable governance decision over one exact proposal and evaluation."""

    decision_id: EngineeringIdentifier
    authority_id: EngineeringIdentifier
    proposal: CalibrationProposal
    evaluation: CalibrationRuleEvaluation
    disposition: CalibrationDecisionDisposition
    rationale: str
    evidence: tuple[EvidenceReference, ...] = ()

    def __post_init__(self) -> None:
        _require_identifier(self.decision_id, "decision_id")
        _require_identifier(self.authority_id, "authority_id")

        if type(self.proposal) is not CalibrationProposal:
            raise InvalidCalibrationAuthorityError("proposal must be a CalibrationProposal.")

        if type(self.evaluation) is not CalibrationRuleEvaluation:
            raise InvalidCalibrationAuthorityError(
                "evaluation must be a CalibrationRuleEvaluation."
            )

        if type(self.disposition) is not CalibrationDecisionDisposition:
            raise InvalidCalibrationAuthorityError(
                "disposition must be a CalibrationDecisionDisposition."
            )

        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise InvalidCalibrationAuthorityError("rationale must be nonblank text.")

        if self.rationale != self.rationale.strip():
            raise InvalidCalibrationAuthorityError("rationale must be trimmed.")

        _require_evidence(self.evidence)


def validate_calibration_authority_decision(
    decision: CalibrationAuthorityDecision,
) -> None:
    """Validate exact proposal/evaluation coherence without mutation."""

    if type(decision) is not CalibrationAuthorityDecision:
        raise InvalidCalibrationAuthorityError("decision must be a CalibrationAuthorityDecision.")

    proposal = decision.proposal
    evaluation = decision.evaluation

    if evaluation.value_role is not RuleValueRole.PROPOSED:
        raise CalibrationAuthorityConflictError(
            "Authority decisions require a proposed-value rule evaluation."
        )

    if evaluation.proposal_id != proposal.proposal_id:
        raise CalibrationAuthorityConflictError(
            "Rule evaluation proposal identity does not match the proposal."
        )

    if evaluation.calibration_id != proposal.calibration_id:
        raise CalibrationAuthorityConflictError(
            "Rule evaluation calibration identity does not match the proposal."
        )

    if evaluation.revision_id != proposal.base_revision_id:
        raise CalibrationAuthorityConflictError(
            "Rule evaluation revision identity does not match the proposal base revision."
        )
