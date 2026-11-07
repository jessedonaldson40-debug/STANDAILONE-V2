"""Tests for generic governed configuration facts."""

from dataclasses import FrozenInstanceError

import pytest

from standailone.domain.configuration import (
    ConfigurationFact,
    InvalidConfigurationFactError,
)
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind


def evidence(value: str) -> EvidenceReference:
    return EvidenceReference(
        EngineeringIdentifier("evidence", value),
        EvidenceType.DOCUMENT,
    )


def test_verified_fact_requires_evidence() -> None:
    with pytest.raises(InvalidConfigurationFactError):
        ConfigurationFact("value", ProvenanceKind.VERIFIED)


def test_verified_fact_with_evidence_is_accepted() -> None:
    fact = ConfigurationFact(
        "value",
        ProvenanceKind.VERIFIED,
        (evidence("source-a"),),
    )
    assert fact.provenance is ProvenanceKind.VERIFIED


def test_duplicate_evidence_identity_is_rejected() -> None:
    item = evidence("source-a")
    with pytest.raises(InvalidConfigurationFactError):
        ConfigurationFact(
            "value",
            ProvenanceKind.MANUFACTURER_PROVIDED,
            (item, item),
        )


def test_configuration_fact_is_frozen() -> None:
    fact = ConfigurationFact("value", ProvenanceKind.USER_PROVIDED)
    with pytest.raises(FrozenInstanceError):
        fact.value = "other"  # type: ignore[misc]
