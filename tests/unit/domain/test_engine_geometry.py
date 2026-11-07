"""Tests for validated engine geometry."""

from decimal import Decimal

import pytest

from standailone.domain.automotive_units import KILOPASCAL, MILLIMETRE, ONE
from standailone.domain.configuration import ConfigurationFact
from standailone.domain.engine_geometry import EngineGeometry, InvalidEngineGeometryError
from standailone.domain.primitives import ProvenanceKind
from standailone.domain.quantities import QuantityValue


def fact(value):
    return ConfigurationFact(value, ProvenanceKind.MANUFACTURER_PROVIDED)


def valid_geometry() -> EngineGeometry:
    return EngineGeometry(
        cylinder_count=fact(4),
        bore=fact(QuantityValue(Decimal("86"), MILLIMETRE)),
        stroke=fact(QuantityValue(Decimal("86"), MILLIMETRE)),
        geometric_compression_ratio=fact(QuantityValue(Decimal("10.5"), ONE)),
    )


def test_valid_geometry_is_accepted() -> None:
    assert valid_geometry().cylinder_count.value == 4


@pytest.mark.parametrize("count", [0, -1, True, False, 4.0])
def test_invalid_cylinder_count_is_rejected(count) -> None:
    with pytest.raises(InvalidEngineGeometryError):
        EngineGeometry(
            fact(count),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal("10.5"), ONE)),
        )


@pytest.mark.parametrize("value", ["0", "-1"])
def test_nonpositive_bore_is_rejected(value: str) -> None:
    with pytest.raises(InvalidEngineGeometryError):
        EngineGeometry(
            fact(4),
            fact(QuantityValue(Decimal(value), MILLIMETRE)),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal("10.5"), ONE)),
        )


def test_pressure_cannot_be_bore() -> None:
    with pytest.raises(InvalidEngineGeometryError):
        EngineGeometry(
            fact(4),
            fact(QuantityValue(Decimal("86"), KILOPASCAL)),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal("10.5"), ONE)),
        )


@pytest.mark.parametrize("value", ["1", "0.9"])
def test_invalid_geometric_compression_ratio_is_rejected(value: str) -> None:
    with pytest.raises(InvalidEngineGeometryError):
        EngineGeometry(
            fact(4),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal("86"), MILLIMETRE)),
            fact(QuantityValue(Decimal(value), ONE)),
        )
