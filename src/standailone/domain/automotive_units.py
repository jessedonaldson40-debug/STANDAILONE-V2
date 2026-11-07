"""Canonical automotive unit definitions for StandAIlone V2."""

from decimal import Decimal

from standailone.domain.canonical_registry import FrozenUnitRegistry
from standailone.domain.primitives import (
    ANGLE,
    ANGULAR_VELOCITY,
    DIMENSIONLESS,
    ELECTRIC_CURRENT,
    ENERGY,
    FORCE,
    LENGTH,
    MASS,
    MASS_FLOW,
    POWER,
    PRESSURE,
    TEMPERATURE,
    TIME,
    TORQUE,
    VELOCITY,
    VOLTAGE,
    VOLUME,
    EngineeringIdentifier,
)
from standailone.domain.units import UnitDefinition, UnitRegistry


def unit_id(value: str) -> EngineeringIdentifier:
    """Create a stable canonical unit identifier."""

    return EngineeringIdentifier("unit", value)


PI = Decimal("3.1415926535897932384626433832795028841971693993751")


ONE = UnitDefinition(
    unit_id=unit_id("one"),
    symbol="1",
    dimension=DIMENSIONLESS,
)

PERCENT = UnitDefinition(
    unit_id=unit_id("percent"),
    symbol="%",
    dimension=DIMENSIONLESS,
    scale_to_canonical=Decimal("0.01"),
)

SECOND = UnitDefinition(
    unit_id=unit_id("second"),
    symbol="s",
    dimension=TIME,
)

MILLISECOND = UnitDefinition(
    unit_id=unit_id("millisecond"),
    symbol="ms",
    dimension=TIME,
    scale_to_canonical=Decimal("0.001"),
)

MICROSECOND = UnitDefinition(
    unit_id=unit_id("microsecond"),
    symbol="us",
    dimension=TIME,
    scale_to_canonical=Decimal("0.000001"),
)

METRE = UnitDefinition(
    unit_id=unit_id("metre"),
    symbol="m",
    dimension=LENGTH,
)

MILLIMETRE = UnitDefinition(
    unit_id=unit_id("millimetre"),
    symbol="mm",
    dimension=LENGTH,
    scale_to_canonical=Decimal("0.001"),
)

CUBIC_METRE = UnitDefinition(
    unit_id=unit_id("cubic_metre"),
    symbol="m^3",
    dimension=VOLUME,
)

LITRE = UnitDefinition(
    unit_id=unit_id("litre"),
    symbol="L",
    dimension=VOLUME,
    scale_to_canonical=Decimal("0.001"),
)

CUBIC_CENTIMETRE = UnitDefinition(
    unit_id=unit_id("cubic_centimetre"),
    symbol="cm^3",
    dimension=VOLUME,
    scale_to_canonical=Decimal("0.000001"),
)

KILOGRAM = UnitDefinition(
    unit_id=unit_id("kilogram"),
    symbol="kg",
    dimension=MASS,
)

GRAM = UnitDefinition(
    unit_id=unit_id("gram"),
    symbol="g",
    dimension=MASS,
    scale_to_canonical=Decimal("0.001"),
)

KILOGRAM_PER_SECOND = UnitDefinition(
    unit_id=unit_id("kilogram_per_second"),
    symbol="kg/s",
    dimension=MASS_FLOW,
)

GRAM_PER_SECOND = UnitDefinition(
    unit_id=unit_id("gram_per_second"),
    symbol="g/s",
    dimension=MASS_FLOW,
    scale_to_canonical=Decimal("0.001"),
)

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

DEGREE_CELSIUS = UnitDefinition(
    unit_id=unit_id("degree_celsius"),
    symbol="degC",
    dimension=TEMPERATURE,
    scale_to_canonical=Decimal("1"),
    offset_to_canonical=Decimal("273.15"),
)

DELTA_DEGREE_CELSIUS = UnitDefinition(
    unit_id=unit_id("delta_degree_celsius"),
    symbol="delta_degC",
    dimension=TEMPERATURE,
    scale_to_canonical=Decimal("1"),
    offset_to_canonical=Decimal("0"),
)

RADIAN = UnitDefinition(
    unit_id=unit_id("radian"),
    symbol="rad",
    dimension=ANGLE,
)

DEGREE = UnitDefinition(
    unit_id=unit_id("degree"),
    symbol="deg",
    dimension=ANGLE,
    scale_to_canonical=PI / Decimal("180"),
)

RADIAN_PER_SECOND = UnitDefinition(
    unit_id=unit_id("radian_per_second"),
    symbol="rad/s",
    dimension=ANGULAR_VELOCITY,
)

REVOLUTION_PER_MINUTE = UnitDefinition(
    unit_id=unit_id("revolution_per_minute"),
    symbol="rpm",
    dimension=ANGULAR_VELOCITY,
    scale_to_canonical=(Decimal("2") * PI) / Decimal("60"),
)

METRE_PER_SECOND = UnitDefinition(
    unit_id=unit_id("metre_per_second"),
    symbol="m/s",
    dimension=VELOCITY,
)

KILOMETRE_PER_HOUR = UnitDefinition(
    unit_id=unit_id("kilometre_per_hour"),
    symbol="km/h",
    dimension=VELOCITY,
    scale_to_canonical=Decimal("1000") / Decimal("3600"),
)

NEWTON = UnitDefinition(
    unit_id=unit_id("newton"),
    symbol="N",
    dimension=FORCE,
)

NEWTON_METRE_TORQUE = UnitDefinition(
    unit_id=unit_id("newton_metre_torque"),
    symbol="N*m",
    dimension=TORQUE,
)

JOULE = UnitDefinition(
    unit_id=unit_id("joule"),
    symbol="J",
    dimension=ENERGY,
)

WATT = UnitDefinition(
    unit_id=unit_id("watt"),
    symbol="W",
    dimension=POWER,
)

KILOWATT = UnitDefinition(
    unit_id=unit_id("kilowatt"),
    symbol="kW",
    dimension=POWER,
    scale_to_canonical=Decimal("1000"),
)

VOLT = UnitDefinition(
    unit_id=unit_id("volt"),
    symbol="V",
    dimension=VOLTAGE,
)

AMPERE = UnitDefinition(
    unit_id=unit_id("ampere"),
    symbol="A",
    dimension=ELECTRIC_CURRENT,
)


AUTOMOTIVE_UNIT_DEFINITIONS = (
    ONE,
    PERCENT,
    SECOND,
    MILLISECOND,
    MICROSECOND,
    METRE,
    MILLIMETRE,
    CUBIC_METRE,
    LITRE,
    CUBIC_CENTIMETRE,
    KILOGRAM,
    GRAM,
    KILOGRAM_PER_SECOND,
    GRAM_PER_SECOND,
    PASCAL,
    KILOPASCAL,
    BAR,
    KELVIN,
    DEGREE_CELSIUS,
    DELTA_DEGREE_CELSIUS,
    RADIAN,
    DEGREE,
    RADIAN_PER_SECOND,
    REVOLUTION_PER_MINUTE,
    METRE_PER_SECOND,
    KILOMETRE_PER_HOUR,
    NEWTON,
    NEWTON_METRE_TORQUE,
    JOULE,
    WATT,
    KILOWATT,
    VOLT,
    AMPERE,
)


def build_automotive_unit_registry() -> FrozenUnitRegistry:
    """Build and freeze the canonical automotive unit registry."""

    mutable = UnitRegistry()

    for unit in AUTOMOTIVE_UNIT_DEFINITIONS:
        mutable.register(unit)

    return FrozenUnitRegistry.from_registry(mutable)


AUTOMOTIVE_UNITS = build_automotive_unit_registry()
