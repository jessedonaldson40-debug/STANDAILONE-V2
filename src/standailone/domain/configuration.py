"""Governed configuration facts with provenance and evidence."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.domain.errors import DomainError
from standailone.domain.evidence import EvidenceReference
from standailone.domain.primitives import ProvenanceKind


class InvalidConfigurationFactError(DomainError):
    """Raised when a governed configuration fact violates invariants."""


@dataclass(frozen=True, slots=True)
class ConfigurationFact[T]:
    """Immutable configuration assertion with provenance and evidence."""

    value: T
    provenance: ProvenanceKind
    evidence: tuple[EvidenceReference, ...] = ()

    def __post_init__(self) -> None:
        if self.provenance is ProvenanceKind.VERIFIED and not self.evidence:
            raise InvalidConfigurationFactError("Verified configuration facts require evidence.")

        evidence_ids = tuple(item.evidence_id for item in self.evidence)
        if len(evidence_ids) != len(set(evidence_ids)):
            raise InvalidConfigurationFactError(
                "Configuration fact contains duplicate evidence identifiers."
            )
