import json
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
from pathlib import Path

import pytest

from standailone.calibration import workspace as workspace_module
from standailone.calibration.application import CalibrationApplicationResult
from standailone.calibration.durable_repository import (
    JsonCalibrationRevisionHistoryRepository,
    JsonCommitIdempotencyRepository,
)
from standailone.calibration.revision_history_repository import (
    InMemoryCalibrationRevisionHistoryRepository,
)
from standailone.calibration.revision_history_repository_errors import (
    InvalidCalibrationRevisionHistoryRepositoryError,
)
from standailone.calibration.workspace import (
    CALIBRATION_ID,
    ROOT_REVISION_ID,
    CalibrationWorkspaceService,
    CommitCoordinationConflictError,
    CommitCoordinationCorruptionError,
    CommitCoordinationIndeterminateError,
    CommitLifecycleState,
    ProposalLifecycleState,
    RepositoryProjectionState,
    ValidationLifecycleState,
    WorkspaceValidationError,
    representative_fixture_revision,
)
from standailone.domain.primitives import EngineeringIdentifier
from standailone.ui.calibration_workspace import CalibrationWorkspaceApp


def test_propose_validate_commit_persist_and_restart(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)

    authority = workspace.query()
    assert authority.explorer.revision_id == str(ROOT_REVISION_ID)
    assert authority.table.cells[0][0].authoritative_value == "25"

    workspace.propose_relative_scale(((0, 0), (1, 0), (2, 0)), Decimal("10"))
    proposed = workspace.query()
    assert proposed.change_set.changed_cell_count == 3
    assert proposed.table.cells[0][0].authoritative_value == "25"
    assert proposed.table.cells[0][0].proposed_value == "27.5"

    workspace.validate()
    assert workspace.query().validation.status == "valid"
    workspace.commit("DOMAIN-0014 deterministic demonstration", "workspace-retry-test")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    child_id = EngineeringIdentifier("revision", "representative-workspace-retry-test")
    child = history.history.get_revision(child_id)
    root = history.history.get_revision(ROOT_REVISION_ID)
    assert child.parent_revision_id == ROOT_REVISION_ID
    assert root == representative_fixture_revision()
    assert [str(value.magnitude) for value in child.get_table(
        EngineeringIdentifier("table", "representative-synthetic-position")
    ).values] == ["27.5", "38.5", "49.5", "30", "42", "55", "38", "52", "68"]
    stored_entry = json.loads(
        (tmp_path / "commit-idempotency.json").read_text(encoding="utf-8")
    )["workspace-retry-test"]
    assert stored_entry["representation_version"] == 1
    assert stored_entry["parent_revision_id"] == str(ROOT_REVISION_ID)
    assert stored_entry["result_fingerprint"]
    assert stored_entry["commit_reason"] == "DOMAIN-0014 deterministic demonstration"

    restarted_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    restarted_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    restarted = CalibrationWorkspaceService(restarted_repository, restarted_idempotency)
    recovered = restarted.query()
    assert len(recovered.history) == 2
    restarted.open_revision(ROOT_REVISION_ID)
    restarted.propose_relative_scale(((0, 0), (1, 0), (2, 0)), Decimal("10"))
    restarted.validate()
    retry = restarted.commit(
        "DOMAIN-0014 deterministic demonstration",
        "workspace-retry-test",
    )
    assert retry.explorer.revision_id == str(child_id)
    retried_history = restarted_repository.get(CALIBRATION_ID)
    assert retried_history is not None
    assert len(retried_history.history.revisions) == 2

    comparison = restarted.compare(
        ROOT_REVISION_ID,
        child_id,
    )
    assert comparison.changed_cells == (
        (0, 0, "25", "27.5", "0.025"),
        (1, 0, "35", "38.5", "0.035"),
        (2, 0, "45", "49.5", "0.045"),
    )


def test_commit_retry_is_idempotent(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((0, 0),), Decimal("-5"))
    workspace.validate()
    workspace.commit("idempotent request", "fixed-request")
    first = workspace.query()
    first_history = repository.get(CALIBRATION_ID)
    assert first_history is not None

    workspace.commit("idempotent request", "fixed-request")
    second = workspace.query()
    second_history = repository.get(CALIBRATION_ID)
    assert second_history is not None

    assert len(first.history) == 2
    assert len(second.history) == 2
    assert first.explorer.revision_id == second.explorer.revision_id
    assert first_history.history.revisions == second_history.history.revisions

    before_bytes = (tmp_path / "calibration-representative-two-axis.json").read_bytes()
    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh = CalibrationWorkspaceService(
        fresh_repository,
        JsonCommitIdempotencyRepository(tmp_path),
    )
    recovered = fresh.commit("idempotent request", "fixed-request")
    after = fresh_repository.get(CALIBRATION_ID)
    assert after is not None
    assert recovered.explorer.revision_id == first.explorer.revision_id
    assert after.history.revisions == first_history.history.revisions
    assert (tmp_path / "calibration-representative-two-axis.json").read_bytes() == before_bytes


def test_undo_redo_and_discard(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository)

    workspace.propose_replacement((0, 0), Decimal("33"))
    assert workspace.query().change_set.changed_cell_count == 1
    workspace.undo()
    assert workspace.query().change_set.changed_cell_count == 0
    workspace.redo()
    assert workspace.query().change_set.changed_cell_count == 1
    workspace.discard()
    assert workspace.query().change_set.changed_cell_count == 0


def test_unit_offset_and_relative_scale_are_distinct(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository)

    workspace.propose_unit_offset(((0, 0),), Decimal("2"))
    assert workspace.query().table.cells[0][0].proposed_value == "27"

    workspace.discard()
    workspace.propose_relative_scale(((0, 0),), Decimal("2"))
    assert workspace.query().table.cells[0][0].proposed_value == "25.50"


def test_presentation_does_not_import_repository_types() -> None:
    source = (
        Path(__file__).parents[3]
        / "src"
        / "standailone"
        / "ui"
        / "calibration_workspace.py"
    ).read_text(encoding="utf-8")
    assert "JsonCalibrationRevisionHistoryRepository" not in source
    assert "JsonCommitIdempotencyRepository" not in source


def test_state_c_child_recovery_after_fresh_runtime(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)

    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()

    original_remember = idempotency.remember_successful_commit

    def controlled_backfill_failure(
        request_id: str,
        request_fingerprint: str,
        result: object,
        **metadata: object,
    ) -> None:
        raise OSError("controlled idempotency success-recording failure")

    idempotency.remember_successful_commit = controlled_backfill_failure
    with pytest.raises(OSError, match="controlled idempotency"):
        workspace.commit(
            "State C recovery test",
            "state-c-request",
        )
    assert idempotency.get_successful_commit("state-c-request") is None

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    child_id = EngineeringIdentifier("revision", "representative-state-c-request")
    child = history.history.get_revision(child_id)
    assert child.parent_revision_id == ROOT_REVISION_ID
    root = history.history.get_revision(ROOT_REVISION_ID)
    assert [str(value.magnitude) for value in root.get_table(
        EngineeringIdentifier("table", "representative-synthetic-position")
    ).values] == ["25", "35", "45", "30", "42", "55", "38", "52", "68"]

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    recovered = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    recovered.open_revision(ROOT_REVISION_ID)
    recovered.propose_relative_scale(((2, 0),), Decimal("10"))
    recovered.validate()

    recovered_result = recovered.commit(
        "State C recovery test",
        "state-c-request",
    )
    assert recovered_result.explorer.revision_id == str(child_id)
    comparison = recovered.compare(ROOT_REVISION_ID, child_id)
    assert comparison.changed_cells == (
        (2, 0, "45", "49.5", "0.045"),
    )

    fresh_again = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_again_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    retry = CalibrationWorkspaceService(fresh_again, fresh_again_idempotency)
    retried = retry.commit("State C recovery test", "state-c-request")
    assert retried.explorer.revision_id == str(child_id)

    final_history = fresh_again.get(CALIBRATION_ID)
    assert final_history is not None
    assert len(final_history.history.revisions) == 2
    assert final_history.history.get_revision(ROOT_REVISION_ID) == representative_fixture_revision()

    idempotency.remember_successful_commit = original_remember


def test_backfill_failure_does_not_create_duplicate(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()

    original_remember = idempotency.remember_successful_commit

    def controlled_backfill_failure(
        request_id: str,
        request_fingerprint: str,
        result: object,
        **metadata: object,
    ) -> None:
        raise OSError("controlled backfill failure")

    idempotency.remember_successful_commit = controlled_backfill_failure
    with pytest.raises(OSError):
        workspace.commit("backfill test", "backfill-request")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)

    fresh_idempotency.remember_successful_commit = controlled_backfill_failure
    recovered = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    recovered.open_revision(ROOT_REVISION_ID)
    recovered.propose_relative_scale(((2, 0),), Decimal("10"))
    recovered.validate()

    with pytest.raises(CommitCoordinationIndeterminateError):
        recovered.commit("backfill test", "backfill-request")

    final_history = fresh_repository.get(CALIBRATION_ID)
    assert final_history is not None
    assert len(final_history.history.revisions) == 2
    assert final_history.history.get_revision(ROOT_REVISION_ID) == representative_fixture_revision()
    retry_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    retry_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    retry_idempotency.remember_successful_commit = controlled_backfill_failure
    retry_workspace = CalibrationWorkspaceService(retry_repository, retry_idempotency)
    retry_workspace.open_revision(ROOT_REVISION_ID)
    retry_workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    retry_workspace.validate()
    with pytest.raises(CommitCoordinationIndeterminateError):
        retry_workspace.commit("backfill test", "backfill-request")
    repeated_failure_history = retry_repository.get(CALIBRATION_ID)
    assert repeated_failure_history is not None
    assert len(repeated_failure_history.history.revisions) == 2
    assert final_history.history.get_revision(ROOT_REVISION_ID) == representative_fixture_revision()

    idempotency.remember_successful_commit = original_remember


def test_same_request_different_payload_is_conflict(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("original payload", "conflict-request")

    workspace.open_revision(ROOT_REVISION_ID)
    workspace.propose_relative_scale(((2, 0),), Decimal("20"))
    workspace.validate()
    different_fingerprint = workspace.query().validation.proposal_fingerprint
    original_metadata = idempotency.get_commit_metadata("conflict-request")
    assert original_metadata is not None
    assert different_fingerprint != original_metadata["fingerprint"]
    candidate_repository = JsonCalibrationRevisionHistoryRepository(tmp_path / "candidate")
    candidate_idempotency = JsonCommitIdempotencyRepository(tmp_path / "candidate")
    candidate = CalibrationWorkspaceService(candidate_repository, candidate_idempotency)
    candidate.propose_relative_scale(((2, 0),), Decimal("20"))
    candidate.validate()
    candidate.commit("original payload", "conflict-request")
    candidate_metadata = candidate_idempotency.get_commit_metadata("conflict-request")
    assert candidate_metadata is not None
    assert candidate_metadata["result_fingerprint"] != original_metadata["result_fingerprint"]
    original_result = idempotency.get_successful_commit("conflict-request")
    assert original_result is not None

    with pytest.raises(CommitCoordinationConflictError):
        workspace.commit("original payload", "conflict-request")

    assert idempotency.get_successful_commit("conflict-request") == original_result
    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_success_record_missing_child_is_corruption(tmp_path: Path) -> None:
    source_repository = JsonCalibrationRevisionHistoryRepository(tmp_path / "source")
    source_idempotency = JsonCommitIdempotencyRepository(tmp_path / "source")
    source = CalibrationWorkspaceService(source_repository, source_idempotency)
    source.propose_relative_scale(((2, 0),), Decimal("10"))
    source.validate()
    source.commit("orphan success record", "orphan-request")
    prior = source_idempotency.get_successful_commit("orphan-request")
    assert prior is not None

    orphan_repository = JsonCalibrationRevisionHistoryRepository(tmp_path / "orphan")
    orphan_idempotency = JsonCommitIdempotencyRepository(tmp_path / "orphan")
    orphan_idempotency.remember_successful_commit(
        "orphan-request",
        "2,0:27.5",
        prior,
        parent_revision_id=ROOT_REVISION_ID,
        result_fingerprint="missing-child",
        commit_reason="orphan success record",
    )
    orphan = CalibrationWorkspaceService(orphan_repository, orphan_idempotency)

    with pytest.raises(CommitCoordinationCorruptionError):
        orphan.commit("orphan success record", "orphan-request")
    retained = orphan_idempotency.get_successful_commit("orphan-request")
    assert retained is not None
    orphan_history = orphan_repository.get(CALIBRATION_ID)
    assert orphan_history is not None
    assert orphan_history.history.revisions == (representative_fixture_revision(),)


def test_sequential_identical_retries_converge(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("sequential retry", "sequential-request")

    for _ in range(3):
        result = workspace.commit("sequential retry", "sequential-request")
        assert result.explorer.revision_id == (
            "revision:representative-sequential-request"
        )

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_same_request_different_parent_is_conflict(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("parent conflict", "parent-request")
    original_result = idempotency.get_successful_commit("parent-request")
    assert original_result is not None

    workspace.open_revision(ROOT_REVISION_ID)
    workspace.propose_relative_scale(((0, 0),), Decimal("-5"))
    workspace.validate()
    workspace.commit("other child", "other-request")
    workspace.open_revision(
        EngineeringIdentifier("revision", "representative-other-request")
    )
    with pytest.raises(CommitCoordinationConflictError):
        workspace.commit("parent conflict", "parent-request")

    assert idempotency.get_successful_commit("parent-request") == original_result
    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 3


def test_same_request_different_reason_is_conflict(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("original reason", "reason-request")

    with pytest.raises(CommitCoordinationConflictError):
        workspace.commit("different reason", "reason-request")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_legacy_idempotency_record_is_verified_against_durable_child(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("legacy record", "legacy-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    legacy_entry = data["legacy-request"]
    legacy_entry.pop("representation_version")
    legacy_entry.pop("parent_revision_id")
    legacy_entry.pop("result_fingerprint")
    legacy_entry.pop("commit_reason")
    record_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    result = fresh.commit("legacy record", "legacy-request")
    assert result.explorer.revision_id == "revision:representative-legacy-request"


def test_legacy_record_without_new_metadata_does_not_accept_changed_proposal(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("legacy proposal", "legacy-conflict-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    entry = data["legacy-conflict-request"]
    entry.pop("representation_version")
    entry.pop("parent_revision_id")
    entry.pop("result_fingerprint")
    entry.pop("commit_reason")
    record_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    fresh.open_revision(ROOT_REVISION_ID)
    fresh.propose_relative_scale(((2, 0),), Decimal("20"))
    fresh.validate()
    with pytest.raises(CommitCoordinationConflictError):
        fresh.commit("legacy proposal", "legacy-conflict-request")


def test_malformed_idempotency_metadata_is_corruption(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("malformed metadata", "malformed-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    entry = data["malformed-request"]
    entry["parent_revision_id"] = "revision:not-the-parent"
    entry["result_fingerprint"] = "not-the-result"
    record_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("malformed metadata", "malformed-request")
    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    retained = json.loads(record_path.read_text(encoding="utf-8"))["malformed-request"]
    assert retained["parent_revision_id"] == "revision:not-the-parent"
    assert retained["result_fingerprint"] == "not-the-result"


@pytest.mark.parametrize("missing_field", ["parent_revision_id", "result_fingerprint"])
def test_versioned_idempotency_record_missing_metadata_is_corruption(
    tmp_path: Path,
    missing_field: str,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("incomplete metadata", "incomplete-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    del data["incomplete-request"][missing_field]
    record_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh = CalibrationWorkspaceService(
        fresh_repository,
        JsonCommitIdempotencyRepository(tmp_path),
    )
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("incomplete metadata", "incomplete-request")

    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_success_record_wrong_parent_is_corruption(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("wrong parent", "wrong-parent-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    original_entry = data["wrong-parent-request"].copy()
    data["wrong-parent-request"]["parent_revision_id"] = "revision:other-parent"
    record_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("wrong parent", "wrong-parent-request")

    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    retained = json.loads(record_path.read_text(encoding="utf-8"))["wrong-parent-request"]
    assert retained["parent_revision_id"] == "revision:other-parent"
    assert retained["result"] == original_entry["result"]


def test_unsupported_idempotency_version_is_corruption(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("unsupported version", "version-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    data["version-request"]["representation_version"] = 999
    record_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("unsupported version", "version-request")
    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    assert json.loads(record_path.read_text(encoding="utf-8"))["version-request"][
        "representation_version"
    ] == 999


def test_parent_and_unselected_values_are_unchanged_after_recovery(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)

    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("integrity test", "integrity-request")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    child = history.history.get_revision(
        EngineeringIdentifier("revision", "representative-integrity-request")
    )
    root = history.history.get_revision(ROOT_REVISION_ID)
    table_id = EngineeringIdentifier("table", "representative-synthetic-position")
    assert [str(value.magnitude) for value in root.get_table(table_id).values] == [
        "25",
        "35",
        "45",
        "30",
        "42",
        "55",
        "38",
        "52",
        "68",
    ]
    assert [str(value.magnitude) for value in child.get_table(table_id).values] == [
        "25",
        "35",
        "49.5",
        "30",
        "42",
        "55",
        "38",
        "52",
        "68",
    ]


def test_non_symmetric_coordinate_is_preserved_in_committed_revision(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository)
    workspace.propose_replacement((0, 2), Decimal("39"))
    workspace.validate()
    workspace.commit("coordinate integrity", "coordinate-request")

    child_id = EngineeringIdentifier("revision", "representative-coordinate-request")
    comparison = workspace.compare(ROOT_REVISION_ID, child_id)
    assert comparison.changed_cells == ((0, 2, "38", "39", "0.01"),)


def test_backfill_succeeds_after_initial_backfill_failure(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()

    original_remember = idempotency.remember_successful_commit

    def controlled_backfill_failure(
        request_id: str,
        request_fingerprint: str,
        result: object,
        **metadata: object,
    ) -> None:
        raise OSError("controlled backfill failure")

    idempotency.remember_successful_commit = controlled_backfill_failure
    with pytest.raises(OSError):
        workspace.commit("eventual backfill", "eventual-request")

    idempotency.remember_successful_commit = original_remember
    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    recovered = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    recovered.open_revision(ROOT_REVISION_ID)
    recovered.propose_relative_scale(((2, 0),), Decimal("10"))
    recovered.validate()

    result = recovered.commit("eventual backfill", "eventual-request")
    assert result.explorer.revision_id == "revision:representative-eventual-request"

    final_history = fresh_repository.get(CALIBRATION_ID)
    assert final_history is not None
    assert len(final_history.history.revisions) == 2
    assert final_history.history.get_revision(ROOT_REVISION_ID) == representative_fixture_revision()
    retry = CalibrationWorkspaceService(
        JsonCalibrationRevisionHistoryRepository(tmp_path),
        JsonCommitIdempotencyRepository(tmp_path),
    )
    retried = retry.commit("eventual backfill", "eventual-request")
    assert retried.explorer.revision_id == result.explorer.revision_id
    assert len(retry.query().history) == 2


def test_failure_before_revision_construction_leaves_parent_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()

    def controlled_construction_failure(*args: object, **kwargs: object) -> None:
        raise OSError("controlled failure before revision construction")

    with monkeypatch.context() as context:
        context.setattr(
            workspace_module,
            "apply_calibration_authority_decision",
            controlled_construction_failure,
        )
        with pytest.raises(OSError, match="before revision construction"):
            workspace.commit("pre-construction failure", "pre-construction-request")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 1
    assert history.history.revisions[0].revision_id == ROOT_REVISION_ID
    assert idempotency.get_successful_commit("pre-construction-request") is None

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    assert len(fresh.query().history) == 1
    fresh.propose_relative_scale(((2, 0),), Decimal("10"))
    fresh.validate()
    result = fresh.commit("pre-construction failure", "pre-construction-request")
    assert result.explorer.revision_id == (
        "revision:representative-pre-construction-request"
    )
    recovered_history = fresh_repository.get(CALIBRATION_ID)
    assert recovered_history is not None
    assert len(recovered_history.history.revisions) == 2


def test_history_persistence_failure_leaves_parent_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    original_replace = Path.replace

    def fail_history_replace(path: Path, target: str | Path) -> Path:
        if Path(target).name == "calibration-representative-two-axis.json":
            raise OSError("controlled failure during history persistence")
        return original_replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_history_replace)
    with pytest.raises(OSError, match="during history persistence"):
        workspace.commit("history persistence failure", "history-failure-request")
    monkeypatch.setattr(Path, "replace", original_replace)

    staging_path = tmp_path / "calibration-representative-two-axis.json.tmp"
    assert staging_path.exists()
    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 1
    assert history.history.revisions[0].revision_id == ROOT_REVISION_ID
    assert JsonCommitIdempotencyRepository(tmp_path).get_successful_commit(
        "history-failure-request"
    ) is None
    retry = CalibrationWorkspaceService(
        fresh_repository,
        JsonCommitIdempotencyRepository(tmp_path),
    )
    retry.open_revision(ROOT_REVISION_ID)
    retry.propose_relative_scale(((2, 0),), Decimal("10"))
    retry.validate()
    result = retry.commit("history persistence failure", "history-failure-request")
    assert result.explorer.revision_id == (
        "revision:representative-history-failure-request"
    )
    assert not staging_path.exists()
    retried_history = fresh_repository.get(CALIBRATION_ID)
    assert retried_history is not None
    assert len(retried_history.history.revisions) == 2


def test_unvalidated_commit_has_no_authoritative_effect(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))

    with pytest.raises(WorkspaceValidationError):
        workspace.commit("unvalidated", "unvalidated-request")

    history = repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 1


def test_response_failure_after_durable_commit_recovers_same_child(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()

    def lose_response() -> None:
        raise OSError("controlled response delivery failure")

    workspace.query = lose_response
    with pytest.raises(OSError, match="response delivery"):
        workspace.commit("acknowledgement loss", "ack-loss-request")

    history = JsonCalibrationRevisionHistoryRepository(tmp_path).get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    prior = JsonCommitIdempotencyRepository(tmp_path).get_successful_commit(
        "ack-loss-request"
    )
    assert prior is not None

    fresh = CalibrationWorkspaceService(
        JsonCalibrationRevisionHistoryRepository(tmp_path),
        JsonCommitIdempotencyRepository(tmp_path),
    )
    recovered = fresh.commit("acknowledgement loss", "ack-loss-request")
    assert recovered.explorer.revision_id == str(prior.successor_revision.revision_id)
    assert len(fresh.query().history) == 2


def test_malformed_request_identity_in_success_evidence_is_corruption(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("request identity", "original-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    data["different-request"] = data.pop("original-request")
    record_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("request identity", "different-request")

    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2
    assert "different-request" in json.loads(
        record_path.read_text(encoding="utf-8")
    )


def test_success_record_and_child_disagreement_is_corruption(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("first child", "record-a")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    data["record-a"]["result_fingerprint"] = "wrong-result-fingerprint"
    record_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )

    fresh_repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    fresh_idempotency = JsonCommitIdempotencyRepository(tmp_path)
    fresh = CalibrationWorkspaceService(fresh_repository, fresh_idempotency)
    with pytest.raises(CommitCoordinationCorruptionError):
        fresh.commit("first child", "record-a")
    history = fresh_repository.get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_success_result_disagreement_with_child_is_corruption(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("result disagreement", "result-disagreement-request")

    result = idempotency.get_successful_commit("result-disagreement-request")
    assert result is not None
    table = result.successor_revision.tables[0]
    changed_value = replace(
        table.values[0],
        magnitude=table.values[0].magnitude + Decimal("1"),
    )
    changed_table = replace(table, values=(changed_value, *table.values[1:]))
    changed_revision = replace(result.successor_revision, tables=(changed_table,))
    changed_result = replace(result, successor_revision=changed_revision)
    retained_fingerprint = json.loads(
        (tmp_path / "commit-idempotency.json").read_text(encoding="utf-8")
    )["result-disagreement-request"]["fingerprint"]
    idempotency.remember_successful_commit(
        "result-disagreement-request",
        retained_fingerprint,
        changed_result,
        parent_revision_id=result.record.base_revision_id,
        result_fingerprint=workspace._result_fingerprint(changed_revision),
        commit_reason="result disagreement",
    )

    fresh = CalibrationWorkspaceService(
        JsonCalibrationRevisionHistoryRepository(tmp_path),
        JsonCommitIdempotencyRepository(tmp_path),
    )
    with pytest.raises(
        CommitCoordinationCorruptionError,
        match="disagrees with the durable child",
    ):
        fresh.commit("result disagreement", "result-disagreement-request")


def test_repository_application_lookup_is_deterministic_and_read_only(
    tmp_path: Path,
) -> None:
    in_memory = InMemoryCalibrationRevisionHistoryRepository()
    memory_workspace = CalibrationWorkspaceService(in_memory)
    missing = EngineeringIdentifier("revision", "missing")
    assert in_memory.find_application_result(
        CALIBRATION_ID,
        missing,
    ) is None
    memory_workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    memory_workspace.validate()
    memory_workspace.commit("memory lookup", "memory-lookup-request")
    memory_child_id = EngineeringIdentifier(
        "revision",
        "representative-memory-lookup-request",
    )
    memory_before = in_memory.get(CALIBRATION_ID)
    assert memory_before is not None
    memory_result = in_memory.find_application_result(CALIBRATION_ID, memory_child_id)
    memory_after = in_memory.get(CALIBRATION_ID)
    assert memory_after is not None
    assert memory_result is not None
    assert len(memory_before.history.revisions) == len(memory_after.history.revisions) == 2
    assert memory_before.version is memory_after.version

    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_relative_scale(((2, 0),), Decimal("10"))
    workspace.validate()
    workspace.commit("lookup test", "lookup-request")

    child_id = EngineeringIdentifier("revision", "representative-lookup-request")
    assert repository.find_application_result(CALIBRATION_ID, missing) is None
    before = repository.get(CALIBRATION_ID)
    assert before is not None
    history_path = tmp_path / "calibration-representative-two-axis.json"
    persisted_before = history_path.read_bytes()
    result = repository.find_application_result(CALIBRATION_ID, child_id)
    after = repository.get(CALIBRATION_ID)
    assert after is not None
    assert result is not None
    assert len(before.history.revisions) == len(after.history.revisions) == 2
    assert before.version is after.version
    assert history_path.read_bytes() == persisted_before

    def conflicting_copy(
        result_to_change: CalibrationApplicationResult,
    ) -> CalibrationApplicationResult:
        table_to_change = result_to_change.successor_revision.tables[0]
        changed_value = replace(
            table_to_change.values[0],
            magnitude=table_to_change.values[0].magnitude + Decimal("1"),
        )
        conflicting_table = replace(
            table_to_change,
            values=(changed_value, *table_to_change.values[1:]),
        )
        conflicting_revision = replace(
            result_to_change.successor_revision,
            tables=(conflicting_table,),
        )
        return replace(result_to_change, successor_revision=conflicting_revision)

    memory_retained = in_memory._histories[CALIBRATION_ID]
    in_memory._histories[CALIBRATION_ID] = replace(
        memory_retained,
        application_results=(memory_result, conflicting_copy(memory_result)),
    )
    json_snapshot = repository._loaded[CALIBRATION_ID]
    repository._loaded[CALIBRATION_ID] = replace(
        json_snapshot,
        application_results=(result, conflicting_copy(result)),
    )
    with pytest.raises(InvalidCalibrationRevisionHistoryRepositoryError):
        in_memory.find_application_result(CALIBRATION_ID, memory_child_id)
    with pytest.raises(InvalidCalibrationRevisionHistoryRepositoryError):
        repository.find_application_result(CALIBRATION_ID, child_id)


def test_unrelated_child_under_expected_identity_is_conflict(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    original = CalibrationWorkspaceService(repository, idempotency)
    original.propose_relative_scale(((2, 0),), Decimal("10"))
    original.validate()
    original.commit("unrelated child", "collision-request")

    record_path = tmp_path / "commit-idempotency.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    del data["collision-request"]
    record_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    retry = CalibrationWorkspaceService(
        JsonCalibrationRevisionHistoryRepository(tmp_path),
        JsonCommitIdempotencyRepository(tmp_path),
    )
    retry.open_revision(ROOT_REVISION_ID)
    retry.propose_relative_scale(((2, 0),), Decimal("20"))
    retry.validate()
    with pytest.raises(CommitCoordinationConflictError, match="non-equivalent durable evidence"):
        retry.commit("unrelated child", "collision-request")
    assert "collision-request" not in json.loads(
        record_path.read_text(encoding="utf-8")
    )
    history = JsonCalibrationRevisionHistoryRepository(tmp_path).get(CALIBRATION_ID)
    assert history is not None
    assert len(history.history.revisions) == 2


def test_projection_versions_preserve_stale_validation_and_gate_commit() -> None:
    workspace = CalibrationWorkspaceService(InMemoryCalibrationRevisionHistoryRepository())
    initial = workspace.query()
    assert initial.repository_state is RepositoryProjectionState.AVAILABLE
    assert initial.change_set.proposal_version == 0

    proposed = workspace.propose_replacement((0, 0), Decimal("31"))
    first_version = proposed.change_set.proposal_version
    assert first_version == 1
    assert proposed.change_set.proposal_state is ProposalLifecycleState.DRAFT
    assert proposed.change_set.affected_object_ids == (
        "table:representative-synthetic-position",
    )
    with pytest.raises(FrozenInstanceError):
        proposed.change_set.proposal_version = 99

    validated = workspace.validate()
    assert validated.validation.status is ValidationLifecycleState.VALID
    assert validated.validation.evaluation_id is not None
    assert validated.validation.evaluated_proposal_version == first_version
    assert validated.validation.validated_proposal_version == first_version
    assert validated.change_set.proposal_state is ProposalLifecycleState.VALIDATED

    edited = workspace.propose_replacement((1, 0), Decimal("39"))
    assert edited.change_set.proposal_version == first_version + 1
    assert edited.validation.status is ValidationLifecycleState.STALE
    assert edited.validation.evaluation_id == validated.validation.evaluation_id
    assert edited.validation.validated_proposal_version == first_version
    assert edited.change_set.proposal_state is ProposalLifecycleState.VALIDATION_STALE
    with pytest.raises(WorkspaceValidationError, match="exact proposal"):
        workspace.commit("must revalidate", "stale-validation-request")

    revalidated = workspace.validate()
    assert revalidated.validation.status is ValidationLifecycleState.VALID
    assert (
        revalidated.validation.validated_proposal_version
        == edited.change_set.proposal_version
    )
    committed = workspace.commit("versioned projection commit", "projection-commit")
    assert committed.commit.status is CommitLifecycleState.COMMITTED
    assert committed.commit.proposal_id is not None
    assert committed.commit.proposal_version == edited.change_set.proposal_version
    assert committed.commit.resulting_revision_id == committed.explorer.revision_id
    assert committed.change_set.proposal_state is ProposalLifecycleState.COMMITTED


def test_validation_projection_reports_rule_counts_and_discard_lifecycle() -> None:
    workspace = CalibrationWorkspaceService(InMemoryCalibrationRevisionHistoryRepository())
    workspace.propose_replacement((2, 2), Decimal("101"))
    rejected = workspace.validate()
    assert rejected.validation.status is ValidationLifecycleState.INVALID
    assert rejected.validation.error_count == 1
    assert rejected.validation.warning_count == 0
    assert rejected.validation.not_evaluated_count == 0
    assert rejected.change_set.proposal_state is ProposalLifecycleState.REJECTED

    discarded = workspace.discard()
    assert discarded.change_set.proposal_state is ProposalLifecycleState.DISCARDED
    assert discarded.change_set.changed_cell_count == 0
    assert discarded.validation.status is ValidationLifecycleState.NOT_EVALUATED
    assert discarded.validation.evaluation_id is None


def test_commit_outcome_projection_exposes_request_conflict(tmp_path: Path) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_replacement((0, 0), Decimal("28"))
    workspace.validate()
    first = workspace.commit_with_outcome("first proposal", "outcome-conflict")
    assert first.commit.status is CommitLifecycleState.COMMITTED

    workspace.open_revision(ROOT_REVISION_ID)
    workspace.propose_replacement((0, 0), Decimal("29"))
    workspace.validate()
    conflict = workspace.commit_with_outcome("first proposal", "outcome-conflict")
    assert conflict.commit.status is CommitLifecycleState.CONFLICT
    assert conflict.commit.request_id == "outcome-conflict"
    assert conflict.commit.message
    assert conflict.change_set.proposal_state is ProposalLifecycleState.VALIDATED
    assert len(conflict.history) == 2
    subsequent = workspace.propose_replacement((1, 0), Decimal("37"))
    assert subsequent.commit.status is CommitLifecycleState.NOT_STARTED


def test_commit_outcome_projection_reports_post_commit_persistence_uncertainty(
    tmp_path: Path,
) -> None:
    repository = JsonCalibrationRevisionHistoryRepository(tmp_path)
    idempotency = JsonCommitIdempotencyRepository(tmp_path)
    workspace = CalibrationWorkspaceService(repository, idempotency)
    workspace.propose_replacement((2, 1), Decimal("57"))
    workspace.validate()

    def fail_backfill(*_args: object, **_kwargs: object) -> None:
        raise OSError("controlled success-record persistence failure")

    idempotency.remember_successful_commit = fail_backfill
    result = workspace.commit_with_outcome("indeterminate outcome", "outcome-indeterminate")
    assert result.commit.status is CommitLifecycleState.INDETERMINATE
    assert result.commit.message is not None
    assert len(result.history) == 2
    assert result.explorer.revision_id == str(ROOT_REVISION_ID)


def test_inspector_projection_tracks_active_cell_and_engineering_deltas() -> None:
    workspace = CalibrationWorkspaceService(InMemoryCalibrationRevisionHistoryRepository())
    workspace.propose_replacement((0, 0), Decimal("30"))
    workspace.propose_replacement((2, 2), Decimal("70"))
    app = object.__new__(CalibrationWorkspaceApp)
    app.model = workspace.query()
    app.selected = {(0, 0), (2, 2)}
    app.active_coordinate = (0, 0)

    content = app._inspector_content()
    assert "Selected coordinates: (0, 0), (2, 2)" in content
    assert "Inspected coordinate: (0, 0)" in content
    assert "X-axis (Engine speed): 1500 rpm" in content
    assert "Y-axis (Manifold pressure): 50 kPa" in content
    assert "Authoritative value: 25 %" in content
    assert "Proposed value: 30 %" in content
    assert "Absolute delta: +5 percentage points" in content
    assert "Relative delta: +20%" in content
    assert f"Revision: {ROOT_REVISION_ID}" in content
    assert f"Proposal: {app.model.change_set.proposal_id}" in content
    assert f"Proposal version: {app.model.change_set.proposal_version}" in content
    assert "Validation: not_evaluated" in content

def test_inspector_preserves_non_symmetric_coordinate_orientation() -> None:
    workspace = CalibrationWorkspaceService(
        InMemoryCalibrationRevisionHistoryRepository()
    )
    workspace.propose_replacement((2, 0), Decimal("50"))

    app = object.__new__(CalibrationWorkspaceApp)
    app.model = workspace.query()
    app.selected = {(2, 0)}
    app.active_coordinate = (2, 0)

    content = app._inspector_content()

    assert "Selected coordinates: (2, 0)" in content
    assert "Inspected coordinate: (2, 0)" in content
    assert "X-axis (Engine speed): 3500 rpm" in content
    assert "Y-axis (Manifold pressure): 50 kPa" in content
    assert "Authoritative value: 45 %" in content
    assert "Proposed value: 50 %" in content
    assert "Absolute delta: +5 percentage points" in content

def test_inspector_distinguishes_transposed_coordinate_values() -> None:
    workspace = CalibrationWorkspaceService(
        InMemoryCalibrationRevisionHistoryRepository()
    )
    model = workspace.query()

    app = object.__new__(CalibrationWorkspaceApp)
    app.model = model

    app.selected = {(2, 0)}
    app.active_coordinate = (2, 0)
    x_major_content = app._inspector_content()

    app.selected = {(0, 2)}
    app.active_coordinate = (0, 2)
    y_major_content = app._inspector_content()

    assert "Inspected coordinate: (2, 0)" in x_major_content
    assert "X-axis (Engine speed): 3500 rpm" in x_major_content
    assert "Y-axis (Manifold pressure): 50 kPa" in x_major_content
    assert "Authoritative value: 45 %" in x_major_content

    assert "Inspected coordinate: (0, 2)" in y_major_content
    assert "X-axis (Engine speed): 1500 rpm" in y_major_content
    assert "Y-axis (Manifold pressure): 150 kPa" in y_major_content
    assert "Authoritative value: 38 %" in y_major_content

    assert x_major_content != y_major_content

def test_inspector_distinguishes_stale_from_current_validation() -> None:
    workspace = CalibrationWorkspaceService(
        InMemoryCalibrationRevisionHistoryRepository()
    )

    workspace.propose_replacement((0, 0), Decimal("30"))
    validated = workspace.validate()

    first_version = validated.change_set.proposal_version
    first_evaluation_id = validated.validation.evaluation_id

    assert first_evaluation_id is not None
    assert validated.validation.status is ValidationLifecycleState.VALID
    assert validated.validation.evaluated_proposal_version == first_version
    assert validated.validation.validated_proposal_version == first_version

    app = object.__new__(CalibrationWorkspaceApp)
    app.model = validated
    app.selected = {(0, 0)}
    app.active_coordinate = (0, 0)

    validated_content = app._inspector_content()

    assert "Validation: valid" in validated_content
    assert f"Proposal version: {first_version}" in validated_content
    assert f"Evaluation: {first_evaluation_id}" in validated_content
    assert (
        f"Evaluated proposal version: {first_version}"
        in validated_content
    )
    assert (
        f"Validated proposal version: {first_version}"
        in validated_content
    )

    edited = workspace.propose_replacement((1, 0), Decimal("40"))
    second_version = edited.change_set.proposal_version

    assert second_version == first_version + 1
    assert edited.validation.status is ValidationLifecycleState.STALE
    assert edited.validation.evaluation_id == first_evaluation_id
    assert edited.validation.evaluated_proposal_version == first_version
    assert edited.validation.validated_proposal_version == first_version

    app.model = edited

    stale_content = app._inspector_content()

    assert "Validation: stale" in stale_content
    assert f"Proposal version: {second_version}" in stale_content
    assert f"Evaluation: {first_evaluation_id}" in stale_content
    assert (
        f"Evaluated proposal version: {first_version}"
        in stale_content
    )
    assert (
        f"Validated proposal version: {first_version}"
        in stale_content
    )

    revalidated = workspace.validate()

    assert revalidated.validation.status is ValidationLifecycleState.VALID
    assert (
        revalidated.validation.evaluated_proposal_version
        == second_version
    )
    assert (
        revalidated.validation.validated_proposal_version
        == second_version
    )

    app.model = revalidated

    revalidated_content = app._inspector_content()

    assert "Validation: valid" in revalidated_content
    assert f"Proposal version: {second_version}" in revalidated_content
    assert (
        f"Evaluated proposal version: {second_version}"
        in revalidated_content
    )
    assert (
        f"Validated proposal version: {second_version}"
        in revalidated_content
    )

def test_inspector_marks_relative_delta_undefined_at_zero_baseline() -> None:
    workspace = CalibrationWorkspaceService(InMemoryCalibrationRevisionHistoryRepository())
    workspace.propose_replacement((0, 0), Decimal("1"))
    model = workspace.query()
    zero_cell = replace(
        model.table.cells[0][0],
        authoritative_value="0",
        proposed_value="1",
        absolute_delta="1",
        relative_delta_percent=None,
    )
    first_row = (zero_cell, *model.table.cells[0][1:])
    model = replace(
        model,
        table=replace(
            model.table,
            cells=(first_row, *model.table.cells[1:]),
        ),
    )
    app = object.__new__(CalibrationWorkspaceApp)
    app.model = model
    app.selected = {(0, 0)}
    app.active_coordinate = (0, 0)

    assert (
        "Relative delta: not defined (authoritative value is zero)"
        in app._inspector_content()
    )
