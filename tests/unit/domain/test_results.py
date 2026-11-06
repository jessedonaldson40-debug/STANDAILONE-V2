"""Tests for evidence, uncertainty, and engineering-result invariants."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from standailone.domain import (
    PRESSURE,
    Confidence,
    EngineeringIdentifier,
    EngineeringResult,
    EvidenceReference,
    EvidenceType,
    InvalidConfidenceError,
    InvalidResultStateError,
    InvalidUncertaintyError,
    MeasurementUncertainty,
    ProvenanceKind,
    QuantityValue,
    UnitDefinition,
    ValidityState,
)

PASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "pascal"),
    symbol="Pa",
    dimension=PRESSURE,
)

NOW = datetime(2026, 11, 6, 13, 0, tzinfo=UTC)


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def pressure_value(value: str = "250000") -> QuantityValue:
    return QuantityValue(Decimal(value), PASCAL)


def model_run_evidence() -> EvidenceReference:
    return EvidenceReference(
        evidence_id=identifier("evidence", "model_run_001"),
        evidence_type=EvidenceType.MODEL_RUN,
    )


def test_confidence_range_is_enforced() -> None:
    with pytest.raises(InvalidConfidenceError):
        Confidence(score=Decimal("1.1"), method="classifier-v1")


def test_negative_uncertainty_is_rejected() -> None:
    with pytest.raises(InvalidUncertaintyError):
        MeasurementUncertainty(
            standard_uncertainty=pressure_value("-1"),
            method="repeatability-study",
        )


def test_unavailable_result_has_no_value() -> None:
    result = EngineeringResult(
        result_id=identifier("result", "missing_map"),
        quantity_id=identifier("quantity", "manifold_absolute_pressure"),
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.UNAVAILABLE,
        created_at=NOW,
    )

    assert result.value is None


def test_unavailable_result_rejects_value() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "bad_unavailable"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.UNAVAILABLE,
            created_at=NOW,
            value=pressure_value(),
        )


def test_valid_result_requires_value() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "missing_value"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.VALID,
            created_at=NOW,
        )


def test_verified_result_requires_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "unsubstantiated"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.VERIFIED,
            validity=ValidityState.VALID,
            created_at=NOW,
            value=pressure_value(),
        )


def test_calculated_result_requires_parent_or_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "orphan_calculation"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.CALCULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
        )


def test_simulated_result_requires_model_run_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "simulation_without_run"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.SIMULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
        )


def test_simulated_result_accepts_model_run_evidence() -> None:
    result = EngineeringResult(
        result_id=identifier("result", "simulation_map"),
        quantity_id=identifier("quantity", "manifold_absolute_pressure"),
        provenance=ProvenanceKind.SIMULATED,
        validity=ValidityState.OUTSIDE_ENVELOPE,
        created_at=NOW,
        value=pressure_value(),
        evidence=(model_run_evidence(),),
    )

    assert result.validity is ValidityState.OUTSIDE_ENVELOPE


def test_ai_proposed_result_cannot_start_valid() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "ai_suggestion"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.AI_PROPOSED,
            validity=ValidityState.VALID,
            created_at=NOW,
            value=pressure_value(),
        )


def test_created_at_must_be_timezone_aware() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "naive_time"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=datetime(2026, 11, 6, 13, 0),
            value=pressure_value(),
        )


def test_result_cannot_reference_itself_as_parent() -> None:
    result_id = identifier("result", "self_parent")

    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=result_id,
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.CALCULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
            parent_result_ids=(result_id,),
        )
