"""JSON-DOMAIN-0013-compatible durable repository adapter for the offline workspace."""

from __future__ import annotations

import dataclasses
import inspect
import json
import sys
from decimal import Decimal
from enum import Enum
from pathlib import Path
from threading import RLock
from typing import Any

from standailone.calibration.application import CalibrationApplicationResult
from standailone.calibration.history_representation import (
    CalibrationHistoryRepresentation,
    CalibrationHistorySnapshot,
    calibration_history_from_representation,
    calibration_history_to_representation,
)
from standailone.calibration.model import CalibrationRevision
from standailone.calibration.revision_history import CalibrationRevisionHistory
from standailone.calibration.revision_history_repository import (
    CalibrationRevisionHistoryRepositoryVersion,
    VersionedCalibrationRevisionHistory,
)
from standailone.calibration.revision_history_repository_errors import (
    CalibrationRevisionHistoryNotFoundError,
    DuplicateCalibrationRevisionHistoryError,
    InvalidCalibrationRevisionHistoryRepositoryError,
    StaleCalibrationRevisionHistoryVersionError,
)
from standailone.domain.primitives import EngineeringIdentifier

_DATACLASS_TYPES: dict[str, type[Any]] = {}
_ENUM_TYPES: dict[str, type[Enum]] = {}


def _refresh_type_registry() -> None:
    for module in tuple(sys.modules.values()):
        if module is None or not getattr(module, "__name__", "").startswith("standailone"):
            continue
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__:
                continue
            if dataclasses.is_dataclass(cls):
                _DATACLASS_TYPES.setdefault(cls.__name__, cls)
            if inspect.isclass(cls) and issubclass(cls, Enum):
                _ENUM_TYPES.setdefault(cls.__name__, cls)


_refresh_type_registry()


def _json_encode(value: object) -> object:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            "__dataclass__": type(value).__name__,
            "fields": {
                field.name: _json_encode(getattr(value, field.name))
                for field in dataclasses.fields(value)
            },
        }
    if isinstance(value, Enum):
        return {"__enum__": type(value).__name__, "value": value.value}
    if isinstance(value, Decimal):
        return {"__decimal__": str(value)}
    if isinstance(value, tuple):
        return {"__tuple__": [_json_encode(item) for item in value]}
    if isinstance(value, list):
        return [_json_encode(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_encode(item) for key, item in value.items()}
    return value


def _json_decode(value: object) -> object:
    if isinstance(value, dict):
        if "__decimal__" in value:
            return Decimal(value["__decimal__"])
        if "__enum__" in value:
            enum_type = _ENUM_TYPES.get(value["__enum__"])
            if enum_type is None:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    f"Unsupported enum type in durable representation: {value['__enum__']}."
                )
            return enum_type(value["value"])
        if "__tuple__" in value:
            return tuple(_json_decode(item) for item in value["__tuple__"])
        if "__dataclass__" in value:
            cls = _DATACLASS_TYPES.get(value["__dataclass__"])
            if cls is None:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    f"Unsupported dataclass in durable representation: {value['__dataclass__']}."
                )
            fields = {
                name: _json_decode(item)
                for name, item in value["fields"].items()
            }
            return cls(**fields)
        return {key: _json_decode(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_decode(item) for item in value]
    return value


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(_json_encode(value), handle, ensure_ascii=True, indent=2)
        handle.write("\n")
        handle.flush()
    temporary.replace(path)


def read_json(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return _json_decode(json.load(handle))


class JsonCalibrationRevisionHistoryRepository:
    """Atomic JSON adapter using DOMAIN-0013 versioned representation."""

    def __init__(self, storage_directory: str | Path) -> None:
        self._directory = Path(storage_directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._versions: dict[
            EngineeringIdentifier,
            CalibrationRevisionHistoryRepositoryVersion,
        ] = {}
        self._loaded: dict[EngineeringIdentifier, CalibrationHistorySnapshot] = {}

    def _path(self, calibration_id: EngineeringIdentifier) -> Path:
        safe = f"{calibration_id.namespace}-{calibration_id.value}".replace("/", "_")
        return self._directory / f"{safe}.json"

    def _load(self, calibration_id: EngineeringIdentifier) -> CalibrationHistorySnapshot | None:
        if calibration_id in self._loaded:
            return self._loaded[calibration_id]
        path = self._path(calibration_id)
        if not path.exists():
            return None
        representation = read_json(path)
        if not isinstance(representation, CalibrationHistoryRepresentation):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Durable history envelope has an invalid representation type."
            )
        snapshot = calibration_history_from_representation(representation)
        self._loaded[calibration_id] = snapshot
        self._versions[calibration_id] = CalibrationRevisionHistoryRepositoryVersion()
        return snapshot

    def _save(
        self,
        snapshot: CalibrationHistorySnapshot,
        version: CalibrationRevisionHistoryRepositoryVersion,
    ) -> None:
        representation = calibration_history_to_representation(snapshot)
        write_json(self._path(snapshot.calibration_id), representation)
        self._loaded[snapshot.calibration_id] = snapshot
        self._versions[snapshot.calibration_id] = version

    def get(
        self,
        calibration_id: EngineeringIdentifier,
    ) -> VersionedCalibrationRevisionHistory | None:
        with self._lock:
            snapshot = self._load(calibration_id)
            if snapshot is None:
                return None
            history = CalibrationRevisionHistory.establish_root(snapshot.root_revision)
            for result in snapshot.application_results:
                history = history.admit_successor(result)
            version = self._versions[calibration_id]
            return VersionedCalibrationRevisionHistory(history, version)

    def establish_root(
        self,
        root_revision: CalibrationRevision,
    ) -> VersionedCalibrationRevisionHistory:
        with self._lock:
            existing = self._load(root_revision.calibration_id)
            if existing is not None:
                raise DuplicateCalibrationRevisionHistoryError(
                    "A calibration revision history already exists for "
                    f"{root_revision.calibration_id}."
                )
            snapshot = CalibrationHistorySnapshot(
                calibration_id=root_revision.calibration_id,
                root_revision=root_revision,
                application_results=(),
            )
            version = CalibrationRevisionHistoryRepositoryVersion()
            self._save(snapshot, version)
            history = CalibrationRevisionHistory.establish_root(root_revision)
            return VersionedCalibrationRevisionHistory(history, version)

    def commit_successor(
        self,
        calibration_id: EngineeringIdentifier,
        expected_version: CalibrationRevisionHistoryRepositoryVersion,
        application_result: CalibrationApplicationResult,
    ) -> VersionedCalibrationRevisionHistory:
        with self._lock:
            snapshot = self._load(calibration_id)
            if snapshot is None:
                raise CalibrationRevisionHistoryNotFoundError(
                    f"No calibration revision history exists for {calibration_id}."
                )
            retained_version = self._versions[calibration_id]
            if expected_version is not retained_version:
                raise StaleCalibrationRevisionHistoryVersionError(
                    f"Expected repository version is stale for calibration {calibration_id}."
                )
            history = CalibrationRevisionHistory.establish_root(snapshot.root_revision)
            for retained_result in snapshot.application_results:
                history = history.admit_successor(retained_result)
            updated_history = history.admit_successor(application_result)
            updated_snapshot = CalibrationHistorySnapshot(
                calibration_id=calibration_id,
                root_revision=snapshot.root_revision,
                application_results=(*snapshot.application_results, application_result),
            )
            updated_version = CalibrationRevisionHistoryRepositoryVersion()
            self._save(updated_snapshot, updated_version)
            return VersionedCalibrationRevisionHistory(updated_history, updated_version)

    def find_application_result(
        self,
        calibration_id: EngineeringIdentifier,
        successor_revision_id: EngineeringIdentifier,
    ) -> CalibrationApplicationResult | None:
        with self._lock:
            snapshot = self._load(calibration_id)
            if snapshot is None:
                return None
            matching: list[CalibrationApplicationResult] = []
            for result in snapshot.application_results:
                if result.successor_revision.revision_id == successor_revision_id:
                    matching.append(result)
            if len(matching) == 1:
                return matching[0]
            if len(matching) > 1:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "Contradictory retained application evidence has duplicate successor identity."
                )
            return None


class JsonCommitIdempotencyRepository:
    """Persists successful commit requests for same-process and restart retries."""

    REPRESENTATION_VERSION = 1
    _EXTENDED_METADATA_FIELDS = frozenset(
        {"parent_revision_id", "result_fingerprint", "commit_reason"}
    )

    def __init__(self, storage_directory: str | Path) -> None:
        self._directory = Path(storage_directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._path = self._directory / "commit-idempotency.json"
        self._lock = RLock()

    def _load(self) -> dict[str, dict[str, object]]:
        if not self._path.exists():
            return {}
        value = read_json(self._path)
        if not isinstance(value, dict):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Commit idempotency storage must contain a JSON object."
            )
        return value

    def _validated_entry(self, request_id: str) -> dict[str, object] | None:
        entries = self._load()
        if request_id not in entries:
            return None
        retained = entries[request_id]
        if not isinstance(retained, dict):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Commit idempotency entry must contain a JSON object."
            )

        has_version = "representation_version" in retained
        version = retained.get("representation_version")
        if has_version and (
            type(version) is not int or version != self.REPRESENTATION_VERSION
        ):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Unsupported commit-idempotency representation version."
            )

        if not has_version and self._EXTENDED_METADATA_FIELDS.intersection(retained):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Unversioned commit idempotency entry contains partial extended metadata."
            )

        required_fields = {"fingerprint", "result"}
        if has_version:
            required_fields.update(self._EXTENDED_METADATA_FIELDS)
        missing_fields = required_fields.difference(retained)
        if missing_fields:
            missing = ", ".join(sorted(missing_fields))
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                f"Commit idempotency entry is missing required fields: {missing}."
            )

        fingerprint = retained.get("fingerprint")
        result = retained.get("result")
        if not isinstance(fingerprint, str) or not fingerprint:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Commit idempotency proposal fingerprint is malformed."
            )
        if not isinstance(result, CalibrationApplicationResult):
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "Retained commit result has an invalid domain type."
            )

        if has_version:
            parent_revision_id = retained.get("parent_revision_id")
            result_fingerprint = retained.get("result_fingerprint")
            commit_reason = retained.get("commit_reason")
            if (
                not isinstance(parent_revision_id, str)
                or not parent_revision_id
                or not isinstance(result_fingerprint, str)
                or not result_fingerprint
                or not isinstance(commit_reason, str)
                or not commit_reason.strip()
            ):
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "Versioned commit idempotency metadata is malformed."
                )
            if parent_revision_id != str(result.record.base_revision_id):
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "Commit idempotency parent metadata contradicts its application result."
                )
            if commit_reason != result.record.decision.rationale:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "Commit idempotency reason metadata contradicts its application result."
                )
        return retained

    def get_successful_commit(
        self,
        request_id: str,
        request_fingerprint: str | None = None,
    ) -> CalibrationApplicationResult | None:
        with self._lock:
            retained = self._validated_entry(request_id)
            if retained is None:
                return None
            retained_fingerprint = retained.get("fingerprint")
            if request_fingerprint is not None and retained_fingerprint != request_fingerprint:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "An idempotency key was reused for a different proposal fingerprint."
                )
            result = retained.get("result")
            assert isinstance(result, CalibrationApplicationResult)
            return result

    def get_commit_metadata(self, request_id: str) -> dict[str, object] | None:
        with self._lock:
            return self._validated_entry(request_id)

    def remember_successful_commit(
        self,
        request_id: str,
        request_fingerprint: str,
        result: CalibrationApplicationResult,
        *,
        parent_revision_id: EngineeringIdentifier | None = None,
        result_fingerprint: str | None = None,
        commit_reason: str | None = None,
    ) -> None:
        with self._lock:
            retained = self._load()
            retained[request_id] = {
                "representation_version": self.REPRESENTATION_VERSION,
                "fingerprint": request_fingerprint,
                "result": result,
                "parent_revision_id": (
                    str(parent_revision_id) if parent_revision_id is not None else None
                ),
                "result_fingerprint": result_fingerprint,
                "commit_reason": commit_reason,
            }
            write_json(self._path, retained)
