$ErrorActionPreference = "Stop"

$Repo = "C:\StandAIlone\repositories\standailone-v2"
$VenvPython = "$Repo\.venv\Scripts\python.exe"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

Set-Location -LiteralPath $Repo

function Write-Utf8NoBomFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [string]$Content
    )

    $Parent = Split-Path -Parent $Path

    if (-not (Test-Path -LiteralPath $Parent)) {
        New-Item -ItemType Directory -Path $Parent -Force | Out-Null
    }

    $Normalized = $Content.TrimEnd() + [Environment]::NewLine

    [System.IO.File]::WriteAllText(
        $Path,
        $Normalized,
        $Utf8NoBom
    )
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host " STANDAILONE V2 - DOMAIN-0002A" -ForegroundColor Cyan
Write-Host " AUTOMOTIVE UNITS AND SEMANTIC QUANTITIES" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    throw "Controlled V2 Python environment was not found."
}

$PythonVersion = & $VenvPython --version

if ($PythonVersion -notmatch "Python 3\.14\.") {
    throw "DOMAIN-0002A requires Python 3.14.x."
}

& $VenvPython -c "import standailone.domain"

if ($LASTEXITCODE -ne 0) {
    throw "DOMAIN-0001 contracts could not be imported."
}

Write-Host "Python runtime: $PythonVersion" -ForegroundColor Green
Write-Host "DOMAIN-0001 prerequisite import: PASS" -ForegroundColor Green


# ============================================================
# semantic_types.py
# ============================================================

$SemanticTypes = @'
"""Automotive semantic qualifiers not represented by physical units."""

from enum import StrEnum


class TemperatureSemantic(StrEnum):
    """Distinguish absolute temperature from temperature difference."""

    ABSOLUTE = "absolute"
    DIFFERENCE = "difference"


class QuantitySemanticStatus(StrEnum):
    """Completeness state of an automotive quantity definition."""

    COMPLETE = "complete"
    REQUIRES_REFERENCE = "requires_reference"
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\semantic_types.py" `
    -Content $SemanticTypes


# ============================================================
# canonical_registry.py
# ============================================================

$CanonicalRegistry = @'
"""Read-only registry interfaces for canonical StandAIlone units."""

from __future__ import annotations

from collections.abc import Iterable
from types import MappingProxyType

from standailone.domain.errors import InvalidUnitError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.units import UnitDefinition, UnitRegistry


class FrozenUnitRegistry:
    """Read-only snapshot of a validated mutable UnitRegistry."""

    __slots__ = ("_aliases", "_units")

    def __init__(
        self,
        units: dict[EngineeringIdentifier, UnitDefinition],
        aliases: dict[str, EngineeringIdentifier],
    ) -> None:
        self._units = MappingProxyType(dict(units))
        self._aliases = MappingProxyType(dict(aliases))

    @classmethod
    def from_registry(cls, registry: UnitRegistry) -> FrozenUnitRegistry:
        """Create a read-only registry from the public snapshot contract."""

        snapshot = registry.snapshot()

        return cls(
            units={
                unit.unit_id: unit
                for unit in snapshot.units
            },
            aliases=dict(snapshot.aliases),
        )

    def get(self, unit_id: EngineeringIdentifier) -> UnitDefinition:
        """Retrieve a unit using stable identity."""

        try:
            return self._units[unit_id]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit ID: {unit_id}") from error

    def resolve(self, alias: str) -> UnitDefinition:
        """Resolve an explicitly registered unit alias."""

        try:
            unit_id = self._aliases[alias]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit alias: {alias!r}") from error

        return self.get(unit_id)

    def contains(self, unit_id: EngineeringIdentifier) -> bool:
        """Return whether the given stable unit ID is registered."""

        return unit_id in self._units

    def units(self) -> tuple[UnitDefinition, ...]:
        """Return a deterministic immutable collection of registered units."""

        return tuple(
            self._units[key]
            for key in sorted(
                self._units,
                key=lambda item: (item.namespace, item.value),
            )
        )

    def ids(self) -> tuple[EngineeringIdentifier, ...]:
        """Return registered unit IDs in deterministic order."""

        return tuple(unit.unit_id for unit in self.units())

    def __contains__(self, unit_id: object) -> bool:
        return unit_id in self._units

    def __iter__(self) -> Iterable[UnitDefinition]:
        return iter(self.units())

    def __len__(self) -> int:
        return len(self._units)
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\canonical_registry.py" `
    -Content $CanonicalRegistry


# ============================================================
# automotive_units.py
# ============================================================

$AutomotiveUnits = @'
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
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\automotive_units.py" `
    -Content $AutomotiveUnits


# ============================================================
# automotive_quantities.py
# ============================================================

$AutomotiveQuantities = @'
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
            raise DimensionMismatchError(
                "Canonical unit does not match quantity dimension."
            )

        if self.preferred_display_unit.dimension != self.dimension:
            raise DimensionMismatchError(
                "Display unit does not match quantity dimension."
            )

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
    definition.quantity_id: definition
    for definition in AUTOMOTIVE_QUANTITY_DEFINITIONS
}
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\automotive_quantities.py" `
    -Content $AutomotiveQuantities


# ============================================================
# Tests: deterministic registry snapshots
# ============================================================

$SnapshotTests = @"
"""Tests for deterministic immutable UnitRegistry snapshots."""

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from standailone.domain import (
    PRESSURE,
    EngineeringIdentifier,
    UnitDefinition,
    UnitRegistry,
)

PASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "pascal"),
    symbol="Pa",
    dimension=PRESSURE,
)

KILOPASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "kilopascal"),
    symbol="kPa",
    dimension=PRESSURE,
    scale_to_canonical=Decimal("1000"),
)


def test_equivalent_registries_produce_identical_snapshots() -> None:
    first = UnitRegistry()
    first.register(KILOPASCAL, aliases=("kPa", "kilopascal"))
    first.register(PASCAL, aliases=("Pa", "pascal"))

    second = UnitRegistry()
    second.register(PASCAL, aliases=("pascal", "Pa"))
    second.register(KILOPASCAL, aliases=("kilopascal", "kPa"))

    assert first.snapshot() == second.snapshot()


def test_snapshot_orders_units_by_stable_identifier() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)
    registry.register(KILOPASCAL)

    snapshot = registry.snapshot()

    assert tuple(unit.unit_id for unit in snapshot.units) == (
        KILOPASCAL.unit_id,
        PASCAL.unit_id,
    )


def test_snapshot_orders_aliases_deterministically() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL, aliases=("pascal", "Pa"))

    snapshot = registry.snapshot()

    assert snapshot.aliases == (
        ("Pa", PASCAL.unit_id),
        ("pascal", PASCAL.unit_id),
    )


def test_snapshot_does_not_change_after_registry_mutation() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    registry.register(KILOPASCAL)

    assert tuple(unit.unit_id for unit in snapshot.units) == (
        PASCAL.unit_id,
    )


def test_snapshot_collections_are_immutable_tuples() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    assert isinstance(snapshot.units, tuple)
    assert isinstance(snapshot.aliases, tuple)


def test_snapshot_dataclass_is_frozen() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    with pytest.raises(FrozenInstanceError):
        snapshot.units = ()  # type: ignore[misc]
"@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_unit_registry_snapshot.py" `
    -Content $SnapshotTests


# ============================================================
# Tests: volume units
# ============================================================

$VolumeTests = @"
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
"@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_volume_units.py" `
    -Content $VolumeTests


# ============================================================
# Tests: canonical registry
# ============================================================

$RegistryTests = @'
"""Tests for the read-only canonical automotive unit registry."""

import pytest

from standailone.domain.automotive_units import (
    AUTOMOTIVE_UNITS,
    KILOPASCAL,
    PASCAL,
)
from standailone.domain.errors import InvalidUnitError
from standailone.domain.primitives import EngineeringIdentifier


def test_registry_contains_known_unit() -> None:
    assert AUTOMOTIVE_UNITS.contains(PASCAL.unit_id)


def test_registry_returns_known_unit() -> None:
    assert AUTOMOTIVE_UNITS.get(KILOPASCAL.unit_id) is KILOPASCAL


def test_registry_rejects_unknown_unit() -> None:
    with pytest.raises(InvalidUnitError):
        AUTOMOTIVE_UNITS.get(
            EngineeringIdentifier("unit", "does_not_exist")
        )


def test_registry_iteration_is_deterministic() -> None:
    first = tuple(unit.unit_id for unit in AUTOMOTIVE_UNITS)
    second = tuple(unit.unit_id for unit in AUTOMOTIVE_UNITS)

    assert first == second


def test_registry_ids_are_unique() -> None:
    ids = AUTOMOTIVE_UNITS.ids()

    assert len(ids) == len(set(ids))
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_canonical_registry.py" `
    -Content $RegistryTests


# ============================================================
# Tests: automotive units
# ============================================================

$AutomotiveUnitTests = @'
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
    assert QuantityValue(Decimal("1"), KILOPASCAL).convert_to(
        PASCAL
    ).magnitude == Decimal("1000")

    assert QuantityValue(Decimal("100"), KILOPASCAL).convert_to(
        BAR
    ).magnitude == Decimal("1")


def test_time_conversion() -> None:
    assert QuantityValue(Decimal("1000"), MILLISECOND).convert_to(
        SECOND
    ).magnitude == Decimal("1")


def test_mass_conversion() -> None:
    assert QuantityValue(Decimal("1000"), GRAM).convert_to(
        KILOGRAM
    ).magnitude == Decimal("1")


def test_mass_flow_conversion() -> None:
    assert QuantityValue(Decimal("1000"), GRAM_PER_SECOND).convert_to(
        KILOGRAM_PER_SECOND
    ).magnitude == Decimal("1")


def test_absolute_celsius_to_kelvin() -> None:
    assert QuantityValue(Decimal("0"), DEGREE_CELSIUS).convert_to(
        KELVIN
    ).magnitude == Decimal("273.15")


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
    assert QuantityValue(Decimal("1"), KILOWATT).convert_to(
        WATT
    ).magnitude == Decimal("1000")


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
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_automotive_units.py" `
    -Content $AutomotiveUnitTests


# ============================================================
# Tests: automotive quantities
# ============================================================

$QuantityTests = @'
"""Tests for automotive semantic quantity definitions."""

from standailone.domain.automotive_quantities import (
    ACCELERATOR_POSITION,
    AIR_MASS_FLOW,
    AUTOMOTIVE_QUANTITIES,
    BOOST_GAUGE_PRESSURE,
    ENGINE_SPEED,
    EQUIVALENCE_RATIO,
    FUEL_MASS_FLOW,
    FUEL_RAIL_PRESSURE,
    LAMBDA,
    MANIFOLD_ABSOLUTE_PRESSURE,
    THROTTLE_POSITION,
)
from standailone.domain.semantic_types import QuantitySemanticStatus
from standailone.domain.units import PressureReference


def test_quantity_ids_are_unique() -> None:
    definitions = tuple(AUTOMOTIVE_QUANTITIES.values())
    ids = tuple(item.quantity_id for item in definitions)

    assert len(ids) == len(set(ids))


def test_engine_speed_uses_rpm_for_display() -> None:
    assert ENGINE_SPEED.preferred_display_unit.symbol == "rpm"


def test_map_is_absolute_pressure() -> None:
    assert (
        MANIFOLD_ABSOLUTE_PRESSURE.pressure_reference
        is PressureReference.ABSOLUTE
    )


def test_boost_is_gauge_pressure() -> None:
    assert BOOST_GAUGE_PRESSURE.pressure_reference is PressureReference.GAUGE


def test_fuel_rail_pressure_requires_reference_definition() -> None:
    assert (
        FUEL_RAIL_PRESSURE.semantic_status
        is QuantitySemanticStatus.REQUIRES_REFERENCE
    )


def test_lambda_and_equivalence_ratio_are_semantically_distinct() -> None:
    assert LAMBDA.quantity_id != EQUIVALENCE_RATIO.quantity_id


def test_throttle_and_accelerator_are_semantically_distinct() -> None:
    assert THROTTLE_POSITION.quantity_id != ACCELERATOR_POSITION.quantity_id


def test_air_and_fuel_mass_flow_are_semantically_distinct() -> None:
    assert AIR_MASS_FLOW.quantity_id != FUEL_MASS_FLOW.quantity_id
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_automotive_quantities.py" `
    -Content $QuantityTests


# ============================================================
# Tests: temperature semantics
# ============================================================

$TemperatureTests = @'
"""Tests for absolute and differential temperature semantics."""

from standailone.domain.automotive_quantities import (
    COOLANT_TEMPERATURE,
    INTAKE_AIR_TEMPERATURE,
)
from standailone.domain.automotive_units import (
    DEGREE_CELSIUS,
    DELTA_DEGREE_CELSIUS,
)
from standailone.domain.semantic_types import TemperatureSemantic


def test_coolant_temperature_is_absolute() -> None:
    assert (
        COOLANT_TEMPERATURE.temperature_semantic
        is TemperatureSemantic.ABSOLUTE
    )


def test_intake_air_temperature_is_absolute() -> None:
    assert (
        INTAKE_AIR_TEMPERATURE.temperature_semantic
        is TemperatureSemantic.ABSOLUTE
    )


def test_absolute_and_delta_celsius_are_distinct_units() -> None:
    assert DEGREE_CELSIUS.unit_id != DELTA_DEGREE_CELSIUS.unit_id
    assert DEGREE_CELSIUS.offset_to_canonical != (
        DELTA_DEGREE_CELSIUS.offset_to_canonical
    )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_temperature_semantics.py" `
    -Content $TemperatureTests


# ============================================================
# ADR-0004
# ====================

$ADR = @'
# ADR-0004: Automotive Unit and Semantic Quantity Catalog

## Status

Proposed

## Context

DOMAIN-0001 established the canonical engineering contracts for
dimensions, units, quantities, provenance, validity, evidence, and
results.

Future StandAIlone subsystems require a controlled automotive
vocabulary built on those contracts.

Physical dimensional compatibility alone is insufficient to define
automotive semantic equivalence.

## Decision

StandAIlone V2 adopts a controlled automotive unit registry and
semantic quantity catalog.

Canonical unit definitions have stable EngineeringIdentifier values.

Runtime consumers receive a frozen registry snapshot rather than
unrestricted mutation access to the underlying registry builder.

## Unit Identity

Unit symbols are presentation attributes and are not stable identity.

Stable unit IDs use the namespace:

unit:<name>

## Quantity Identity

Automotive semantic quantities use:

quantity:<name>

Two quantities may share a physical dimension and unit while remaining
semantically distinct.

## Pressure Reference

Pressure unit identity does not encode pressure reference.

ABSOLUTE, GAUGE, and DIFFERENTIAL remain semantic reference states.

Gauge-to-absolute conversion requires a reference pressure and is an
engineering transformation rather than ordinary unit conversion.

## Temperature

Absolute temperature uses affine unit conversion.

Temperature difference must not apply an absolute temperature offset.

degree_celsius and delta_degree_celsius therefore remain distinct unit
definitions.

## Angular Conversion

Degree and revolution-per-minute conversion depend on pi.

DOMAIN-0002 uses a documented high-precision Decimal approximation of
pi and validates conversion behavior to declared tolerances.

This does not assert that the decimal representation of pi is exact.

## Torque and Energy

Torque and energy remain semantically and dimensionally distinct under
the StandAIlone DOMAIN-0001 angle-aware physical dimension system.

They are not ordinarily convertible.

## Deferred Work

This ADR does not define:

- crank-angle event references
- BTDC / ATDC semantics
- fuel stoichiometric references
- ECU signal catalogs
- sensor transfer functions
- calibration maps
- vehicle or engine definitions
- simulation models

## Consequences

Positive:

- deterministic automotive vocabulary
- controlled unit meanings
- explicit pressure semantics
- safer temperature handling
- deterministic registry access
- semantic distinctions independent of units

Costs:

- stricter boundary validation
- additional semantic metadata
- platform-specific quantities require explicit extension

## Governing Rule

Unit compatibility never implies semantic quantity equivalence.
'@

Write-Utf8NoBomFile `
    -Path "$Repo\docs\adr\ADR-0004-automotive-unit-and-quantity-catalog.md" `
    -Content $ADR


# ============================================================
# Build Book
# ============================================================

$BuildBook = @'
# DOMAIN-0002: Automotive Units and Semantic Quantities

## Status

DOMAIN-0002A implementation candidate.

## Prerequisite

DOMAIN-0001 canonical engineering primitives.

COMMIT-0003:

985bb2029e1e6e35898665dbf5c11589fe44d235

## Objective

Establish the initial controlled automotive unit registry and semantic
quantity catalog shared by StandAIlone V2 engineering subsystems.

## DOMAIN-0002A Scope

Implemented:

- read-only canonical unit registry
- dimensionless quantity units
- time units
- length units
- mass units
- mass-flow units
- pressure units
- absolute and differential temperature units
- angular units
- angular velocity units
- vehicle-speed units
- force
- torque
- energy
- power
- voltage
- current
- initial automotive quantity catalog
- pressure-reference semantics
- temperature semantics
- semantic completeness state

## Critical Semantic Rules

A physical unit does not define automotive semantic identity.

Examples:

manifold_absolute_pressure != boost_gauge_pressure

lambda != equivalence_ratio

throttle_position != accelerator_position

air_mass_flow != fuel_mass_flow

torque != energy

## Pressure

Pressure references remain explicit:

- ABSOLUTE
- GAUGE
- DIFFERENTIAL

Gauge-to-absolute conversion is not an ordinary unit conversion.

## Temperature

Absolute and differential temperature semantics remain distinct.

degree_celsius uses an affine offset.

delta_degree_celsius does not use the absolute-temperature offset.

## Pi-Based Conversions

Degree and RPM conversions use a documented high-precision Decimal pi
approximation.

Tests validate results to specified tolerances.

## Deferred

- crankshaft and camshaft angle references
- BTDC / ATDC event semantics
- fuel reference definitions
- AFR definitions
- ECU signal definitions
- hardware sensor definitions
- calibration maps
- simulation

## Verification Gate

DOMAIN-0002A passes only when:

1. generated Python compiles
2. canonical unit IDs are unique
3. automotive quantity IDs are unique
4. exact decimal conversions pass
5. pi-based conversions pass tolerance tests
6. torque cannot convert to energy
7. absolute and delta temperature behavior is distinct
8. pressure references are explicit
9. semantic quantity distinctions are tested
10. pytest passes
11. Ruff lint passes
12. Ruff formatting passes
13. generated files are UTF-8 without BOM
14. transient development artifacts remain excluded from Git

## Control Loop

Define
-> Generate
-> Format
-> Compile
-> Test
-> Lint
-> Verify Encoding
-> Inspect Git
-> Commit
'@

Write-Utf8NoBomFile `
    -Path "$Repo\docs\build-book\DOMAIN-0002-automotive-units-and-quantities.md" `
    -Content $BuildBook


# ============================================================
# Format generated Python
# ============================================================

Write-Host ""
Write-Host "Formatting DOMAIN-0002A Python..." -ForegroundColor Yellow

$GeneratedPythonFiles = @(
    "$Repo\src\standailone\domain\semantic_types.py",
    "$Repo\src\standailone\domain\canonical_registry.py",
    "$Repo\src\standailone\domain\automotive_units.py",
    "$Repo\src\standailone\domain\automotive_quantities.py",
    "$Repo\tests\unit\domain\test_unit_registry_snapshot.py",
    "$Repo\tests\unit\domain\test_canonical_registry.py",
    "$Repo\tests\unit\domain\test_automotive_units.py",
    "$Repo\tests\unit\domain\test_automotive_quantities.py",
    "$Repo\tests\unit\domain\test_temperature_semantics.py"
)

& $VenvPython -m ruff format @GeneratedPythonFiles

if ($LASTEXITCODE -ne 0) {
    throw "Ruff formatting failed."
}

Write-Host "Ruff formatting: PASS" -ForegroundColor Green


# ============================================================
# Compile
# ============================================================

Write-Host ""
Write-Host "Compiling DOMAIN-0002A Python..." -ForegroundColor Yellow

& $VenvPython -m compileall -q "$Repo\src\standailone\domain"

if ($LASTEXITCODE -ne 0) {
    throw "Python compile validation failed."
}

Write-Host "Python compilation: PASS" -ForegroundColor Green


# ============================================================
# File / BOM verification
# ============================================================

$RequiredFiles = @(
    "$Repo\src\standailone\domain\semantic_types.py",
    "$Repo\src\standailone\domain\canonical_registry.py",
    "$Repo\src\standailone\domain\automotive_units.py",
    "$Repo\src\standailone\domain\automotive_quantities.py",
    "$Repo\tests\unit\domain\test_unit_registry_snapshot.py",
    "$Repo\tests\unit\domain\test_canonical_registry.py",
    "$Repo\tests\unit\domain\test_automotive_units.py",
    "$Repo\tests\unit\domain\test_automotive_quantities.py",
    "$Repo\tests\unit\domain\test_temperature_semantics.py",
    "$Repo\docs\adr\ADR-0004-automotive-unit-and-quantity-catalog.md",
    "$Repo\docs\build-book\DOMAIN-0002-automotive-units-and-quantities.md"
)

$Missing = @(
    $RequiredFiles | Where-Object {
        -not (Test-Path -LiteralPath $_ -PathType Leaf)
    }
)

$BomFailures = @()

foreach ($File in $RequiredFiles) {
    $Bytes = [System.IO.File]::ReadAllBytes($File)

    $HasBom = (
        $Bytes.Length -ge 3 -and
        $Bytes[0] -eq 0xEF -and
        $Bytes[1] -eq 0xBB -and
        $Bytes[2] -eq 0xBF
    )

    if ($HasBom) {
        $BomFailures += $File
    }
}

Write-Host ""
Write-Host "Required files: $($RequiredFiles.Count)"
Write-Host "Missing files:  $($Missing.Count)"
Write-Host "BOM failures:   $($BomFailures.Count)"

if ($Missing.Count -ne 0 -or $BomFailures.Count -ne 0) {
    throw "DOMAIN-0002A file verification failed."
}

Write-Host ""
Write-Host "DOMAIN-0002A FILE GENERATION: PASS" -ForegroundColor Green

Write-Host ""
Write-Host "Git status:" -ForegroundColor Cyan
git status --short