"""Canonical automotive semantic quantity catalog."""

from dataclasses import dataclass

from standailone.domain.automotive_units import (
    DEGREE,
    DEGREE_CELSIUS,
    GRAM_PER_SECOND,
    KELVIN,
    KILOGRAM_PER_SECOND,
    KILOMETRE_PER_HOUR,
    KILOPASCAL,
    KILOWATT,
    METRE_PER_SECOND,
    NEWTON_METRE_TORQUE,
    ONE,
    PASCAL,
    PERCENT,
    RADIAN,
    RADIAN_PER_SECOND,
    REVOLUTION_PER_MINUTE,
    SECOND,
    VOLT,
    WATT,
)
from standailone.domain.errors import DimensionMismatchError
from standailone.domain.primitives import (
    ANGLE,
    ANGULAR_VELOCITY,
    DIMENSIONLESS,
    MASS_FLOW,
    POWER,
    PRESSURE,
    TEMPERATURE,
    TIME,
    TORQUE,
    VELOCITY,
    VOLTAGE,
    EngineeringIdentifier,
    PhysicalDimension,
)
from standailone.domain.semantic_types import (
    QuantitySemanticStatus,
    TemperatureSemantic,
)
from standailone.domain.units import PressureReference, UnitDefinition


@dataclass(frozen=True, slots=True)
class AutomotiveQuantityDefinition:
    """Immutable semantic definition of an automotive quantity."""

    quantity_id: EngineeringIdentifier
    dimension: PhysicalDimension
    canonical_unit: UnitDefinition
    preferred_display_unit: UnitDefinition
    description: str
    pressure_reference: PressureReference | None = None
    temperature_semantic: TemperatureSemantic | None = None
    semantic_status: QuantitySemanticStatus = QuantitySemanticStatus.COMPLETE

    def __post_init__(self) -> None:
        if self.canonical_unit.dimension != self.dimension:
            raise DimensionMismatchError("Canonical unit does not match quantity dimension.")

        if self.preferred_display_unit.dimension != self.dimension:
            raise DimensionMismatchError("Display unit does not match quantity dimension.")

        if self.pressure_reference is not None and self.dimension != PRESSURE:
            raise DimensionMismatchError(
                "Pressure reference is valid only for pressure quantities."
            )

        if self.temperature_semantic is not None and self.dimension != TEMPERATURE:
            raise DimensionMismatchError(
                "Temperature semantics are valid only for temperature quantities."
            )

        if not self.description.strip():
            raise ValueError("Quantity description must be nonempty.")


def quantity_id(value: str) -> EngineeringIdentifier:
    """Create a stable automotive quantity identifier."""

    return EngineeringIdentifier("quantity", value)


ENGINE_SPEED = AutomotiveQuantityDefinition(
    quantity_id("engine_speed"),
    ANGULAR_VELOCITY,
    RADIAN_PER_SECOND,
    REVOLUTION_PER_MINUTE,
    "Engine crankshaft rotational speed.",
)

MANIFOLD_ABSOLUTE_PRESSURE = AutomotiveQuantityDefinition(
    quantity_id("manifold_absolute_pressure"),
    PRESSURE,
    PASCAL,
    KILOPASCAL,
    "Absolute pressure in the engine intake manifold.",
    pressure_reference=PressureReference.ABSOLUTE,
)

BAROMETRIC_PRESSURE = AutomotiveQuantityDefinition(
    quantity_id("barometric_pressure"),
    PRESSURE,
    PASCAL,
    KILOPASCAL,
    "Absolute ambient barometric pressure.",
    pressure_reference=PressureReference.ABSOLUTE,
)

BOOST_GAUGE_PRESSURE = AutomotiveQuantityDefinition(
    quantity_id("boost_gauge_pressure"),
    PRESSURE,
    PASCAL,
    KILOPASCAL,
    "Intake pressure relative to an identified reference pressure.",
    pressure_reference=PressureReference.GAUGE,
)

FUEL_RAIL_PRESSURE = AutomotiveQuantityDefinition(
    quantity_id("fuel_rail_pressure"),
    PRESSURE,
    PASCAL,
    KILOPASCAL,
    "Fuel rail pressure with platform-specific reference semantics.",
    semantic_status=QuantitySemanticStatus.REQUIRES_REFERENCE,
)

COOLANT_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("coolant_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Engine coolant absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

INTAKE_AIR_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("intake_air_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Intake air absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

CHARGE_AIR_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("charge_air_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Charge air absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

ENGINE_OIL_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("engine_oil_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Engine oil absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

FUEL_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("fuel_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Fuel absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

EXHAUST_GAS_TEMPERATURE = AutomotiveQuantityDefinition(
    quantity_id("exhaust_gas_temperature"),
    TEMPERATURE,
    KELVIN,
    DEGREE_CELSIUS,
    "Exhaust gas absolute temperature.",
    temperature_semantic=TemperatureSemantic.ABSOLUTE,
)

AIR_MASS_FLOW = AutomotiveQuantityDefinition(
    quantity_id("air_mass_flow"),
    MASS_FLOW,
    KILOGRAM_PER_SECOND,
    GRAM_PER_SECOND,
    "Air mass flow rate.",
)

FUEL_MASS_FLOW = AutomotiveQuantityDefinition(
    quantity_id("fuel_mass_flow"),
    MASS_FLOW,
    KILOGRAM_PER_SECOND,
    GRAM_PER_SECOND,
    "Fuel mass flow rate.",
)

LAMBDA = AutomotiveQuantityDefinition(
    quantity_id("lambda"),
    DIMENSIONLESS,
    ONE,
    ONE,
    "Normalized lambda mixture quantity.",
)

EQUIVALENCE_RATIO = AutomotiveQuantityDefinition(
    quantity_id("equivalence_ratio"),
    DIMENSIONLESS,
    ONE,
    ONE,
    "Fuel-air equivalence ratio.",
)

THROTTLE_POSITION = AutomotiveQuantityDefinition(
    quantity_id("throttle_position"),
    DIMENSIONLESS,
    ONE,
    PERCENT,
    "Normalized throttle position.",
)

ACCELERATOR_POSITION = AutomotiveQuantityDefinition(
    quantity_id("accelerator_position"),
    DIMENSIONLESS,
    ONE,
    PERCENT,
    "Normalized accelerator input position.",
)

IGNITION_ADVANCE = AutomotiveQuantityDefinition(
    quantity_id("ignition_advance"),
    ANGLE,
    RADIAN,
    DEGREE,
    "Ignition advance requiring an explicit crank/event reference.",
    semantic_status=QuantitySemanticStatus.REQUIRES_REFERENCE,
)

INJECTOR_PULSE_WIDTH = AutomotiveQuantityDefinition(
    quantity_id("injector_pulse_width"),
    TIME,
    SECOND,
    SECOND,
    "Injector electrical command pulse duration.",
)

VEHICLE_SPEED = AutomotiveQuantityDefinition(
    quantity_id("vehicle_speed"),
    VELOCITY,
    METRE_PER_SECOND,
    KILOMETRE_PER_HOUR,
    "Vehicle translational speed.",
)

BATTERY_VOLTAGE = AutomotiveQuantityDefinition(
    quantity_id("battery_voltage"),
    VOLTAGE,
    VOLT,
    VOLT,
    "Vehicle electrical-system battery voltage.",
)

ENGINE_TORQUE = AutomotiveQuantityDefinition(
    quantity_id("engine_torque"),
    TORQUE,
    NEWTON_METRE_TORQUE,
    NEWTON_METRE_TORQUE,
    "Engine torque semantic quantity.",
)

ENGINE_POWER = AutomotiveQuantityDefinition(
    quantity_id("engine_power"),
    POWER,
    WATT,
    KILOWATT,
    "Engine power semantic quantity.",
)


AUTOMOTIVE_QUANTITY_DEFINITIONS = (
    ENGINE_SPEED,
    MANIFOLD_ABSOLUTE_PRESSURE,
    BAROMETRIC_PRESSURE,
    BOOST_GAUGE_PRESSURE,
    FUEL_RAIL_PRESSURE,
    COOLANT_TEMPERATURE,
    INTAKE_AIR_TEMPERATURE,
    CHARGE_AIR_TEMPERATURE,
    ENGINE_OIL_TEMPERATURE,
    FUEL_TEMPERATURE,
    EXHAUST_GAS_TEMPERATURE,
    AIR_MASS_FLOW,
    FUEL_MASS_FLOW,
    LAMBDA,
    EQUIVALENCE_RATIO,
    THROTTLE_POSITION,
    ACCELERATOR_POSITION,
    IGNITION_ADVANCE,
    INJECTOR_PULSE_WIDTH,
    VEHICLE_SPEED,
    BATTERY_VOLTAGE,
    ENGINE_TORQUE,
    ENGINE_POWER,
)


AUTOMOTIVE_QUANTITIES = {
    definition.quantity_id: definition for definition in AUTOMOTIVE_QUANTITY_DEFINITIONS
}
