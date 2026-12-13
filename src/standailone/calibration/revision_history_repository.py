"""Persistence-neutral repository semantics for calibration revision histories."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Protocol

from standailone.calibration.application import (
    CalibrationApplicationRecord,
    CalibrationApplicationResult,
)
from standailone.calibration.model import CalibrationRevision
from standailone.calibration.revision_history import CalibrationRevisionHistory
from standailone.calibration.revision_history_errors import (
    CalibrationRevisionHistoryError,
)
from standailone.calibration.revision_history_repository_errors import (
    CalibrationRevisionHistoryNotFoundError,
    CalibrationRevisionHistoryReconstructionError,
    DuplicateCalibrationRevisionHistoryError,
    InvalidCalibrationRevisionHistoryRepositoryError,
    StaleCalibrationRevisionHistoryVersionError,
    UnsupportedCalibrationRevisionHistoryEvidenceError,
)
from standailone.domain.primitives import EngineeringIdentifier


class CalibrationRevisionHistoryRepositoryVersion:
    """Opaque process-local token for conditional repository updates."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "<CalibrationRevisionHistoryRepositoryVersion>"


@dataclass(frozen=True, slots=True)
class VersionedCalibrationRevisionHistory:
    """An immutable reconstructed history paired with its opaque repository version."""

    history: CalibrationRevisionHistory
    version: CalibrationRevisionHistoryRepositoryVersion

    def __post_init__(self) -> None:
        if type(self.history) is not CalibrationRevisionHistory:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "history must be a CalibrationRevisionHistory."
            )
        if type(self.version) is not CalibrationRevisionHistoryRepositoryVersion:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "version must be a CalibrationRevisionHistoryRepositoryVersion."
            )


class CalibrationRevisionHistoryRepository(Protocol):
    """Persistence-neutral operations for one history per calibration scope."""

    def get(
        self,
        calibration_id: EngineeringIdentifier,
    ) -> VersionedCalibrationRevisionHistory | None:
        """Return the exact retained history, or None when it is absent."""
        ...

    def establish_root(
        self,
        root_revision: CalibrationRevision,
    ) -> VersionedCalibrationRevisionHistory:
        """Atomically establish a validated root when no history exists."""
        ...

    def commit_successor(
        self,
        calibration_id: EngineeringIdentifier,
        expected_version: CalibrationRevisionHistoryRepositoryVersion,
        application_result: CalibrationApplicationResult,
    ) -> VersionedCalibrationRevisionHistory:
        """Conditionally commit one DOMAIN-0011-admitted successor."""
        ...

    def find_application_result(
        self,
        calibration_id: EngineeringIdentifier,
        successor_revision_id: EngineeringIdentifier,
    ) -> CalibrationApplicationResult | None:
        """Return retained application evidence for an exact successor identity."""
        ...


@dataclass(frozen=True, slots=True)
class _RetainedHistory:
    root_revision: CalibrationRevision
    application_results: tuple[CalibrationApplicationResult, ...]
    version: CalibrationRevisionHistoryRepositoryVersion


def _identifier_key(identifier: EngineeringIdentifier) -> tuple[str, str]:
    return identifier.namespace, identifier.value


def _result_identifiers(
    result: CalibrationApplicationResult,
) -> tuple[EngineeringIdentifier, EngineeringIdentifier]:
    if type(result) is not CalibrationApplicationResult:
        raise UnsupportedCalibrationRevisionHistoryEvidenceError(
            "Retained successor evidence must be a CalibrationApplicationResult."
        )
    if type(result.record) is not CalibrationApplicationRecord:
        raise UnsupportedCalibrationRevisionHistoryEvidenceError(
            "Retained application result must contain a CalibrationApplicationRecord."
        )

    base_revision_id = result.record.base_revision_id
    successor_revision_id = result.successor_revision.revision_id
    if type(base_revision_id) is not EngineeringIdentifier:
        raise UnsupportedCalibrationRevisionHistoryEvidenceError(
            "Retained application base identity is invalid."
        )
    if type(successor_revision_id) is not EngineeringIdentifier:
        raise UnsupportedCalibrationRevisionHistoryEvidenceError(
            "Retained successor identity is invalid."
        )
    return base_revision_id, successor_revision_id


def _reconstruct_history(
    retained: _RetainedHistory,
) -> CalibrationRevisionHistory:
    try:
        history = CalibrationRevisionHistory.establish_root(retained.root_revision)
    except CalibrationRevisionHistoryError as error:
        raise CalibrationRevisionHistoryReconstructionError(
            "Retained root revision cannot establish a DOMAIN-0011 history."
        ) from error

    pending = list(retained.application_results)
    while pending:
        eligible: list[
            tuple[
                tuple[str, str],
                CalibrationApplicationResult,
            ]
        ] = []
        for result in pending:
            base_revision_id, successor_revision_id = _result_identifiers(result)
            if history.contains_revision(base_revision_id):
                eligible.append((_identifier_key(successor_revision_id), result))

        if not eligible:
            unresolved = tuple(
                str(_result_identifiers(result)[1])
                for result in sorted(
                    pending,
                    key=lambda item: _identifier_key(_result_identifiers(item)[1]),
                )
            )
            raise CalibrationRevisionHistoryReconstructionError(
                "Retained successor evidence has missing or unreachable parents: "
                f"{', '.join(unresolved)}."
            )

        eligible.sort(key=lambda item: item[0])
        for _, result in eligible:
            try:
                history = history.admit_successor(result)
            except CalibrationRevisionHistoryError as error:
                raise CalibrationRevisionHistoryReconstructionError(
                    "Retained application evidence cannot be admitted by DOMAIN-0011."
                ) from error
            pending.remove(result)

    return history


class InMemoryCalibrationRevisionHistoryRepository:
    """Reference repository proving semantics without physical durability."""

    __slots__ = ("_histories", "_lock")

    def __init__(self) -> None:
        self._histories: dict[EngineeringIdentifier, _RetainedHistory] = {}
        self._lock = RLock()

    def get(
        self,
        calibration_id: EngineeringIdentifier,
    ) -> VersionedCalibrationRevisionHistory | None:
        if type(calibration_id) is not EngineeringIdentifier:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "calibration_id must be an EngineeringIdentifier."
            )

        with self._lock:
            retained = self._histories.get(calibration_id)
            if retained is None:
                return None
            history = _reconstruct_history(retained)
            return VersionedCalibrationRevisionHistory(history, retained.version)

    def establish_root(
        self,
        root_revision: CalibrationRevision,
    ) -> VersionedCalibrationRevisionHistory:
        history = CalibrationRevisionHistory.establish_root(root_revision)

        retained = _RetainedHistory(
            root_revision=root_revision,
            application_results=(),
            version=CalibrationRevisionHistoryRepositoryVersion(),
        )
        with self._lock:
            if history.calibration_id in self._histories:
                raise DuplicateCalibrationRevisionHistoryError(
                    f"A calibration revision history already exists for "
                    f"{history.calibration_id} in this repository."
                )
            self._histories[history.calibration_id] = retained

        return VersionedCalibrationRevisionHistory(history, retained.version)

    def commit_successor(
        self,
        calibration_id: EngineeringIdentifier,
        expected_version: CalibrationRevisionHistoryRepositoryVersion,
        application_result: CalibrationApplicationResult,
    ) -> VersionedCalibrationRevisionHistory:
        if type(calibration_id) is not EngineeringIdentifier:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "calibration_id must be an EngineeringIdentifier."
            )
        if type(expected_version) is not CalibrationRevisionHistoryRepositoryVersion:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "expected_version must be a CalibrationRevisionHistoryRepositoryVersion."
            )
        if type(application_result) is not CalibrationApplicationResult:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "application_result must be a CalibrationApplicationResult."
            )

        with self._lock:
            retained = self._histories.get(calibration_id)
            if retained is None:
                raise CalibrationRevisionHistoryNotFoundError(
                    f"No calibration revision history exists for {calibration_id}."
                )
            if expected_version is not retained.version:
                raise StaleCalibrationRevisionHistoryVersionError(
                    f"Expected repository version is stale for calibration {calibration_id}."
                )

            history = _reconstruct_history(retained)
            updated_history = history.admit_successor(application_result)
            updated_retained = _RetainedHistory(
                root_revision=retained.root_revision,
                application_results=(*retained.application_results, application_result),
                version=CalibrationRevisionHistoryRepositoryVersion(),
            )
            self._histories[calibration_id] = updated_retained

            return VersionedCalibrationRevisionHistory(
                updated_history,
                updated_retained.version,
            )

    def find_application_result(
        self,
        calibration_id: EngineeringIdentifier,
        successor_revision_id: EngineeringIdentifier,
    ) -> CalibrationApplicationResult | None:
        if type(calibration_id) is not EngineeringIdentifier:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "calibration_id must be an EngineeringIdentifier."
            )
        if type(successor_revision_id) is not EngineeringIdentifier:
            raise InvalidCalibrationRevisionHistoryRepositoryError(
                "successor_revision_id must be an EngineeringIdentifier."
            )
        with self._lock:
            retained = self._histories.get(calibration_id)
            if retained is None:
                return None
            matching: list[CalibrationApplicationResult] = []
            for result in retained.application_results:
                if result.successor_revision.revision_id == successor_revision_id:
                    matching.append(result)
            if len(matching) == 1:
                return matching[0]
            if len(matching) > 1:
                raise InvalidCalibrationRevisionHistoryRepositoryError(
                    "Contradictory retained application evidence has duplicate successor identity."
                )
            return None
