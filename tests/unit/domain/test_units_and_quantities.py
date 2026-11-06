"""Tests for units, conversion, quantities, and specifications."""

from decimal import Decimal

import pytest

from standailone.domain import (
    PRESSURE,
    TEMPERATURE,
    AmbiguousUnitError,
    DimensionMismatchError,
    EngineeringIdentifier,
    InvalidQuantityError,
    InvalidUnitError,
    QuantitySpecification,
    QuantityValue,
    UnitDefinition,
    UnitRegistry,
)


def unit_id(value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier("unit", value)


PASCAL = UnitDefinition(
    unit_id=unit_id("pascal"),
    symbol="Pa",
    dimension=PRESSURE,
)

KILOPASCAL = UnitDefinition(
    unit_id=unit_id("kilopascal"),
    symbol="kPa",
    dimension=PRESSURE,
    scale_to_canonical=Decimal("1000"),
)

BAR = UnitDefinition(
    unit_id=unit_id("bar"),
    symbol="bar",
    dimension=PRESSURE,
    scale_to_canonical=Decimal("100000"),
)

KELVIN = UnitDefinition(
    unit_id=unit_id("kelvin"),
    symbol="K",
    dimension=TEMPERATURE,
)

CELSIUS = UnitDefinition(
    unit_id=unit_id("degree_celsius"),
    symbol="degC",
    dimension=TEMPERATURE,
    offset_to_canonical=Decimal("273.15"),
)


def test_kilopascal_to_pascal_conversion() -> None:
    value = QuantityValue(Decimal("250"), KILOPASCAL)

    converted = value.convert_to(PASCAL)

    assert converted.magnitude == Decimal("250000")
    assert converted.unit is PASCAL


def test_pressure_round_trip_conversion() -> None:
    original = QuantityValue(Decimal("2.5"), BAR)

    round_trip = original.convert_to(KILOPASCAL).convert_to(BAR)

    assert round_trip.magnitude == original.magnitude


def test_celsius_to_kelvin_conversion() -> None:
    value = QuantityValue(Decimal("25"), CELSIUS)

    converted = value.convert_to(KELVIN)

    assert converted.magnitude == Decimal("298.15")


def test_dimension_mismatch_is_rejected() -> None:
    value = QuantityValue(Decimal("100"), KILOPASCAL)

    with pytest.raises(DimensionMismatchError):
        value.convert_to(KELVIN)


def test_zero_scale_is_rejected() -> None:
    with pytest.raises(InvalidUnitError):
        UnitDefinition(
            unit_id=unit_id("invalid"),
            symbol="bad",
            dimension=PRESSURE,
            scale_to_canonical=Decimal("0"),
        )


def test_zero_quantity_is_valid() -> None:
    value = QuantityValue(Decimal("0"), KILOPASCAL)

    assert value.magnitude == 0


def test_boolean_quantity_is_rejected() -> None:
    with pytest.raises(InvalidQuantityError):
        QuantityValue(True, KILOPASCAL)  # type: ignore[arg-type]


@pytest.mark.parametrize("magnitude", ["NaN", "Infinity", "-Infinity"])
def test_nonfinite_quantity_is_rejected(magnitude: str) -> None:
    with pytest.raises(InvalidQuantityError):
        QuantityValue(Decimal(magnitude), KILOPASCAL)


def test_addition_converts_compatible_units() -> None:
    first = QuantityValue(Decimal("100"), KILOPASCAL)
    second = QuantityValue(Decimal("1"), BAR)

    result = first + second

    assert result.unit is KILOPASCAL
    assert result.magnitude == Decimal("200")


def test_registry_rejects_duplicate_unit_ids() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    with pytest.raises(InvalidUnitError):
        registry.register(PASCAL)


def test_registry_rejects_ambiguous_alias() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL, aliases=("pressure",))
    registry.register(KILOPASCAL)

    with pytest.raises(AmbiguousUnitError):
        registry.add_alias("pressure", KILOPASCAL.unit_id)


def test_quantity_specification_rejects_reversed_bounds() -> None:
    with pytest.raises(InvalidQuantityError):
        QuantitySpecification(
            quantity_id=EngineeringIdentifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            dimension=PRESSURE,
            canonical_unit=PASCAL,
            minimum=QuantityValue(Decimal("200"), KILOPASCAL),
            maximum=QuantityValue(Decimal("100"), KILOPASCAL),
        )
