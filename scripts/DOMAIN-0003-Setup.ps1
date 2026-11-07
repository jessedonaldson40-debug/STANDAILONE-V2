$ErrorActionPreference = "Stop"

$Repo = "C:\StandAIlone\repositories\standailone-v2"
$Python = "$Repo\.venv\Scripts\python.exe"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

Set-Location -LiteralPath $Repo

function Write-Utf8NoBomFile {
    param([string]$Path, [string]$Content)
    $Parent = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $Parent)) {
        New-Item -ItemType Directory -Path $Parent -Force | Out-Null
    }
    [System.IO.File]::WriteAllText($Path, $Content.TrimEnd() + "`n", $Utf8NoBom)
}

function Assert-NoBom {
    param([string]$Path)
    $Bytes = [System.IO.File]::ReadAllBytes($Path)
    $HasBom = $Bytes.Length -ge 3 -and $Bytes[0] -eq 0xEF -and $Bytes[1] -eq 0xBB -and $Bytes[2] -eq 0xBF
    if ($HasBom) { throw "UTF-8 BOM detected: $Path" }
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host " STANDAILONE V2 - DOMAIN-0003A" -ForegroundColor Cyan
Write-Host " GOVERNED ENGINE AND VEHICLE CONFIGURATION" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Controlled V2 Python environment was not found."
}

$Version = & $Python --version
if ($Version -notmatch "Python 3\.14\.") {
    throw "DOMAIN-0003A requires Python 3.14.x. Found: $Version"
}

& $Python -c "from standailone.domain import VOLUME, UnitRegistrySnapshot; from standailone.domain.evidence import EvidenceReference"
if ($LASTEXITCODE -ne 0) { throw "DOMAIN-0002B prerequisite imports failed." }

# ============================================================
# configuration.py
# ============================================================
$Configuration = @'
"""Governed configuration facts with provenance and evidence."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.domain.errors import DomainError
from standailone.domain.evidence import EvidenceReference
from standailone.domain.primitives import ProvenanceKind


class InvalidConfigurationFactError(DomainError):
    """Raised when a governed configuration fact violates invariants."""


@dataclass(frozen=True, slots=True)
class ConfigurationFact[T]:
    """Immutable configuration assertion with provenance and evidence."""

    value: T
    provenance: ProvenanceKind
    evidence: tuple[EvidenceReference, ...] = ()

    def __post_init__(self) -> None:
        if self.provenance is ProvenanceKind.VERIFIED and not self.evidence:
            raise InvalidConfigurationFactError(
                "Verified configuration facts require evidence."
            )

        evidence_ids = tuple(item.evidence_id for item in self.evidence)
        if len(evidence_ids) != len(set(evidence_ids)):
            raise InvalidConfigurationFactError(
                "Configuration fact contains duplicate evidence identifiers."
            )
'@
Write-Utf8NoBomFile "$Repo\src\standailone\domain\configuration.py" $Configuration

# ============================================================
# engine_types.py
# ============================================================
$EngineTypes = @'
"""Engine and vehicle configuration semantic enumerations."""

from enum import StrEnum


class EngineCycle(StrEnum):
    FOUR_STROKE = "four_stroke"
    TWO_STROKE = "two_stroke"


class IgnitionType(StrEnum):
    SPARK_IGNITION = "spark_ignition"
    COMPRESSION_IGNITION = "compression_ignition"


class CylinderArrangement(StrEnum):
    INLINE = "inline"
    V = "v"
    FLAT = "flat"


class InductionType(StrEnum):
    NATURALLY_ASPIRATED = "naturally_aspirated"
    TURBOCHARGED = "turbocharged"
    SUPERCHARGED = "supercharged"


class ChargeCoolingType(StrEnum):
    NONE = "none"
    AIR_TO_AIR = "air_to_air"
    AIR_TO_LIQUID = "air_to_liquid"


class FuelInjectionType(StrEnum):
    PORT = "port"
    DIRECT = "direct"
    DUAL = "dual"


class LimitKind(StrEnum):
    MECHANICAL = "mechanical"
    CALIBRATION = "calibration"
    CONTINUOUS = "continuous"
    MODEL_VALIDITY = "model_validity"


class LimitDirection(StrEnum):
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
'@
Write-Utf8NoBomFile "$Repo\src\standailone\domain\engine_types.py" $EngineTypes

# ============================================================
# engine_geometry.py
# ============================================================
$EngineGeometry = @'
"""Validated immutable engine geometry contracts."""

from dataclasses import dataclass

from standailone.domain.configuration import ConfigurationFact
from standailone.domain.errors import DomainError
from standailone.domain.primitives import DIMENSIONLESS, LENGTH
from standailone.domain.quantities import QuantityValue


class InvalidEngineGeometryError(DomainError):
    """Raised when engine geometry violates structural invariants."""


def _require_positive_length(name: str, fact: ConfigurationFact[QuantityValue]) -> None:
    if fact.value.dimension != LENGTH:
        raise InvalidEngineGeometryError(f"{name} must have LENGTH dimension.")
    if fact.value.canonical_magnitude() <= 0:
        raise InvalidEngineGeometryError(f"{name} must be positive.")


@dataclass(frozen=True, slots=True)
class EngineGeometry:
    cylinder_count: ConfigurationFact[int]
    bore: ConfigurationFact[QuantityValue]
    stroke: ConfigurationFact[QuantityValue]
    geometric_compression_ratio: ConfigurationFact[QuantityValue]

    def __post_init__(self) -> None:
        count = self.cylinder_count.value
        if isinstance(count, bool) or not isinstance(count, int):
            raise InvalidEngineGeometryError("Cylinder count must be an integer.")
        if count < 1:
            raise InvalidEngineGeometryError("Cylinder count must be at least one.")

        _require_positive_length("Bore", self.bore)
        _require_positive_length("Stroke", self.stroke)

        ratio = self.geometric_compression_ratio.value
        if ratio.dimension != DIMENSIONLESS:
            raise InvalidEngineGeometryError(
                "Geometric compression ratio must be dimensionless."
            )
        if ratio.canonical_magnitude() <= 1:
            raise InvalidEngineGeometryError(
                "Geometric compression ratio must be greater than one."
            )
'@
Write-Utf8NoBomFile "$Repo\src\standailone\domain\engine_geometry.py" $EngineGeometry

# ============================================================
# engine_configuration.py
# ============================================================
$EngineConfiguration = @'
"""Immutable governed engine configuration aggregates."""

from dataclasses import dataclass

from standailone.domain.configuration import ConfigurationFact
from standailone.domain.engine_geometry import EngineGeometry
from standailone.domain.engine_types import (
    ChargeCoolingType,
    EngineCycle,
    FuelInjectionType,
    IgnitionType,
    InductionType,
    LimitDirection,
    LimitKind,
)
from standailone.domain.errors import DomainError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.quantities import QuantityValue


class InvalidEngineConfigurationError(DomainError):
    """Raised when the engine configuration aggregate is inconsistent."""


@dataclass(frozen=True, slots=True)
class CombustionArchitecture:
    cycle: ConfigurationFact[EngineCycle]
    ignition_type: ConfigurationFact[IgnitionType]


@dataclass(frozen=True, slots=True)
class InductionConfiguration:
    induction_type: ConfigurationFact[InductionType]
    charge_cooling: ConfigurationFact[ChargeCoolingType]


@dataclass(frozen=True, slots=True)
class FuelSystemConfiguration:
    injection_type: ConfigurationFact[FuelInjectionType]


@dataclass(frozen=True, slots=True)
class OperatingLimit:
    quantity_id: EngineeringIdentifier
    value: ConfigurationFact[QuantityValue]
    kind: LimitKind
    direction: LimitDirection


@dataclass(frozen=True, slots=True)
class EngineConfiguration:
    configuration_id: EngineeringIdentifier
    geometry: EngineGeometry
    combustion: CombustionArchitecture
    induction: InductionConfiguration
    fuel_system: FuelSystemConfiguration
    operating_limits: tuple[OperatingLimit, ...] = ()

    def __post_init__(self) -> None:
        keys = tuple(
            (item.quantity_id, item.kind, item.direction)
            for item in self.operating_limits
        )
        if len(keys) != len(set(keys)):
            raise InvalidEngineConfigurationError(
                "Duplicate operating-limit identity within engine configuration."
            )
'@
Write-Utf8NoBomFile "$Repo\src\standailone\domain\engine_configuration.py" $EngineConfiguration

# ============================================================
# vehicle_configuration.py
# ============================================================
$VehicleConfiguration = @'
"""Minimal immutable vehicle configuration shell."""

from dataclasses import dataclass

from standailone.domain.engine_configuration import EngineConfiguration
from standailone.domain.primitives import EngineeringIdentifier


@dataclass(frozen=True, slots=True)
class VehicleConfiguration:
    configuration_id: EngineeringIdentifier
    engine: EngineConfiguration
'@
Write-Utf8NoBomFile "$Repo\src\standailone\domain\vehicle_configuration.py" $VehicleConfiguration

# ============================================================
# Tests
# ============================================================
$ConfigurationTests = @'
"""Tests for generic governed configuration facts."""

from dataclasses import FrozenInstanceError

import pytest

from standailone.domain.configuration import (
    ConfigurationFact,
    InvalidConfigurationFactError,
)
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind


def evidence(value: str) -> EvidenceReference:
    return EvidenceReference(
        EngineeringIdentifier("evidence", value),
        EvidenceType.DOCUMENT,
    )


def test_verified_fact_requires_evidence() -> None:
    with pytest.raises(InvalidConfigurationFactError):
        ConfigurationFact("value", ProvenanceKind.VERIFIED)


def test_verified_fact_with_evidence_is_accepted() -> None:
    fact = ConfigurationFact(
        "value",
        ProvenanceKind.VERIFIED,
        (evidence("source-a"),),
    )
    assert fact.provenance is ProvenanceKind.VERIFIED


def test_duplicate_evidence_identity_is_rejected() -> None:
    item = evidence("source-a")
    with pytest.raises(InvalidConfigurationFactError):
        ConfigurationFact(
            "value",
            ProvenanceKind.MANUFACTURER_PROVIDED,
            (item, item),
        )


def test_configuration_fact_is_frozen() -> None:
    fact = ConfigurationFact("value", ProvenanceKind.USER_PROVIDED)
    with pytest.raises(FrozenInstanceError):
        fact.value = "other"  # type: ignore[misc]
'@
Write-Utf8NoBomFile "$Repo\tests\unit\domain\test_configuration.py" $ConfigurationTests

$GeometryTests = @'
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
'@
Write-Utf8NoBomFile "$Repo\tests\unit\domain\test_engine_geometry.py" $GeometryTests

$ConfigurationAggregateTests = @'
"""Tests for immutable engine configuration aggregates."""

from decimal import Decimal

import pytest

from standailone.domain.automotive_quantities import ENGINE_SPEED
from standailone.domain.automotive_units import MILLIMETRE, ONE, REVOLUTION_PER_MINUTE
from standailone.domain.configuration import ConfigurationFact
from standailone.domain.engine_configuration import (
    CombustionArchitecture,
    EngineConfiguration,
    FuelSystemConfiguration,
    InductionConfiguration,
    InvalidEngineConfigurationError,
    OperatingLimit,
)
from standailone.domain.engine_geometry import EngineGeometry
from standailone.domain.engine_types import (
    ChargeCoolingType,
    EngineCycle,
    FuelInjectionType,
    IgnitionType,
    InductionType,
    LimitDirection,
    LimitKind,
)
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue


def fact(value):
    return ConfigurationFact(value, ProvenanceKind.MANUFACTURER_PROVIDED)


def engine(limit_tuple=()) -> EngineConfiguration:
    geometry = EngineGeometry(
        fact(4),
        fact(QuantityValue(Decimal("86"), MILLIMETRE)),
        fact(QuantityValue(Decimal("86"), MILLIMETRE)),
        fact(QuantityValue(Decimal("10.5"), ONE)),
    )
    return EngineConfiguration(
        EngineeringIdentifier("configuration", "engine-001"),
        geometry,
        CombustionArchitecture(fact(EngineCycle.FOUR_STROKE), fact(IgnitionType.SPARK_IGNITION)),
        InductionConfiguration(fact(InductionType.TURBOCHARGED), fact(ChargeCoolingType.AIR_TO_AIR)),
        FuelSystemConfiguration(fact(FuelInjectionType.DIRECT)),
        limit_tuple,
    )


def speed_limit(kind=LimitKind.CALIBRATION, direction=LimitDirection.MAXIMUM):
    return OperatingLimit(
        ENGINE_SPEED.quantity_id,
        fact(QuantityValue(Decimal("7000"), REVOLUTION_PER_MINUTE)),
        kind,
        direction,
    )


def test_engine_configuration_accepts_distinct_limit_identities() -> None:
    config = engine((speed_limit(), speed_limit(LimitKind.MECHANICAL)))
    assert len(config.operating_limits) == 2


def test_duplicate_limit_identity_is_rejected() -> None:
    limit = speed_limit()
    with pytest.raises(InvalidEngineConfigurationError):
        engine((limit, limit))
'@
Write-Utf8NoBomFile "$Repo\tests\unit\domain\test_engine_configuration.py" $ConfigurationAggregateTests

$TypeTests = @'
"""Tests for engine semantic enumeration string contracts."""

from standailone.domain.engine_types import (
    ChargeCoolingType,
    EngineCycle,
    FuelInjectionType,
    IgnitionType,
    InductionType,
    LimitDirection,
    LimitKind,
)


def test_engine_type_string_contracts() -> None:
    assert str(EngineCycle.FOUR_STROKE) == "four_stroke"
    assert str(IgnitionType.SPARK_IGNITION) == "spark_ignition"
    assert str(InductionType.TURBOCHARGED) == "turbocharged"
    assert str(ChargeCoolingType.AIR_TO_AIR) == "air_to_air"
    assert str(FuelInjectionType.DUAL) == "dual"
    assert str(LimitKind.MODEL_VALIDITY) == "model_validity"
    assert str(LimitDirection.MAXIMUM) == "maximum"
'@
Write-Utf8NoBomFile "$Repo\tests\unit\domain\test_engine_types.py" $TypeTests

$VehicleTests = @'
"""Tests for the minimal vehicle configuration shell."""

from dataclasses import FrozenInstanceError

import pytest

from standailone.domain.engine_configuration import EngineConfiguration
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.vehicle_configuration import VehicleConfiguration


def test_vehicle_configuration_is_frozen() -> None:
    vehicle = object.__new__(VehicleConfiguration)
    object.__setattr__(vehicle, "configuration_id", EngineeringIdentifier("configuration", "vehicle-001"))
    object.__setattr__(vehicle, "engine", object.__new__(EngineConfiguration))

    with pytest.raises(FrozenInstanceError):
        vehicle.configuration_id = EngineeringIdentifier("configuration", "other")  # type: ignore[misc]
'@
Write-Utf8NoBomFile "$Repo\tests\unit\domain\test_vehicle_configuration.py" $VehicleTests

# ============================================================
# Build Book
# ============================================================
$BuildBook = @'
# DOMAIN-0003A: Governed Engine and Vehicle Configuration Contracts

## Status

Implementation candidate.

## Objective

Establish immutable, typed, provenance-aware configuration contracts for engine
geometry, architecture, operating limits, engine configurations, and the first
vehicle configuration shell.

## Contracts

- ConfigurationFact[T]
- EngineCycle
- IgnitionType
- CylinderArrangement
- InductionType
- ChargeCoolingType
- FuelInjectionType
- LimitKind
- LimitDirection
- EngineGeometry
- CombustionArchitecture
- InductionConfiguration
- FuelSystemConfiguration
- OperatingLimit
- EngineConfiguration
- VehicleConfiguration

## Core Rules

- VERIFIED facts require evidence.
- Duplicate evidence identifiers are rejected.
- Boolean cylinder counts are rejected.
- Bore and stroke require positive LENGTH quantities.
- Geometric compression ratio requires DIMENSIONLESS magnitude > 1.
- Displacement is not stored in DOMAIN-0003A.
- Duplicate operating-limit identities are rejected using quantity, kind, and direction.
- Structural validity does not establish real-world correctness.
- Provenance does not imply validity or metrological traceability.

## Deferred

- displacement calculation and CALCULATED EngineeringResult
- physical engine asset identity
- detailed forced-induction topology
- valvetrain geometry
- drivetrain and vehicle dynamics configuration
- serialization schema
'@
Write-Utf8NoBomFile "$Repo\docs\build-book\DOMAIN-0003-engine-and-vehicle-configuration.md" $BuildBook

# ============================================================
# Update public domain exports deterministically
# ============================================================
$InitPath = "$Repo\src\standailone\domain\__init__.py"
$InitText = [System.IO.File]::ReadAllText($InitPath)
$Marker = 'from standailone.domain.evidence import ('
if (-not $InitText.Contains('from standailone.domain.configuration import')) {
    $Imports = @'
from standailone.domain.configuration import (
    ConfigurationFact,
    InvalidConfigurationFactError,
)
from standailone.domain.engine_configuration import (
    CombustionArchitecture,
    EngineConfiguration,
    FuelSystemConfiguration,
    InductionConfiguration,
    InvalidEngineConfigurationError,
    OperatingLimit,
)
from standailone.domain.engine_geometry import EngineGeometry, InvalidEngineGeometryError
from standailone.domain.engine_types import (
    ChargeCoolingType,
    CylinderArrangement,
    EngineCycle,
    FuelInjectionType,
    IgnitionType,
    InductionType,
    LimitDirection,
    LimitKind,
)
'@
    $InitText = $InitText.Replace($Marker, $Imports + "`n" + $Marker)
}
if (-not $InitText.Contains('from standailone.domain.vehicle_configuration import VehicleConfiguration')) {
    $UnitsMarker = 'from standailone.domain.units import ('
    $InitText = $InitText.Replace($UnitsMarker, 'from standailone.domain.vehicle_configuration import VehicleConfiguration' + "`n" + $UnitsMarker)
}
$PublicSymbols = @(
    "ChargeCoolingType",
    "CombustionArchitecture",
    "ConfigurationFact",
    "CylinderArrangement",
    "EngineConfiguration",
    "EngineCycle",
    "EngineGeometry",
    "FuelInjectionType",
    "FuelSystemConfiguration",
    "IgnitionType",
    "InductionConfiguration",
    "InductionType",
    "InvalidConfigurationFactError",
    "InvalidEngineConfigurationError",
    "InvalidEngineGeometryError",
    "LimitDirection",
    "LimitKind",
    "OperatingLimit",
    "VehicleConfiguration"
)

foreach ($Symbol in $PublicSymbols) {
    $Entry = '    "' + $Symbol + '",'

    if (-not $InitText.Contains($Entry)) {
        $InitText = $InitText.Replace(
            '    "ValidityState",' + "`n",
            $Entry + "`n" + '    "ValidityState",' + "`n"
        )
    }
}

[System.IO.File]::WriteAllText($InitPath, $InitText, $Utf8NoBom)

& $Python -m ruff check $InitPath --select I001,RUF022 --fix

if ($LASTEXITCODE -ne 0) {
    throw "Ruff import sorting failed for domain __init__.py."
}

# ============================================================
# ADR-0005 must already exist from design review
# ============================================================
$AdrPath = "$Repo\docs\adr\ADR-0005-governed-engine-and-vehicle-configuration-contracts.md"
if (-not (Test-Path -LiteralPath $AdrPath -PathType Leaf)) {
    throw "ADR-0005 is required before DOMAIN-0003A generation."
}

# ============================================================
# Format + compile + file verification
# ============================================================
$GeneratedPython = @(
    "$Repo\src\standailone\domain\configuration.py",
    "$Repo\src\standailone\domain\engine_types.py",
    "$Repo\src\standailone\domain\engine_geometry.py",
    "$Repo\src\standailone\domain\engine_configuration.py",
    "$Repo\src\standailone\domain\vehicle_configuration.py",
    "$Repo\src\standailone\domain\__init__.py",
    "$Repo\tests\unit\domain\test_configuration.py",
    "$Repo\tests\unit\domain\test_engine_types.py",
    "$Repo\tests\unit\domain\test_engine_geometry.py",
    "$Repo\tests\unit\domain\test_engine_configuration.py",
    "$Repo\tests\unit\domain\test_vehicle_configuration.py"
)

& $Python -m ruff format @GeneratedPython
if ($LASTEXITCODE -ne 0) { throw "Ruff formatting failed." }

& $Python -m compileall -q "$Repo\src\standailone\domain"
if ($LASTEXITCODE -ne 0) { throw "Python compilation failed." }

$RequiredFiles = @($GeneratedPython) + @(
    $AdrPath,
    "$Repo\docs\build-book\DOMAIN-0003-engine-and-vehicle-configuration.md"
)
foreach ($File in $RequiredFiles) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) {
        throw "Required file missing: $File"
    }
    Assert-NoBom $File
}

Write-Host ""
Write-Host "DOMAIN-0003A FILE GENERATION: PASS" -ForegroundColor Green
Write-Host "Run pytest, Ruff lint, Ruff format --check, and Git review before commit." -ForegroundColor Cyan
