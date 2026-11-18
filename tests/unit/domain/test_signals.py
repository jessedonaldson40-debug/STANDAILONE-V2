from dataclasses import FrozenInstanceError, fields
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from standailone.domain import (
    EngineeringIdentifier,
    EngineeringResult,
    InvalidSignalError,
    InvalidSignalObservationError,
    ProvenanceKind,
    QuantityValue,
    SignalDefinition,
    SignalObservation,
    ValidityState,
)
from standailone.domain.automotive_quantities import (
    ENGINE_SPEED,
    MANIFOLD_ABSOLUTE_PRESSURE,
)
from standailone.domain.automotive_units import KILOPASCAL, REVOLUTION_PER_MINUTE


def signal_id(value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier("signal", value)


def result_for(quantity_id, value):
    return EngineeringResult(
        result_id=EngineeringIdentifier("result", "test"),
        quantity_id=quantity_id,
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.VALID,
        created_at=datetime.now(UTC),
        observed_at=datetime.now(UTC),
        value=value,
    )


def test_signal_definition_accepts_stable_identities():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    assert signal.quantity_id == ENGINE_SPEED.quantity_id


def test_signal_definition_is_frozen():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    with pytest.raises(FrozenInstanceError):
        signal.description = "changed"


@pytest.mark.parametrize("description", ["", " ", " leading", "trailing "])
def test_signal_description_must_be_nonempty_and_trimmed(description):
    with pytest.raises(InvalidSignalError):
        SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id, description)


def test_signal_and_quantity_identity_must_be_distinct():
    identity = ENGINE_SPEED.quantity_id
    with pytest.raises(InvalidSignalError):
        SignalDefinition(identity, identity)


def test_distinct_signals_can_reference_same_quantity():
    measured = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    requested = SignalDefinition(signal_id("engine_speed.requested"), ENGINE_SPEED.quantity_id)
    assert measured.signal_id != requested.signal_id
    assert measured.quantity_id == requested.quantity_id


def test_signal_definition_has_no_runtime_or_transport_fields():
    names = {field.name for field in fields(SignalDefinition)}
    forbidden = {
        "value",
        "provenance",
        "validity",
        "created_at",
        "observed_at",
        "evidence",
        "confidence",
        "uncertainty",
        "can_id",
        "pid",
        "did",
        "ecu_address",
        "scale",
        "offset",
        "byte_order",
    }
    assert names == {"signal_id", "quantity_id", "description"}
    assert names.isdisjoint(forbidden)


def test_compatible_signal_observation_is_accepted():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("3500"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    assert observation.signal is signal
    assert observation.result is result


def test_quantity_identity_mismatch_is_rejected_even_when_both_are_valid():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        MANIFOLD_ABSOLUTE_PRESSURE.quantity_id,
        QuantityValue(Decimal("100"), KILOPASCAL),
    )
    with pytest.raises(InvalidSignalObservationError):
        SignalObservation(signal, result)


def test_zero_value_remains_valid():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("0"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    assert observation.result.value.magnitude == 0
    assert observation.result.validity is ValidityState.VALID


def test_unavailable_result_does_not_fabricate_value():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = EngineeringResult(
        result_id=EngineeringIdentifier("result", "unavailable"),
        quantity_id=ENGINE_SPEED.quantity_id,
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.UNAVAILABLE,
        created_at=datetime.now(UTC),
    )
    observation = SignalObservation(signal, result)
    assert observation.result.value is None


def test_signal_observation_is_frozen():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("3500"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    with pytest.raises(FrozenInstanceError):
        observation.signal = signal
