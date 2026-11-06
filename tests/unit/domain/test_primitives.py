"""Tests for identifiers, enums, and physical dimensions."""

from dataclasses import FrozenInstanceError

import pytest

from standailone.domain import (
    ANGLE,
    ANGULAR_VELOCITY,
    ENERGY,
    PRESSURE,
    TIME,
    TORQUE,
    EngineeringIdentifier,
    InvalidIdentifierError,
    ProvenanceKind,
    ValidityState,
)


def test_engineering_identifier_formats_namespace_and_value() -> None:
    identifier = EngineeringIdentifier("signal", "engine_speed")

    assert str(identifier) == "signal:engine_speed"


@pytest.mark.parametrize(
    ("namespace", "value"),
    [
        ("", "engine_speed"),
        ("signal", ""),
        (" signal", "engine_speed"),
        ("signal ", "engine_speed"),
        ("signal", " engine_speed"),
        ("signal", "engine_speed "),
        ("signal name", "engine_speed"),
    ],
)
def test_invalid_engineering_identifiers_are_rejected(
    namespace: str,
    value: str,
) -> None:
    with pytest.raises(InvalidIdentifierError):
        EngineeringIdentifier(namespace, value)


def test_identifier_is_case_sensitive() -> None:
    first = EngineeringIdentifier("signal", "RPM")
    second = EngineeringIdentifier("signal", "rpm")

    assert first != second


def test_identifier_is_immutable() -> None:
    identifier = EngineeringIdentifier("signal", "engine_speed")

    with pytest.raises(FrozenInstanceError):
        identifier.value = "other"  # type: ignore[misc]


def test_provenance_values_are_stable_strings() -> None:
    assert ProvenanceKind.AI_PROPOSED.value == "ai_proposed"
    assert ProvenanceKind.MEASURED.value == "measured"


def test_validity_values_are_stable_strings() -> None:
    assert ValidityState.OUTSIDE_ENVELOPE.value == "outside_envelope"
    assert ValidityState.NOT_EVALUATED.value == "not_evaluated"


def test_provenance_string_representation_is_stable() -> None:
    assert str(ProvenanceKind.MEASURED) == "measured"
    assert str(ProvenanceKind.AI_PROPOSED) == "ai_proposed"


def test_validity_string_representation_is_stable() -> None:
    assert str(ValidityState.VALID) == "valid"
    assert str(ValidityState.NOT_EVALUATED) == "not_evaluated"


def test_dimension_multiplication_and_division() -> None:
    assert ANGLE / TIME == ANGULAR_VELOCITY


def test_pressure_dimension_is_force_per_area() -> None:
    assert PRESSURE.length == -1
    assert PRESSURE.mass == 1
    assert PRESSURE.time == -2


def test_torque_is_semantically_distinct_from_energy() -> None:
    assert TORQUE != ENERGY
    assert TORQUE.angle == 1
    assert ENERGY.angle == 0
