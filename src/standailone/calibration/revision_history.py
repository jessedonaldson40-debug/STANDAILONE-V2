"""Immutable, calibration-scoped authoritative revision history."""

from __future__ import annotations

from collections import deque

from standailone.calibration.application import (
    CalibrationApplicationRecord,
    CalibrationApplicationResult,
)
from standailone.calibration.application_errors import CalibrationApplicationError
from standailone.calibration.model import CalibrationRevision
from standailone.calibration.revision_history_errors import (
    CalibrationRevisionCycleError,
    CalibrationRevisionHistoryConflictError,
    CalibrationRevisionLineageConflictError,
    DuplicateCalibrationRevisionIdentityError,
    InconsistentCalibrationApplicationEvidenceError,
    InvalidCalibrationRevisionHistoryError,
    UnknownCalibrationParentRevisionError,
    UnknownCalibrationRevisionError,
)
from standailone.domain.primitives import EngineeringIdentifier


def _identifier_key(identifier: EngineeringIdentifier) -> tuple[str, str]:
    return identifier.namespace, identifier.value


def _require_revision_id(value: object) -> EngineeringIdentifier:
    if type(value) is not EngineeringIdentifier:
        raise InvalidCalibrationRevisionHistoryError(
            "revision_id must be an EngineeringIdentifier."
        )
    return value


def _identifier_context(value: object) -> str:
    if type(value) is EngineeringIdentifier:
        return str(value)
    return "<invalid>"


class CalibrationRevisionHistory:
    """Immutable lineage graph admitting roots and governed successors only."""

    __slots__ = ("_calibration_id", "_revisions", "_root_revision")

    def __new__(cls, *args: object, **kwargs: object) -> CalibrationRevisionHistory:
        raise TypeError("Use establish_root to create a CalibrationRevisionHistory.")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("CalibrationRevisionHistory is immutable.")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("CalibrationRevisionHistory is immutable.")

    @classmethod
    def establish_root(
        cls,
        root_revision: CalibrationRevision,
    ) -> CalibrationRevisionHistory:
        """Establish one history from an explicit parentless revision."""

        if cls is not CalibrationRevisionHistory:
            raise InvalidCalibrationRevisionHistoryError(
                "CalibrationRevisionHistory cannot be subclassed for construction."
            )
        if type(root_revision) is not CalibrationRevision:
            raise InvalidCalibrationRevisionHistoryError(
                "root_revision must be a CalibrationRevision."
            )
        if root_revision.parent_revision_id is not None:
            raise InvalidCalibrationRevisionHistoryError(
                "The root revision must not have a parent revision."
            )

        return cls._create(
            calibration_id=root_revision.calibration_id,
            root_revision=root_revision,
            revisions=(root_revision,),
        )

    @classmethod
    def _create(
        cls,
        *,
        calibration_id: EngineeringIdentifier,
        root_revision: CalibrationRevision,
        revisions: tuple[CalibrationRevision, ...],
    ) -> CalibrationRevisionHistory:
        history = object.__new__(cls)
        object.__setattr__(history, "_calibration_id", calibration_id)
        object.__setattr__(history, "_root_revision", root_revision)
        object.__setattr__(
            history,
            "_revisions",
            tuple(sorted(revisions, key=lambda revision: _identifier_key(revision.revision_id))),
        )
        return history

    @property
    def calibration_id(self) -> EngineeringIdentifier:
        """Return the calibration identity that scopes this history."""

        return self._calibration_id

    @property
    def root_revision(self) -> CalibrationRevision:
        """Return the immutable root revision."""

        return self._root_revision

    @property
    def revisions(self) -> tuple[CalibrationRevision, ...]:
        """Return all revisions in deterministic identity order."""

        return self._revisions

    def contains_revision(self, revision_id: EngineeringIdentifier) -> bool:
        """Return whether an exact revision identity is in this history."""

        selected_id = _require_revision_id(revision_id)
        return self._find_revision(selected_id) is not None

    def get_revision(self, revision_id: EngineeringIdentifier) -> CalibrationRevision:
        """Retrieve one exact revision or raise for an unknown identity."""

        selected_id = _require_revision_id(revision_id)
        revision = self._find_revision(selected_id)
        if revision is None:
            raise UnknownCalibrationRevisionError(
                f"Unknown calibration revision in history: {selected_id}."
            )
        return revision

    def get_parent_revision(
        self,
        revision_id: EngineeringIdentifier,
    ) -> CalibrationRevision | None:
        """Return the exact parent, or None for the history root."""

        revision = self.get_revision(revision_id)
        if revision.parent_revision_id is None:
            return None

        parent = self._find_revision(revision.parent_revision_id)
        if parent is None:
            raise CalibrationRevisionLineageConflictError(
                f"Revision {revision.revision_id} references missing parent "
                f"{revision.parent_revision_id}."
            )
        return parent

    def get_child_revisions(
        self,
        revision_id: EngineeringIdentifier,
    ) -> tuple[CalibrationRevision, ...]:
        """Return direct children in deterministic identity order."""

        selected = self.get_revision(revision_id)
        children = (
            revision
            for revision in self._revisions
            if revision.parent_revision_id == selected.revision_id
        )
        return tuple(sorted(children, key=lambda revision: _identifier_key(revision.revision_id)))

    def get_ancestors(
        self,
        revision_id: EngineeringIdentifier,
    ) -> tuple[CalibrationRevision, ...]:
        """Return ancestors from direct parent toward the root."""

        current = self.get_revision(revision_id)
        ancestors: list[CalibrationRevision] = []
        visited = {current.revision_id}

        while current.parent_revision_id is not None:
            parent_id = current.parent_revision_id
            if parent_id in visited:
                raise CalibrationRevisionCycleError(
                    f"Cycle detected while traversing ancestors of {revision_id}."
                )
            parent = self._find_revision(parent_id)
            if parent is None:
                raise CalibrationRevisionLineageConflictError(
                    f"Revision {current.revision_id} references missing parent {parent_id}."
                )
            ancestors.append(parent)
            visited.add(parent.revision_id)
            current = parent

        return tuple(ancestors)

    def get_descendants(
        self,
        revision_id: EngineeringIdentifier,
    ) -> tuple[CalibrationRevision, ...]:
        """Return descendants breadth-first with deterministically ordered siblings."""

        selected = self.get_revision(revision_id)
        descendants: list[CalibrationRevision] = []
        visited = {selected.revision_id}
        pending = deque(self.get_child_revisions(selected.revision_id))

        while pending:
            current = pending.popleft()
            if current.revision_id in visited:
                raise CalibrationRevisionCycleError(
                    f"Cycle detected while traversing descendants of {revision_id}."
                )
            visited.add(current.revision_id)
            descendants.append(current)
            pending.extend(self.get_child_revisions(current.revision_id))

        return tuple(descendants)

    def admit_successor(
        self,
        application_result: CalibrationApplicationResult,
    ) -> CalibrationRevisionHistory:
        """Return a new history containing one coherently applied successor."""

        if type(application_result) is not CalibrationApplicationResult:
            raise InvalidCalibrationRevisionHistoryError(
                "application_result must be a CalibrationApplicationResult."
            )
        if type(application_result.record) is not CalibrationApplicationRecord:
            raise InconsistentCalibrationApplicationEvidenceError(
                "Application result must contain a CalibrationApplicationRecord."
            )

        try:
            validated_result = CalibrationApplicationResult(
                record=application_result.record,
                successor_revision=application_result.successor_revision,
            )
        except CalibrationApplicationError as error:
            raise InconsistentCalibrationApplicationEvidenceError(
                "DOMAIN-0010 application evidence for base "
                f"{_identifier_context(application_result.record.base_revision_id)} and "
                "successor "
                f"{_identifier_context(application_result.record.successor_revision_id)} "
                "is not internally coherent."
            ) from error

        record = validated_result.record
        successor = validated_result.successor_revision
        proposal = record.decision.proposal
        if record.base_revision_id != proposal.base_revision_id:
            raise InconsistentCalibrationApplicationEvidenceError(
                f"Application record base {record.base_revision_id} does not match proposal "
                f"base {proposal.base_revision_id}."
            )

        if proposal.calibration_id != self._calibration_id:
            raise CalibrationRevisionHistoryConflictError(
                f"Application proposal calibration {proposal.calibration_id} does not match "
                f"history calibration {self._calibration_id}."
            )
        if successor.calibration_id != self._calibration_id:
            raise CalibrationRevisionHistoryConflictError(
                f"Successor revision {successor.revision_id} calibration "
                f"{successor.calibration_id} does not match history calibration "
                f"{self._calibration_id}."
            )

        base_revision = self._find_revision(record.base_revision_id)
        if base_revision is None:
            raise UnknownCalibrationParentRevisionError(
                f"Application base revision {record.base_revision_id} is not in this history."
            )
        if base_revision.calibration_id != self._calibration_id:
            raise CalibrationRevisionHistoryConflictError(
                f"Application base revision {base_revision.revision_id} does not belong to "
                f"history calibration {self._calibration_id}."
            )

        if successor.revision_id in self._revision_ids():
            raise DuplicateCalibrationRevisionIdentityError(
                f"Duplicate calibration revision identity: {successor.revision_id}."
            )
        if successor.parent_revision_id != base_revision.revision_id:
            raise InconsistentCalibrationApplicationEvidenceError(
                f"Successor revision {successor.revision_id} parent "
                f"{successor.parent_revision_id} does not match application base "
                f"{base_revision.revision_id}."
            )

        self._validate_parent_chain(base_revision, successor.revision_id)
        return self._create(
            calibration_id=self._calibration_id,
            root_revision=self._root_revision,
            revisions=(*self._revisions, successor),
        )

    def _find_revision(
        self,
        revision_id: EngineeringIdentifier,
    ) -> CalibrationRevision | None:
        for revision in self._revisions:
            if revision.revision_id == revision_id:
                return revision
        return None

    def _revision_ids(self) -> frozenset[EngineeringIdentifier]:
        return frozenset(revision.revision_id for revision in self._revisions)

    def _validate_parent_chain(
        self,
        base_revision: CalibrationRevision,
        successor_revision_id: EngineeringIdentifier,
    ) -> None:
        current: CalibrationRevision | None = base_revision
        visited: set[EngineeringIdentifier] = set()

        while current is not None:
            if current.revision_id == successor_revision_id:
                raise CalibrationRevisionCycleError(
                    f"Successor revision {successor_revision_id} would create a lineage cycle."
                )
            if current.revision_id in visited:
                raise CalibrationRevisionCycleError(
                    f"Existing ancestry contains a cycle at revision {current.revision_id}."
                )
            visited.add(current.revision_id)

            parent_id = current.parent_revision_id
            if parent_id is None:
                return
            current = self._find_revision(parent_id)
            if current is None:
                raise CalibrationRevisionLineageConflictError(
                    f"Existing revision ancestry references missing parent {parent_id}."
                )

        raise CalibrationRevisionLineageConflictError(
            f"Application base revision {base_revision.revision_id} does not reach the root."
        )
