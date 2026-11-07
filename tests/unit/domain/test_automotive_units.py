"""Tests for canonical automotive units and conversions."""

from decimal import Decimal

import pytest

from standailone.domain import DimensionMismatchError, QuantityValue
from standailone.domain.automotive_units import (
    BAR,
    DEGREE_CELSIUS,
    DELTA_DEGREE_CELSIUS,
    GRAM,
    GRAM_PER_SECOND,
    JOULE,
    KELVIN,
    KILOGRAM,
    KILOGRAM_PER_SECOND,
    KILOMETRE_PER_HOUR,
    KILOPASCAL,
    KILOWATT,
    MILLISECOND,
    NEWTON_METRE_TORQUE,
    PASCAL,
    PERCENT,
    REVOLUTION_PER_MINUTE,
    SECOND,
    WATT,
)


def test_percent_conversion() -> None:
    value = QuantityValue(Decimal("50"), PERCENT)

    assert value.canonical_magnitude() == Decimal("0.50")


def test_pressure_conversions() -> None:
    assert QuantityValue(Decimal("1"), KILOPASCAL).convert_to(PASCAL).magnitude == Decimal("1000")

    assert QuantityValue(Decimal("100"), KILOPASCAL).convert_to(BAR).magnitude == Decimal("1")


def test_time_conversion() -> None:
    assert QuantityValue(Decimal("1000"), MILLISECOND).convert_to(SECOND).magnitude == Decimal("1")


def test_mass_conversion() -> None:
    assert QuantityValue(Decimal("1000"), GRAM).convert_to(KILOGRAM).magnitude == Decimal("1")


def test_mass_flow_conversion() -> None:
    assert QuantityValue(Decimal("1000"), GRAM_PER_SECOND).convert_to(
        KILOGRAM_PER_SECOND
    ).magnitude == Decimal("1")


def test_absolute_celsius_to_kelvin() -> None:
    assert QuantityValue(Decimal("0"), DEGREE_CELSIUS).convert_to(KELVIN).magnitude == Decimal(
        "273.15"
    )


def test_temperature_difference_does_not_apply_absolute_offset() -> None:
    assert QuantityValue(Decimal("10"), DELTA_DEGREE_CELSIUS).convert_to(
        KELVIN
    ).magnitude == Decimal("10")


def test_vehicle_speed_conversion() -> None:
    value = QuantityValue(
        Decimal("36"),
        KILOMETRE_PER_HOUR,
    )

    assert value.canonical_magnitude() == Decimal("10.00000000000000000000000000")


def test_power_conversion() -> None:
    assert QuantityValue(Decimal("1"), KILOWATT).convert_to(WATT).magnitude == Decimal("1000")


def test_rpm_conversion_uses_declared_pi_approximation() -> None:
    value = QuantityValue(
        Decimal("60"),
        REVOLUTION_PER_MINUTE,
    )

    expected = Decimal("6.283185307179586476925286766")
    assert abs(value.canonical_magnitude() - expected) < Decimal("1e-27")


def test_torque_and_energy_are_dimensionally_nonconvertible() -> None:
    with pytest.raises(DimensionMismatchError):
        QuantityValue(
            Decimal("100"),
            NEWTON_METRE_TORQUE,
        ).convert_to(JOULE)
