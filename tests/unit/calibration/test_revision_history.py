from decimal import Decimal

import pytest

from standailone.calibration import (
    CalibrationApplicationResult,
    CalibrationCellAddress,
    CalibrationCellChange,
    CalibrationDecisionDisposition,
    CalibrationProposal,
    CalibrationRevision,
    CalibrationRevisionCycleError,
    CalibrationRevisionHistory,
    CalibrationRevisionHistoryConflictError,
    CalibrationRevisionLineageConflictError,
    CalibrationTable,
    CalibrationTableDefinition,
    DuplicateCalibrationRevisionIdentityError,
    InconsistentCalibrationApplicationEvidenceError,
    InvalidCalibrationRevisionHistoryError,
    MaximumCalibrationRule,
    RuleSeverity,
    UnknownCalibrationParentRevisionError,
    UnknownCalibrationRevisionError,
    apply_calibration_authority_decision,
    evaluate_calibration_proposal,
)
from standailone.calibration.authority import CalibrationAuthorityDecision
from standailone.calibration.rules import CalibrationRuleSet
from standailone.domain.automotive_quantities import ENGINE_SPEED
from standailone.domain.automotive_units import REVOLUTION_PER_MINUTE
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue

CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
OTHER_CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-b")
TABLE_ID = EngineeringIdentifier("table", "scalar-speed")
ROOT_ID = EngineeringIdentifier("revision", "root")
UNKNOWN_ID = EngineeringIdentifier("revision", "unknown")


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def speed(value: str) -> QuantityValue:
    return QuantityValue(Decimal(value), REVOLUTION_PER_MINUTE)


def revision(
    revision_id: EngineeringIdentifier,
    *,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    parent_revision_id: EngineeringIdentifier | None = None,
    value: str = "3000",
) -> CalibrationRevision:
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(
            CalibrationTable(
                definition=CalibrationTableDefinition(
                    table_id=TABLE_ID,
                    value_quantity=ENGINE_SPEED,
                ),
                values=(speed(value),),
            ),
        ),
        parent_revision_id=parent_revision_id,
    )


def application_result(
    base_revision: CalibrationRevision,
    successor_revision_id: EngineeringIdentifier,
    proposed_value: str,
    label: str,
) -> CalibrationApplicationResult:
    proposal = CalibrationProposal(
        proposal_id=identifier("calibration-proposal", label),
        calibration_id=base_revision.calibration_id,
        base_revision_id=base_revision.revision_id,
        changes=(
            CalibrationCellChange(
                change_id=identifier("calibration-change", label),
                address=CalibrationCellAddress(TABLE_ID, ()),
                expected_current_value=base_revision.tables[0].values[0],
                proposed_value=speed(proposed_value),
                provenance=ProvenanceKind.USER_PROVIDED,
                evidence=(
                    EvidenceReference(
                        evidence_id=identifier("evidence", label),
                        evidence_type=EvidenceType.DOCUMENT,
                    ),
                ),
            ),
        ),
    )
    rule_set = CalibrationRuleSet(
        rule_set_id=identifier("calibration-rule-set", label),
        rules=(
            MaximumCalibrationRule(
                rule_id=identifier("calibration-rule", label),
                name="Maximum engine speed",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.CRITICAL,
                rationale="Check the proposed scalar value.",
                maximum=speed("10000"),
            ),
        ),
    )
    evaluation = evaluate_calibration_proposal(
        rule_set,
        proposal,
        base_revision,
        identifier("calibration-rule-evaluation", label),
    )
    decision = CalibrationAuthorityDecision(
        decision_id=identifier("calibration-authority-decision", label),
        authority_id=identifier("authority", "test-authority"),
        proposal=proposal,
        evaluation=evaluation,
        disposition=CalibrationDecisionDisposition.APPROVED,
        rationale="Approved for controlled application.",
    )
    return apply_calibration_authority_decision(
        application_id=identifier("calibration-application", label),
        decision=decision,
        base_revision=base_revision,
        successor_revision_id=successor_revision_id,
    )


def root_history() -> CalibrationRevisionHistory:
    return CalibrationRevisionHistory.establish_root(revision(ROOT_ID))


def admit(
    history: CalibrationRevisionHistory,
    base_revision_id: EngineeringIdentifier,
    successor_name: str,
    proposed_value: str,
) -> CalibrationRevisionHistory:
    base = history.get_revision(base_revision_id)
    result = application_result(
        base,
        identifier("revision", successor_name),
        proposed_value,
        successor_name,
    )
    return history.admit_successor(result)


def test_root_establishment_sets_calibration_scope_and_is_immutable() -> None:
    root = revision(ROOT_ID)

    history = CalibrationRevisionHistory.establish_root(root)

    assert history.calibration_id == CALIBRATION_ID
    assert history.root_revision is root
    assert history.revisions == (root,)
    assert history.get_revision(ROOT_ID) is root
    assert history.get_parent_revision(ROOT_ID) is None
    assert not hasattr(history, "admit_root")
    with pytest.raises(AttributeError):
        history._root_revision = revision(UNKNOWN_ID)


def test_root_with_parent_is_rejected() -> None:
    parented_root = revision(
        ROOT_ID,
        parent_revision_id=UNKNOWN_ID,
    )

    with pytest.raises(InvalidCalibrationRevisionHistoryError, match="must not have a parent"):
        CalibrationRevisionHistory.establish_root(parented_root)


def test_invalid_root_type_is_rejected() -> None:
    with pytest.raises(InvalidCalibrationRevisionHistoryError, match="CalibrationRevision"):
        CalibrationRevisionHistory.establish_root("not a revision")


def test_history_constructor_does_not_allow_arbitrary_revision_collections() -> None:
    with pytest.raises(TypeError, match="establish_root"):
        CalibrationRevisionHistory(revision(ROOT_ID))


def test_successor_admission_is_immutable_and_resolves_exact_lineage() -> None:
    original = root_history()
    result = application_result(
        original.root_revision,
        identifier("revision", "r2"),
        "3500",
        "admit-r2",
    )

    updated = original.admit_successor(result)

    assert updated is not original
    assert original.revisions == (original.root_revision,)
    assert updated.get_revision(result.successor_revision.revision_id) is result.successor_revision
    assert (
        updated.get_parent_revision(result.successor_revision.revision_id) is original.root_revision
    )
    assert updated.revisions == (result.successor_revision, original.root_revision)
    with pytest.raises(AttributeError):
        updated._revisions = ()
    with pytest.raises(TypeError):
        updated.revisions[0] = result.successor_revision


def test_arbitrary_revision_cannot_be_admitted_as_a_successor() -> None:
    history = root_history()
    arbitrary_child = revision(
        identifier("revision", "arbitrary"),
        parent_revision_id=ROOT_ID,
        value="3500",
    )

    with pytest.raises(
        InvalidCalibrationRevisionHistoryError,
        match="CalibrationApplicationResult",
    ):
        history.admit_successor(arbitrary_child)


def test_application_base_absent_from_history_is_rejected() -> None:
    history = root_history()
    external_base = revision(identifier("revision", "external-base"))
    result = application_result(
        external_base,
        identifier("revision", "external-child"),
        "3500",
        "external-child",
    )

    with pytest.raises(UnknownCalibrationParentRevisionError, match="external-base"):
        history.admit_successor(result)


def test_application_calibration_must_match_history_scope() -> None:
    history = root_history()
    other_root = revision(
        identifier("revision", "other-root"),
        calibration_id=OTHER_CALIBRATION_ID,
    )
    result = application_result(
        other_root,
        identifier("revision", "other-child"),
        "3500",
        "other-child",
    )

    with pytest.raises(CalibrationRevisionHistoryConflictError, match="calibration"):
        history.admit_successor(result)


def test_incoherent_application_record_base_is_revalidated() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "tampered-base",
    )
    object.__setattr__(result.record, "base_revision_id", UNKNOWN_ID)

    with pytest.raises(InconsistentCalibrationApplicationEvidenceError):
        history.admit_successor(result)


def test_incoherent_application_record_successor_is_revalidated() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "tampered-successor",
    )
    object.__setattr__(
        result.record,
        "successor_revision_id",
        identifier("revision", "different-successor"),
    )

    with pytest.raises(InconsistentCalibrationApplicationEvidenceError):
        history.admit_successor(result)


def test_incoherent_successor_parent_is_revalidated() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "tampered-parent",
    )
    object.__setattr__(result.successor_revision, "parent_revision_id", UNKNOWN_ID)

    with pytest.raises(InconsistentCalibrationApplicationEvidenceError):
        history.admit_successor(result)


def test_duplicate_revision_id_is_rejected_even_for_equal_revision() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")
    existing = history.get_revision(identifier("revision", "r2"))
    result = application_result(
        history.root_revision,
        existing.revision_id,
        "3500",
        "equal-duplicate",
    )
    assert result.successor_revision == existing

    with pytest.raises(DuplicateCalibrationRevisionIdentityError):
        history.admit_successor(result)


def test_duplicate_revision_id_is_rejected_for_different_content() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3600",
        "different-duplicate",
    )
    assert result.successor_revision != history.get_revision(identifier("revision", "r2"))

    with pytest.raises(DuplicateCalibrationRevisionIdentityError):
        history.admit_successor(result)


def test_failed_duplicate_admission_preserves_existing_history() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")
    previous_revisions = history.revisions
    duplicate = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3600",
        "failed-duplicate",
    )

    with pytest.raises(DuplicateCalibrationRevisionIdentityError):
        history.admit_successor(duplicate)

    assert history.revisions is previous_revisions
    assert history.get_revision(identifier("revision", "r2")).tables[0].values == (speed("3500"),)


def test_sibling_successors_are_both_admitted_without_preference() -> None:
    root = root_history()
    right_first = admit(root, ROOT_ID, "r2b", "3600")
    branched = admit(right_first, ROOT_ID, "r2a", "3500")

    children = branched.get_child_revisions(ROOT_ID)

    assert tuple(child.revision_id for child in children) == (
        identifier("revision", "r2a"),
        identifier("revision", "r2b"),
    )
    assert branched.get_revision(identifier("revision", "r2a")).tables[0].values == (speed("3500"),)
    assert branched.get_revision(identifier("revision", "r2b")).tables[0].values == (speed("3600"),)
    assert not any(
        hasattr(branched, name)
        for name in ("latest_revision", "current_revision", "head_revision", "preferred_revision")
    )


def test_ancestry_and_breadth_first_descendants_are_deterministic() -> None:
    history = root_history()
    history = admit(history, ROOT_ID, "r2b", "3600")
    history = admit(history, ROOT_ID, "r2a", "3500")
    history = admit(history, identifier("revision", "r2a"), "r3d", "3550")
    history = admit(history, identifier("revision", "r2a"), "r3c", "3525")
    history = admit(history, identifier("revision", "r3c"), "r4", "3530")

    assert tuple(
        item.revision_id for item in history.get_ancestors(identifier("revision", "r4"))
    ) == (
        identifier("revision", "r3c"),
        identifier("revision", "r2a"),
        ROOT_ID,
    )
    assert tuple(item.revision_id for item in history.get_descendants(ROOT_ID)) == (
        identifier("revision", "r2a"),
        identifier("revision", "r2b"),
        identifier("revision", "r3c"),
        identifier("revision", "r3d"),
        identifier("revision", "r4"),
    )


def test_equivalent_graphs_have_same_order_independent_of_admission_order() -> None:
    root = revision(ROOT_ID)

    left = CalibrationRevisionHistory.establish_root(root)
    left = admit(left, ROOT_ID, "r2b", "3600")
    left = admit(left, ROOT_ID, "r2a", "3500")

    right = CalibrationRevisionHistory.establish_root(root)
    right = admit(right, ROOT_ID, "r2a", "3500")
    right = admit(right, ROOT_ID, "r2b", "3600")

    assert tuple(item.revision_id for item in left.revisions) == tuple(
        item.revision_id for item in right.revisions
    )
    assert tuple(item.revision_id for item in left.get_child_revisions(ROOT_ID)) == tuple(
        item.revision_id for item in right.get_child_revisions(ROOT_ID)
    )


def test_unknown_revision_queries_raise_specific_error() -> None:
    history = root_history()

    with pytest.raises(UnknownCalibrationRevisionError):
        history.get_revision(UNKNOWN_ID)
    with pytest.raises(UnknownCalibrationRevisionError):
        history.get_parent_revision(UNKNOWN_ID)
    with pytest.raises(UnknownCalibrationRevisionError):
        history.get_child_revisions(UNKNOWN_ID)
    with pytest.raises(UnknownCalibrationRevisionError):
        history.get_ancestors(UNKNOWN_ID)
    with pytest.raises(UnknownCalibrationRevisionError):
        history.get_descendants(UNKNOWN_ID)
    assert not history.contains_revision(UNKNOWN_ID)


def test_malformed_revision_query_identity_is_rejected() -> None:
    history = root_history()

    with pytest.raises(InvalidCalibrationRevisionHistoryError):
        history.contains_revision("root")


def test_successful_admission_preserves_all_existing_revisions() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")
    before = history.revisions
    before_ids = tuple(item.revision_id for item in before)

    updated = admit(history, identifier("revision", "r2"), "r3", "3600")

    assert history.revisions is before
    assert tuple(item.revision_id for item in history.revisions) == before_ids
    assert updated.get_revision(ROOT_ID) is history.root_revision
    assert updated.get_revision(identifier("revision", "r2")) is history.get_revision(
        identifier("revision", "r2")
    )


def test_parent_and_child_queries_fail_for_missing_revision() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "valid-r2",
    )
    updated = history.admit_successor(result)

    with pytest.raises(UnknownCalibrationParentRevisionError):
        updated.admit_successor(
            application_result(
                revision(UNKNOWN_ID),
                identifier("revision", "r3"),
                "3600",
                "unknown-base-r3",
            )
        )


def test_history_reports_lineage_conflict_if_existing_parent_link_is_corrupted() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "corrupted-history",
    )
    updated = history.admit_successor(result)
    object.__setattr__(result.successor_revision, "parent_revision_id", UNKNOWN_ID)

    with pytest.raises(CalibrationRevisionLineageConflictError):
        updated.get_parent_revision(identifier("revision", "r2"))


def test_ancestor_and_descendant_queries_reject_cycles() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")
    root = history.root_revision
    object.__setattr__(root, "parent_revision_id", identifier("revision", "r2"))

    with pytest.raises(CalibrationRevisionCycleError):
        history.get_ancestors(identifier("revision", "r2"))
    with pytest.raises(CalibrationRevisionCycleError):
        history.get_descendants(ROOT_ID)


def test_domain_contract_does_not_retain_application_chain() -> None:
    history = root_history()
    result = application_result(
        history.root_revision,
        identifier("revision", "r2"),
        "3500",
        "no-retained-chain",
    )
    updated = history.admit_successor(result)

    assert updated.revisions == (result.successor_revision, history.root_revision)
    assert not hasattr(updated, "application_records")
    assert not hasattr(updated, "application_results")


def test_revision_membership_exposes_only_immutable_collections() -> None:
    history = admit(root_history(), ROOT_ID, "r2", "3500")

    assert isinstance(history.revisions, tuple)
    with pytest.raises(AttributeError):
        history.revisions.append(revision(identifier("revision", "r3")))


def test_history_has_no_batch_hydration_or_head_selection_api() -> None:
    public_names = {name for name in dir(CalibrationRevisionHistory) if not name.startswith("_")}

    assert "from_revisions" not in public_names
    assert "hydrate" not in public_names
    assert not any("head" in name or "latest" in name or "current" in name for name in public_names)
