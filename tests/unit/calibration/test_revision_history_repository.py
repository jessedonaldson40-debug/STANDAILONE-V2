from decimal import Decimal

import pytest

from standailone.calibration import (
    CalibrationApplicationResult,
    CalibrationAuthorityDecision,
    CalibrationCellAddress,
    CalibrationCellChange,
    CalibrationDecisionDisposition,
    CalibrationRevision,
    CalibrationRevisionHistory,
    CalibrationRevisionHistoryConflictError,
    CalibrationRevisionHistoryNotFoundError,
    CalibrationRevisionHistoryReconstructionError,
    CalibrationRevisionHistoryRepositoryVersion,
    CalibrationTable,
    CalibrationTableDefinition,
    DuplicateCalibrationRevisionHistoryError,
    DuplicateCalibrationRevisionIdentityError,
    InMemoryCalibrationRevisionHistoryRepository,
    InvalidCalibrationRevisionHistoryError,
    MaximumCalibrationRule,
    RuleSeverity,
    StaleCalibrationRevisionHistoryVersionError,
    UnsupportedCalibrationRevisionHistoryEvidenceError,
    apply_calibration_authority_decision,
    evaluate_calibration_proposal,
)
from standailone.calibration.proposals import CalibrationProposal
from standailone.calibration.revision_history_repository import _RetainedHistory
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
    successor_name: str,
    proposed_value: str,
) -> CalibrationApplicationResult:
    proposal = CalibrationProposal(
        proposal_id=identifier("calibration-proposal", successor_name),
        calibration_id=base_revision.calibration_id,
        base_revision_id=base_revision.revision_id,
        changes=(
            CalibrationCellChange(
                change_id=identifier("calibration-change", successor_name),
                address=CalibrationCellAddress(TABLE_ID, ()),
                expected_current_value=base_revision.tables[0].values[0],
                proposed_value=speed(proposed_value),
                provenance=ProvenanceKind.USER_PROVIDED,
                evidence=(
                    EvidenceReference(
                        evidence_id=identifier("evidence", successor_name),
                        evidence_type=EvidenceType.DOCUMENT,
                    ),
                ),
            ),
        ),
    )
    rule_set = CalibrationRuleSet(
        rule_set_id=identifier("calibration-rule-set", successor_name),
        rules=(
            MaximumCalibrationRule(
                rule_id=identifier("calibration-rule", successor_name),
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
        identifier("calibration-rule-evaluation", successor_name),
    )
    decision = CalibrationAuthorityDecision(
        decision_id=identifier("calibration-authority-decision", successor_name),
        authority_id=identifier("authority", "test-authority"),
        proposal=proposal,
        evaluation=evaluation,
        disposition=CalibrationDecisionDisposition.APPROVED,
        rationale="Approved for controlled application.",
    )
    return apply_calibration_authority_decision(
        application_id=identifier("calibration-application", successor_name),
        decision=decision,
        base_revision=base_revision,
        successor_revision_id=identifier("revision", successor_name),
    )


def established_repository() -> tuple[
    InMemoryCalibrationRevisionHistoryRepository,
    CalibrationRevision,
    CalibrationRevisionHistoryRepositoryVersion,
]:
    repository = InMemoryCalibrationRevisionHistoryRepository()
    root = revision(ROOT_ID)
    retained = repository.establish_root(root)
    return repository, root, retained.version


def test_absent_lookup_root_establishment_and_duplicate_conflict() -> None:
    repository = InMemoryCalibrationRevisionHistoryRepository()
    assert repository.get(CALIBRATION_ID) is None

    root = revision(ROOT_ID)
    established = repository.establish_root(root)

    expected_history = CalibrationRevisionHistory.establish_root(root)
    assert established.history.revisions == expected_history.revisions
    assert established.history.root_revision is root
    retrieved = repository.get(CALIBRATION_ID)
    assert retrieved.history.revisions == established.history.revisions
    assert retrieved.version is established.version

    with pytest.raises(DuplicateCalibrationRevisionHistoryError):
        repository.establish_root(revision(identifier("revision", "other-root")))

    retained = repository.get(CALIBRATION_ID)
    assert retained.history.revisions == established.history.revisions
    assert retained.version is established.version


def test_calibration_uniqueness_is_limited_to_repository_scope() -> None:
    first_repository = InMemoryCalibrationRevisionHistoryRepository()
    second_repository = InMemoryCalibrationRevisionHistoryRepository()

    first = first_repository.establish_root(revision(ROOT_ID))
    second = second_repository.establish_root(
        revision(identifier("revision", "separate-scope-root"))
    )

    assert first.history.calibration_id == second.history.calibration_id
    assert first.history.root_revision.revision_id != second.history.root_revision.revision_id


def test_invalid_root_does_not_establish_a_history() -> None:
    repository = InMemoryCalibrationRevisionHistoryRepository()
    parented_root = revision(
        ROOT_ID,
        parent_revision_id=identifier("revision", "parent"),
    )

    with pytest.raises(
        InvalidCalibrationRevisionHistoryError,
        match="root revision must not have a parent",
    ):
        repository.establish_root(parented_root)

    assert repository.get(CALIBRATION_ID) is None


def test_successful_commit_reconstructs_history_and_changes_opaque_version() -> None:
    repository, root, original_version = established_repository()
    result = application_result(root, "r2", "3500")

    committed = repository.commit_successor(CALIBRATION_ID, original_version, result)

    assert committed.history.get_revision(result.successor_revision.revision_id) == (
        result.successor_revision
    )
    assert committed.history.get_parent_revision(result.successor_revision.revision_id) == root
    assert committed.version is not original_version
    assert type(committed.version) is CalibrationRevisionHistoryRepositoryVersion
    retrieved = repository.get(CALIBRATION_ID)
    assert retrieved.history.revisions == committed.history.revisions
    assert retrieved.version is committed.version
    assert committed.version is repository.get(CALIBRATION_ID).version
    with pytest.raises(AttributeError):
        committed.history._revisions = ()


def test_stale_token_cannot_write_after_a_successful_commit() -> None:
    repository, root, original_version = established_repository()
    first = application_result(root, "r2", "3500")
    second = application_result(root, "r3", "3600")
    committed = repository.commit_successor(CALIBRATION_ID, original_version, first)

    with pytest.raises(StaleCalibrationRevisionHistoryVersionError):
        repository.commit_successor(CALIBRATION_ID, original_version, second)

    retained = repository.get(CALIBRATION_ID)
    assert retained.history.revisions == committed.history.revisions
    assert retained.version is committed.version
    with pytest.raises(StaleCalibrationRevisionHistoryVersionError):
        repository.commit_successor(CALIBRATION_ID, original_version, second)


def test_sibling_branch_retry_is_explicit_and_preserves_both_children() -> None:
    repository, root, original_version = established_repository()
    first = application_result(root, "sibling-z", "3500")
    second = application_result(root, "sibling-a", "3600")
    first_commit = repository.commit_successor(CALIBRATION_ID, original_version, first)

    with pytest.raises(StaleCalibrationRevisionHistoryVersionError):
        repository.commit_successor(CALIBRATION_ID, original_version, second)

    reloaded = repository.get(CALIBRATION_ID)
    second_commit = repository.commit_successor(CALIBRATION_ID, reloaded.version, second)
    children = second_commit.history.get_child_revisions(ROOT_ID)

    assert tuple(child.revision_id for child in children) == (
        identifier("revision", "sibling-a"),
        identifier("revision", "sibling-z"),
    )
    assert first_commit.history.get_child_revisions(ROOT_ID) == (first.successor_revision,)


def test_duplicate_retry_is_not_idempotent_success() -> None:
    repository, root, version = established_repository()
    result = application_result(root, "r2", "3500")
    committed = repository.commit_successor(CALIBRATION_ID, version, result)

    with pytest.raises(DuplicateCalibrationRevisionIdentityError):
        repository.commit_successor(CALIBRATION_ID, committed.version, result)

    retained = repository.get(CALIBRATION_ID)
    assert retained.history.revisions == committed.history.revisions
    assert retained.version is committed.version


def test_missing_history_and_wrong_calibration_leave_state_unchanged() -> None:
    repository, root, version = established_repository()
    other_result = application_result(
        revision(identifier("revision", "other-root"), calibration_id=OTHER_CALIBRATION_ID),
        "other-child",
        "3500",
    )

    with pytest.raises(CalibrationRevisionHistoryNotFoundError):
        repository.commit_successor(OTHER_CALIBRATION_ID, version, other_result)

    with pytest.raises(CalibrationRevisionHistoryConflictError):
        repository.commit_successor(CALIBRATION_ID, version, other_result)

    retained = repository.get(CALIBRATION_ID)
    assert retained.history.revisions == (root,)
    assert retained.version is version
    assert repository.get(OTHER_CALIBRATION_ID) is None


def test_multigeneration_and_branch_reconstruction_is_deterministic() -> None:
    repository, root, version = established_repository()
    first = application_result(root, "branch-z", "3500")
    branch_z = repository.commit_successor(CALIBRATION_ID, version, first)
    branch_a_result = application_result(root, "branch-a", "3600")
    branch_a = repository.commit_successor(
        CALIBRATION_ID,
        branch_z.version,
        branch_a_result,
    )
    child_result = application_result(first.successor_revision, "branch-z-child", "3700")
    complete = repository.commit_successor(
        CALIBRATION_ID,
        branch_a.version,
        child_result,
    )

    read_one = repository.get(CALIBRATION_ID)
    read_two = repository.get(CALIBRATION_ID)

    assert read_one.history.revisions == complete.history.revisions
    assert read_two.history.revisions == complete.history.revisions
    assert read_one.version is read_two.version
    assert tuple(
        revision.revision_id for revision in read_one.history.get_child_revisions(ROOT_ID)
    ) == (
        identifier("revision", "branch-a"),
        identifier("revision", "branch-z"),
    )
    assert read_one.history.get_ancestors(identifier("revision", "branch-z-child")) == (
        first.successor_revision,
        root,
    )


def test_reconstruction_ignores_retained_insertion_order() -> None:
    repository, root, version = established_repository()
    branch_z = application_result(root, "branch-z", "3500")
    committed = repository.commit_successor(CALIBRATION_ID, version, branch_z)
    branch_a = application_result(root, "branch-a", "3600")
    committed = repository.commit_successor(
        CALIBRATION_ID,
        committed.version,
        branch_a,
    )
    child = application_result(branch_z.successor_revision, "branch-z-child", "3700")
    committed = repository.commit_successor(
        CALIBRATION_ID,
        committed.version,
        child,
    )
    retained = repository._histories[CALIBRATION_ID]
    repository._histories[CALIBRATION_ID] = _RetainedHistory(
        root_revision=retained.root_revision,
        application_results=tuple(reversed(retained.application_results)),
        version=retained.version,
    )

    reconstructed = repository.get(CALIBRATION_ID)

    assert reconstructed.history.revisions == committed.history.revisions
    assert reconstructed.history.get_ancestors(child.successor_revision.revision_id) == (
        branch_z.successor_revision,
        root,
    )


def test_unreachable_retained_parent_fails_reconstruction_explicitly() -> None:
    repository, root, version = established_repository()
    external_base = revision(identifier("revision", "external-base"))
    orphan = application_result(external_base, "orphan-child", "3500")
    repository._histories[CALIBRATION_ID] = _RetainedHistory(
        root_revision=root,
        application_results=(orphan,),
        version=version,
    )

    with pytest.raises(
        CalibrationRevisionHistoryReconstructionError,
        match="missing or unreachable parents",
    ):
        repository.get(CALIBRATION_ID)


def test_unsupported_retained_evidence_fails_reconstruction_explicitly() -> None:
    repository, root, version = established_repository()
    repository._histories[CALIBRATION_ID] = _RetainedHistory(
        root_revision=root,
        application_results=(object(),),
        version=version,
    )

    with pytest.raises(UnsupportedCalibrationRevisionHistoryEvidenceError):
        repository.get(CALIBRATION_ID)


def test_failed_successor_does_not_retain_evidence_or_change_version() -> None:
    repository, _root, version = established_repository()
    invalid_result = application_result(
        revision(identifier("revision", "other-root"), calibration_id=OTHER_CALIBRATION_ID),
        "invalid-child",
        "3500",
    )
    before = repository._histories[CALIBRATION_ID]

    with pytest.raises(CalibrationRevisionHistoryConflictError):
        repository.commit_successor(CALIBRATION_ID, version, invalid_result)

    after = repository._histories[CALIBRATION_ID]
    assert after is before
    assert after.application_results == ()
    assert repository.get(CALIBRATION_ID).version is version


def test_each_successor_result_is_retained_once_for_reconstruction() -> None:
    repository, root, version = established_repository()
    first = application_result(root, "r2", "3500")
    committed = repository.commit_successor(CALIBRATION_ID, version, first)

    assert repository._histories[CALIBRATION_ID].application_results == (first,)
    assert repository.get(CALIBRATION_ID).history.revisions == committed.history.revisions
    assert not hasattr(committed, "application_results")


def test_repository_version_is_not_a_calibration_revision_identity() -> None:
    _repository, _, version = established_repository()

    assert type(version) is CalibrationRevisionHistoryRepositoryVersion
    assert version is not ROOT_ID
    assert repr(version) == "<CalibrationRevisionHistoryRepositoryVersion>"
