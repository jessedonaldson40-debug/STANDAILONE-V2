"""Tests for canonical volume dimensions and units."""

from decimal import Decimal

import pytest

from standailone.domain import (
    ENERGY,
    LENGTH,
    PRESSURE,
    TORQUE,
    VOLUME,
    DimensionMismatchError,
    QuantityValue,
)
from standailone.domain.automotive_units import (
    CUBIC_CENTIMETRE,
    CUBIC_METRE,
    LITRE,
    PASCAL,
)


def test_volume_is_length_cubed() -> None:
    assert VOLUME == LENGTH**3


def test_volume_units_have_volume_dimension() -> None:
    assert CUBIC_METRE.dimension == VOLUME
    assert LITRE.dimension == VOLUME
    assert CUBIC_CENTIMETRE.dimension == VOLUME


def test_one_litre_equals_point_zero_zero_one_cubic_metre() -> None:
    result = QuantityValue(Decimal("1"), LITRE).convert_to(CUBIC_METRE)
    assert result.magnitude == Decimal("0.001")


def test_one_thousand_litres_equals_one_cubic_metre() -> None:
    result = QuantityValue(Decimal("1000"), LITRE).convert_to(CUBIC_METRE)
    assert result.magnitude == Decimal("1")


def test_one_cubic_centimetre_equals_one_millionth_cubic_metre() -> None:
    result = QuantityValue(Decimal("1"), CUBIC_CENTIMETRE).convert_to(CUBIC_METRE)
    assert result.magnitude == Decimal("0.000001")


def test_one_thousand_cubic_centimetres_equals_one_litre() -> None:
    result = QuantityValue(Decimal("1000"), CUBIC_CENTIMETRE).convert_to(LITRE)
    assert result.magnitude == Decimal("1")


@pytest.mark.parametrize(
    "incompatible_dimension",
    [LENGTH, PRESSURE, TORQUE, ENERGY],
)
def test_volume_is_distinct_from_other_dimensions(
    incompatible_dimension,
) -> None:
    assert VOLUME != incompatible_dimension


def test_volume_cannot_convert_to_pressure() -> None:
    with pytest.raises(DimensionMismatchError):
        QuantityValue(Decimal("1"), LITRE).convert_to(PASCAL)
