$ErrorActionPreference = "Stop"

$Repo = "C:\StandAIlone\repositories\standailone-v2"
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

    $NormalizedContent = $Content.TrimEnd() + [Environment]::NewLine

    [System.IO.File]::WriteAllText(
        $Path,
        $NormalizedContent,
        $Utf8NoBom
    )
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host " STANDAILONE V2 - DOMAIN-0001" -ForegroundColor Cyan
Write-Host " CANONICAL ENGINEERING PRIMITIVES" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

$VenvPython = "$Repo\.venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    throw "V2 virtual-environment Python was not found."
}

$PythonVersion = & $VenvPython --version

if ($PythonVersion -notmatch "Python 3\.14\.") {
    throw "DOMAIN-0001 requires the controlled Python 3.14 runtime."
}

Write-Host "Python runtime: $PythonVersion" -ForegroundColor Green


# ============================================================
# errors.py
# ============================================================

$ErrorsFile = @'
"""Domain-specific exceptions for StandAIlone engineering contracts."""


class DomainError(Exception):
    """Base exception for violations of StandAIlone domain contracts."""


class InvalidIdentifierError(DomainError):
    """Raised when an engineering identifier violates its invariants."""


class InvalidDimensionError(DomainError):
    """Raised when a physical dimension is invalid."""


class DimensionMismatchError(DomainError):
    """Raised when operations use incompatible physical dimensions."""


class InvalidUnitError(DomainError):
    """Raised when a unit definition violates its invariants."""


class UnitConversionError(DomainError):
    """Raised when a requested unit conversion is not permitted."""


class AmbiguousUnitError(DomainError):
    """Raised when a unit alias cannot be resolved unambiguously."""


class InvalidQuantityError(DomainError):
    """Raised when a quantity value violates its invariants."""


class InvalidEvidenceError(DomainError):
    """Raised when evidence metadata violates its invariants."""


class InvalidConfidenceError(DomainError):
    """Raised when confidence metadata violates its invariants."""


class InvalidUncertaintyError(DomainError):
    """Raised when uncertainty metadata violates its invariants."""


class InvalidResultStateError(DomainError):
    """Raised when an engineering result contains an invalid state combination."""
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\errors.py" `
    -Content $ErrorsFile


# ============================================================
# primitives.py
# ============================================================

$PrimitivesFile = @'
"""Canonical identifiers, provenance, validity, and physical dimensions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from standailone.domain.errors import InvalidIdentifierError


@dataclass(frozen=True, slots=True)
class EngineeringIdentifier:
    """Stable namespaced identity for an engineering-domain object."""

    namespace: str
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.namespace, str) or not self.namespace:
            raise InvalidIdentifierError("Identifier namespace must be nonempty.")

        if not isinstance(self.value, str) or not self.value:
            raise InvalidIdentifierError("Identifier value must be nonempty.")

        if self.namespace != self.namespace.strip():
            raise InvalidIdentifierError(
                "Identifier namespace cannot contain surrounding whitespace."
            )

        if self.value != self.value.strip():
            raise InvalidIdentifierError(
                "Identifier value cannot contain surrounding whitespace."
            )

        if any(character.isspace() for character in self.namespace):
            raise InvalidIdentifierError(
                "Identifier namespace cannot contain whitespace."
            )

    def __str__(self) -> str:
        return f"{self.namespace}:{self.value}"


class ProvenanceKind(StrEnum):
    """Derivation process by which engineering information was produced."""

    MEASURED = "measured"
    VERIFIED = "verified"
    CALCULATED = "calculated"
    SIMULATED = "simulated"
    INFERRED = "inferred"
    USER_PROVIDED = "user_provided"
    MANUFACTURER_PROVIDED = "manufacturer_provided"
    IMPORTED = "imported"
    AI_PROPOSED = "ai_proposed"
    UNKNOWN = "unknown"


class ValidityState(StrEnum):
    """Contextual usability state of an engineering result."""

    VALID = "valid"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"
    OUTSIDE_ENVELOPE = "outside_envelope"
    STALE = "stale"
    CONFLICTING = "conflicting"
    NOT_EVALUATED = "not_evaluated"


@dataclass(frozen=True, slots=True)
class PhysicalDimension:
    """Exponent vector over StandAIlone physical base dimensions."""

    length: int = 0
    mass: int = 0
    time: int = 0
    electric_current: int = 0
    thermodynamic_temperature: int = 0
    amount_of_substance: int = 0
    luminous_intensity: int = 0
    angle: int = 0

    def __mul__(self, other: PhysicalDimension) -> PhysicalDimension:
        if not isinstance(other, PhysicalDimension):
            return NotImplemented

        return PhysicalDimension(
            length=self.length + other.length,
            mass=self.mass + other.mass,
            time=self.time + other.time,
            electric_current=self.electric_current + other.electric_current,
            thermodynamic_temperature=(
                self.thermodynamic_temperature
                + other.thermodynamic_temperature
            ),
            amount_of_substance=(
                self.amount_of_substance + other.amount_of_substance
            ),
            luminous_intensity=(
                self.luminous_intensity + other.luminous_intensity
            ),
            angle=self.angle + other.angle,
        )

    def __truediv__(self, other: PhysicalDimension) -> PhysicalDimension:
        if not isinstance(other, PhysicalDimension):
            return NotImplemented

        return PhysicalDimension(
            length=self.length - other.length,
            mass=self.mass - other.mass,
            time=self.time - other.time,
            electric_current=self.electric_current - other.electric_current,
            thermodynamic_temperature=(
                self.thermodynamic_temperature
                - other.thermodynamic_temperature
            ),
            amount_of_substance=(
                self.amount_of_substance - other.amount_of_substance
            ),
            luminous_intensity=(
                self.luminous_intensity - other.luminous_intensity
            ),
            angle=self.angle - other.angle,
        )

    def __pow__(self, exponent: int) -> PhysicalDimension:
        if isinstance(exponent, bool) or not isinstance(exponent, int):
            raise TypeError("Physical-dimension exponent must be an integer.")

        return PhysicalDimension(
            length=self.length * exponent,
            mass=self.mass * exponent,
            time=self.time * exponent,
            electric_current=self.electric_current * exponent,
            thermodynamic_temperature=(
                self.thermodynamic_temperature * exponent
            ),
            amount_of_substance=self.amount_of_substance * exponent,
            luminous_intensity=self.luminous_intensity * exponent,
            angle=self.angle * exponent,
        )


DIMENSIONLESS = PhysicalDimension()
LENGTH = PhysicalDimension(length=1)
MASS = PhysicalDimension(mass=1)
TIME = PhysicalDimension(time=1)
ELECTRIC_CURRENT = PhysicalDimension(electric_current=1)
TEMPERATURE = PhysicalDimension(thermodynamic_temperature=1)
ANGLE = PhysicalDimension(angle=1)

VELOCITY = LENGTH / TIME
VOLUME = LENGTH**3
ACCELERATION = LENGTH / (TIME**2)
FORCE = MASS * ACCELERATION
PRESSURE = FORCE / (LENGTH**2)
ENERGY = FORCE * LENGTH
TORQUE = PhysicalDimension(length=2, mass=1, time=-2, angle=1)
POWER = ENERGY / TIME
ANGULAR_VELOCITY = ANGLE / TIME
MASS_FLOW = MASS / TIME
VOLTAGE = PhysicalDimension(
    length=2,
    mass=1,
    time=-3,
    electric_current=-1,
)
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\primitives.py" `
    -Content $PrimitivesFile


# ============================================================
# units.py
# ============================================================

$UnitsFile = @'
"""Physical unit definitions and dimension-safe conversion."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import SupportsFloat

from standailone.domain.errors import (
    AmbiguousUnitError,
    InvalidUnitError,
    UnitConversionError,
)
from standailone.domain.primitives import (
    EngineeringIdentifier,
    PhysicalDimension,
)


def to_decimal(value: Decimal | int | float | str | SupportsFloat) -> Decimal:
    """Convert a scalar to a finite Decimal while rejecting booleans."""

    if isinstance(value, bool):
        raise InvalidUnitError("Boolean values are not valid decimal scalars.")

    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value))
        except (TypeError, ValueError, ArithmeticError) as error:
            raise InvalidUnitError(
                f"Value cannot be represented as Decimal: {value!r}"
            ) from error

    if not result.is_finite():
        raise InvalidUnitError("Unit scalar must be finite.")

    return result


class PressureReference(StrEnum):
    """Reference semantics associated with a pressure observation."""

    ABSOLUTE = "absolute"
    GAUGE = "gauge"
    DIFFERENTIAL = "differential"


@dataclass(frozen=True, slots=True)
class UnitDefinition:
    """Immutable linear or affine unit definition."""

    unit_id: EngineeringIdentifier
    symbol: str
    dimension: PhysicalDimension
    scale_to_canonical: Decimal = Decimal("1")
    offset_to_canonical: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol:
            raise InvalidUnitError("Unit symbol must be nonempty.")

        if self.symbol != self.symbol.strip():
            raise InvalidUnitError(
                "Unit symbol cannot contain surrounding whitespace."
            )

        scale = to_decimal(self.scale_to_canonical)
        offset = to_decimal(self.offset_to_canonical)

        if scale == 0:
            raise InvalidUnitError("Unit scale cannot be zero.")

        object.__setattr__(self, "scale_to_canonical", scale)
        object.__setattr__(self, "offset_to_canonical", offset)

    def to_canonical(self, magnitude: Decimal | int | float | str) -> Decimal:
        """Convert a magnitude into the dimension's canonical unit."""

        value = to_decimal(magnitude)
        return (value * self.scale_to_canonical) + self.offset_to_canonical

    def from_canonical(
        self,
        canonical_magnitude: Decimal | int | float | str,
    ) -> Decimal:
        """Convert a canonical magnitude into this unit."""

        value = to_decimal(canonical_magnitude)
        return (value - self.offset_to_canonical) / self.scale_to_canonical

    def convert_value_to(
        self,
        magnitude: Decimal | int | float | str,
        target: UnitDefinition,
    ) -> Decimal:
        """Convert a magnitude to another dimension-compatible unit."""

        if self.dimension != target.dimension:
            raise UnitConversionError(
                f"Cannot convert {self.unit_id} to {target.unit_id}: "
                "physical dimensions do not match."
            )

        canonical = self.to_canonical(magnitude)
        return target.from_canonical(canonical)


@dataclass(frozen=True, slots=True)
class UnitRegistrySnapshot:
    """Deterministic immutable snapshot of a unit registry."""

    units: tuple[UnitDefinition, ...]
    aliases: tuple[tuple[str, EngineeringIdentifier], ...]


class UnitRegistry:
    """Explicit unit registry with controlled aliases."""

    def __init__(self) -> None:
        self._units: dict[EngineeringIdentifier, UnitDefinition] = {}
        self._aliases: dict[str, EngineeringIdentifier] = {}

    def register(
        self,
        unit: UnitDefinition,
        *,
        aliases: tuple[str, ...] = (),
    ) -> None:
        """Register a unit and optional unambiguous aliases."""

        if unit.unit_id in self._units:
            raise InvalidUnitError(f"Duplicate unit ID: {unit.unit_id}")

        self._units[unit.unit_id] = unit

        for alias in aliases:
            self.add_alias(alias, unit.unit_id)

    def add_alias(
        self,
        alias: str,
        unit_id: EngineeringIdentifier,
    ) -> None:
        """Add an alias without allowing silent reassignment."""

        if unit_id not in self._units:
            raise InvalidUnitError(f"Unknown unit ID: {unit_id}")

        if not alias or alias != alias.strip():
            raise InvalidUnitError("Unit alias must be nonempty and trimmed.")

        existing = self._aliases.get(alias)

        if existing is not None and existing != unit_id:
            raise AmbiguousUnitError(
                f"Alias {alias!r} is already assigned to {existing}."
            )

        self._aliases[alias] = unit_id

    def get(self, unit_id: EngineeringIdentifier) -> UnitDefinition:
        """Retrieve a registered unit by stable ID."""

        try:
            return self._units[unit_id]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit ID: {unit_id}") from error

    def resolve(self, alias: str) -> UnitDefinition:
        """Resolve a registered alias."""

        try:
            unit_id = self._aliases[alias]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit alias: {alias!r}") from error

        return self.get(unit_id)

    def snapshot(self) -> UnitRegistrySnapshot:
        """Create a deterministic immutable snapshot of registry state."""

        units = tuple(
            self._units[key]
            for key in sorted(
                self._units,
                key=lambda item: (item.namespace, item.value),
            )
        )

        aliases = tuple(
            (alias, self._aliases[alias])
            for alias in sorted(self._aliases)
        )

        return UnitRegistrySnapshot(
            units=units,
            aliases=aliases,
        )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\units.py" `
    -Content $UnitsFile


# ============================================================
# quantities.py
# ============================================================

$QuantitiesFile = @'
"""Dimension-safe scalar engineering quantities."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from standailone.domain.errors import (
    DimensionMismatchError,
    InvalidQuantityError,
)
from standailone.domain.primitives import (
    EngineeringIdentifier,
    PhysicalDimension,
)
from standailone.domain.units import UnitDefinition, to_decimal


@dataclass(frozen=True, slots=True)
class QuantityValue:
    """Immutable numerical magnitude paired with an explicit unit."""

    magnitude: Decimal
    unit: UnitDefinition

    def __post_init__(self) -> None:
        if isinstance(self.magnitude, bool):
            raise InvalidQuantityError(
                "Boolean values cannot be quantity magnitudes."
            )

        try:
            magnitude = to_decimal(self.magnitude)
        except Exception as error:
            raise InvalidQuantityError(
                f"Invalid quantity magnitude: {self.magnitude!r}"
            ) from error

        object.__setattr__(self, "magnitude", magnitude)

    @property
    def dimension(self) -> PhysicalDimension:
        """Return the physical dimension of the quantity."""

        return self.unit.dimension

    def canonical_magnitude(self) -> Decimal:
        """Return the numerical value in the canonical unit."""

        return self.unit.to_canonical(self.magnitude)

    def convert_to(self, target: UnitDefinition) -> QuantityValue:
        """Create a converted immutable quantity."""

        if self.dimension != target.dimension:
            raise DimensionMismatchError(
                f"Cannot convert {self.dimension!r} to {target.dimension!r}."
            )

        converted = self.unit.convert_value_to(self.magnitude, target)
        return QuantityValue(magnitude=converted, unit=target)

    def __add__(self, other: QuantityValue) -> QuantityValue:
        if not isinstance(other, QuantityValue):
            return NotImplemented

        if self.dimension != other.dimension:
            raise DimensionMismatchError(
                "Cannot add quantities with different dimensions."
            )

        converted = other.convert_to(self.unit)
        return QuantityValue(
            magnitude=self.magnitude + converted.magnitude,
            unit=self.unit,
        )

    def __sub__(self, other: QuantityValue) -> QuantityValue:
        if not isinstance(other, QuantityValue):
            return NotImplemented

        if self.dimension != other.dimension:
            raise DimensionMismatchError(
                "Cannot subtract quantities with different dimensions."
            )

        converted = other.convert_to(self.unit)
        return QuantityValue(
            magnitude=self.magnitude - converted.magnitude,
            unit=self.unit,
        )


@dataclass(frozen=True, slots=True)
class QuantitySpecification:
    """Semantic definition and admissible bounds for a quantity type."""

    quantity_id: EngineeringIdentifier
    dimension: PhysicalDimension
    canonical_unit: UnitDefinition
    minimum: QuantityValue | None = None
    maximum: QuantityValue | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        if self.canonical_unit.dimension != self.dimension:
            raise DimensionMismatchError(
                "Canonical unit dimension does not match specification."
            )

        if self.minimum is not None and self.minimum.dimension != self.dimension:
            raise DimensionMismatchError(
                "Minimum bound has an incompatible dimension."
            )

        if self.maximum is not None and self.maximum.dimension != self.dimension:
            raise DimensionMismatchError(
                "Maximum bound has an incompatible dimension."
            )

        if self.minimum is not None and self.maximum is not None:
            minimum = self.minimum.convert_to(self.canonical_unit)
            maximum = self.maximum.convert_to(self.canonical_unit)

            if minimum.magnitude > maximum.magnitude:
                raise InvalidQuantityError(
                    "Quantity minimum cannot exceed quantity maximum."
                )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\quantities.py" `
    -Content $QuantitiesFile


# ============================================================
# evidence.py
# ============================================================

$EvidenceFile = @'
"""Evidence, confidence, and measurement-uncertainty contracts."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from standailone.domain.errors import (
    InvalidConfidenceError,
    InvalidEvidenceError,
    InvalidUncertaintyError,
)
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.quantities import QuantityValue
from standailone.domain.units import to_decimal


class EvidenceType(StrEnum):
    """Type of supporting or conflicting engineering evidence."""

    MEASUREMENT = "measurement"
    DATASET = "dataset"
    DOCUMENT = "document"
    CALIBRATION = "calibration"
    MODEL_RUN = "model_run"
    TEST_RESULT = "test_result"
    USER_ASSERTION = "user_assertion"
    EXTERNAL_REFERENCE = "external_reference"
    SOFTWARE_ARTIFACT = "software_artifact"


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    """Immutable reference to an engineering-evidence artifact."""

    evidence_id: EngineeringIdentifier
    evidence_type: EvidenceType
    content_hash: str | None = None
    locator: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        if self.content_hash is not None:
            if not self.content_hash.strip():
                raise InvalidEvidenceError(
                    "Evidence content hash cannot be blank."
                )

            if self.content_hash != self.content_hash.strip():
                raise InvalidEvidenceError(
                    "Evidence content hash must be trimmed."
                )

        if self.locator is not None and not self.locator.strip():
            raise InvalidEvidenceError("Evidence locator cannot be blank.")


@dataclass(frozen=True, slots=True)
class Confidence:
    """Method-qualified confidence score between zero and one."""

    score: Decimal
    method: str

    def __post_init__(self) -> None:
        try:
            score = to_decimal(self.score)
        except Exception as error:
            raise InvalidConfidenceError("Invalid confidence score.") from error

        if score < 0 or score > 1:
            raise InvalidConfidenceError(
                "Confidence score must be between zero and one."
            )

        if not isinstance(self.method, str) or not self.method.strip():
            raise InvalidConfidenceError(
                "Confidence method must be nonempty."
            )

        object.__setattr__(self, "score", score)


@dataclass(frozen=True, slots=True)
class MeasurementUncertainty:
    """Initial scalar measurement-uncertainty representation."""

    standard_uncertainty: QuantityValue
    method: str
    coverage_factor: Decimal | None = None
    confidence_level: Decimal | None = None

    def __post_init__(self) -> None:
        if self.standard_uncertainty.magnitude < 0:
            raise InvalidUncertaintyError(
                "Standard uncertainty cannot be negative."
            )

        if not isinstance(self.method, str) or not self.method.strip():
            raise InvalidUncertaintyError(
                "Uncertainty method must be nonempty."
            )

        if self.coverage_factor is not None:
            coverage_factor = to_decimal(self.coverage_factor)

            if coverage_factor <= 0:
                raise InvalidUncertaintyError(
                    "Coverage factor must be positive."
                )

            object.__setattr__(
                self,
                "coverage_factor",
                coverage_factor,
            )

        if self.confidence_level is not None:
            confidence_level = to_decimal(self.confidence_level)

            if confidence_level < 0 or confidence_level > 1:
                raise InvalidUncertaintyError(
                    "Confidence level must be between zero and one."
                )

            object.__setattr__(
                self,
                "confidence_level",
                confidence_level,
            )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\evidence.py" `
    -Content $EvidenceFile


# ============================================================
# results.py
# ============================================================

$ResultsFile = @'
"""Traceable engineering-result boundary objects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from standailone.domain.errors import InvalidResultStateError
from standailone.domain.evidence import (
    Confidence,
    EvidenceReference,
    EvidenceType,
    MeasurementUncertainty,
)
from standailone.domain.primitives import (
    EngineeringIdentifier,
    ProvenanceKind,
    ValidityState,
)
from standailone.domain.quantities import QuantityValue


def _require_timezone_aware(
    value: datetime | None,
    field_name: str,
) -> None:
    if value is None:
        return

    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidResultStateError(
            f"{field_name} must be timezone-aware."
        )


@dataclass(frozen=True, slots=True)
class EngineeringResult:
    """Immutable engineering claim with traceability and state."""

    result_id: EngineeringIdentifier
    quantity_id: EngineeringIdentifier
    provenance: ProvenanceKind
    validity: ValidityState
    created_at: datetime
    value: QuantityValue | None = None
    observed_at: datetime | None = None
    evidence: tuple[EvidenceReference, ...] = ()
    parent_result_ids: tuple[EngineeringIdentifier, ...] = ()
    confidence: Confidence | None = None
    uncertainty: MeasurementUncertainty | None = None
    assumptions: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_timezone_aware(self.created_at, "created_at")
        _require_timezone_aware(self.observed_at, "observed_at")

        if self.result_id in self.parent_result_ids:
            raise InvalidResultStateError(
                "A result cannot reference itself as a parent."
            )

        if self.validity is ValidityState.UNAVAILABLE and self.value is not None:
            raise InvalidResultStateError(
                "Unavailable results cannot carry a normal value."
            )

        value_required_states = {
            ValidityState.VALID,
            ValidityState.OUTSIDE_ENVELOPE,
            ValidityState.STALE,
        }

        if self.validity in value_required_states and self.value is None:
            raise InvalidResultStateError(
                f"{self.validity.value} results require a value."
            )

        if self.provenance is ProvenanceKind.VERIFIED and not self.evidence:
            raise InvalidResultStateError(
                "Verified provenance requires evidence."
            )

        if (
            self.provenance is ProvenanceKind.CALCULATED
            and not self.parent_result_ids
            and not self.evidence
        ):
            raise InvalidResultStateError(
                "Calculated provenance requires parent results or evidence."
            )

        if self.provenance is ProvenanceKind.SIMULATED:
            has_model_run = any(
                item.evidence_type is EvidenceType.MODEL_RUN
                for item in self.evidence
            )

            if not has_model_run:
                raise InvalidResultStateError(
                    "Simulated provenance requires model-run evidence."
                )

        if (
            self.provenance is ProvenanceKind.AI_PROPOSED
            and self.validity is ValidityState.VALID
        ):
            raise InvalidResultStateError(
                "AI-proposed results cannot be created as valid."
            )

        if self.uncertainty is not None:
            if self.value is None:
                raise InvalidResultStateError(
                    "Uncertainty cannot exist without a quantity value."
                )

            if (
                self.uncertainty.standard_uncertainty.dimension
                != self.value.dimension
            ):
                raise InvalidResultStateError(
                    "Uncertainty dimension must match result dimension."
                )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\results.py" `
    -Content $ResultsFile


# ============================================================
# domain/__init__.py
# ============================================================

$DomainInit = @'
"""Canonical StandAIlone engineering-domain contracts."""

from standailone.domain.errors import (
    AmbiguousUnitError,
    DimensionMismatchError,
    DomainError,
    InvalidConfidenceError,
    InvalidDimensionError,
    InvalidEvidenceError,
    InvalidIdentifierError,
    InvalidQuantityError,
    InvalidResultStateError,
    InvalidUncertaintyError,
    InvalidUnitError,
    UnitConversionError,
)
from standailone.domain.evidence import (
    Confidence,
    EvidenceReference,
    EvidenceType,
    MeasurementUncertainty,
)
from standailone.domain.primitives import (
    ACCELERATION,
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
    PhysicalDimension,
    ProvenanceKind,
    ValidityState,
)
from standailone.domain.quantities import QuantitySpecification, QuantityValue
from standailone.domain.results import EngineeringResult
from standailone.domain.units import (
    PressureReference,
    UnitDefinition,
    UnitRegistry,
    UnitRegistrySnapshot,
)

__all__ = [
    "ACCELERATION",
    "ANGLE",
    "ANGULAR_VELOCITY",
    "DIMENSIONLESS",
    "ELECTRIC_CURRENT",
    "ENERGY",
    "FORCE",
    "LENGTH",
    "MASS",
    "MASS_FLOW",
    "POWER",
    "PRESSURE",
    "TEMPERATURE",
    "TIME",
    "TORQUE",
    "VELOCITY",
    "VOLTAGE",
    "VOLUME",
    "AmbiguousUnitError",
    "Confidence",
    "DimensionMismatchError",
    "DomainError",
    "EngineeringIdentifier",
    "EngineeringResult",
    "EvidenceReference",
    "EvidenceType",
    "InvalidConfidenceError",
    "InvalidDimensionError",
    "InvalidEvidenceError",
    "InvalidIdentifierError",
    "InvalidQuantityError",
    "InvalidResultStateError",
    "InvalidUncertaintyError",
    "InvalidUnitError",
    "MeasurementUncertainty",
    "PhysicalDimension",
    "PressureReference",
    "ProvenanceKind",
    "QuantitySpecification",
    "QuantityValue",
    "UnitConversionError",
    "UnitDefinition",
    "UnitRegistry",
    "UnitRegistrySnapshot",
    "ValidityState",
]
'@

Write-Utf8NoBomFile `
    -Path "$Repo\src\standailone\domain\__init__.py" `
    -Content $DomainInit


# ============================================================
# Tests: primitives
# ============================================================

$PrimitiveTests = @'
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
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_primitives.py" `
    -Content $PrimitiveTests


# ============================================================
# Tests: units and quantities
# ============================================================

$UnitTests = @'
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
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_units_and_quantities.py" `
    -Content $UnitTests


# ============================================================
# Tests: results
# ============================================================

$ResultTests = @'
"""Tests for evidence, uncertainty, and engineering-result invariants."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from standailone.domain import (
    PRESSURE,
    Confidence,
    EngineeringIdentifier,
    EngineeringResult,
    EvidenceReference,
    EvidenceType,
    InvalidConfidenceError,
    InvalidResultStateError,
    InvalidUncertaintyError,
    MeasurementUncertainty,
    ProvenanceKind,
    QuantityValue,
    UnitDefinition,
    ValidityState,
)

PASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "pascal"),
    symbol="Pa",
    dimension=PRESSURE,
)

NOW = datetime(2026, 11, 6, 13, 0, tzinfo=UTC)


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def pressure_value(value: str = "250000") -> QuantityValue:
    return QuantityValue(Decimal(value), PASCAL)


def model_run_evidence() -> EvidenceReference:
    return EvidenceReference(
        evidence_id=identifier("evidence", "model_run_001"),
        evidence_type=EvidenceType.MODEL_RUN,
    )


def test_confidence_range_is_enforced() -> None:
    with pytest.raises(InvalidConfidenceError):
        Confidence(score=Decimal("1.1"), method="classifier-v1")


def test_negative_uncertainty_is_rejected() -> None:
    with pytest.raises(InvalidUncertaintyError):
        MeasurementUncertainty(
            standard_uncertainty=pressure_value("-1"),
            method="repeatability-study",
        )


def test_unavailable_result_has_no_value() -> None:
    result = EngineeringResult(
        result_id=identifier("result", "missing_map"),
        quantity_id=identifier("quantity", "manifold_absolute_pressure"),
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.UNAVAILABLE,
        created_at=NOW,
    )

    assert result.value is None


def test_unavailable_result_rejects_value() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "bad_unavailable"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.UNAVAILABLE,
            created_at=NOW,
            value=pressure_value(),
        )


def test_valid_result_requires_value() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "missing_value"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.VALID,
            created_at=NOW,
        )


def test_verified_result_requires_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "unsubstantiated"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.VERIFIED,
            validity=ValidityState.VALID,
            created_at=NOW,
            value=pressure_value(),
        )


def test_calculated_result_requires_parent_or_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "orphan_calculation"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.CALCULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
        )


def test_simulated_result_requires_model_run_evidence() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "simulation_without_run"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.SIMULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
        )


def test_simulated_result_accepts_model_run_evidence() -> None:
    result = EngineeringResult(
        result_id=identifier("result", "simulation_map"),
        quantity_id=identifier("quantity", "manifold_absolute_pressure"),
        provenance=ProvenanceKind.SIMULATED,
        validity=ValidityState.OUTSIDE_ENVELOPE,
        created_at=NOW,
        value=pressure_value(),
        evidence=(model_run_evidence(),),
    )

    assert result.validity is ValidityState.OUTSIDE_ENVELOPE


def test_ai_proposed_result_cannot_start_valid() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "ai_suggestion"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.AI_PROPOSED,
            validity=ValidityState.VALID,
            created_at=NOW,
            value=pressure_value(),
        )


def test_created_at_must_be_timezone_aware() -> None:
    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=identifier("result", "naive_time"),
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.MEASURED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=datetime(2026, 11, 6, 13, 0),
            value=pressure_value(),
        )


def test_result_cannot_reference_itself_as_parent() -> None:
    result_id = identifier("result", "self_parent")

    with pytest.raises(InvalidResultStateError):
        EngineeringResult(
            result_id=result_id,
            quantity_id=identifier(
                "quantity",
                "manifold_absolute_pressure",
            ),
            provenance=ProvenanceKind.CALCULATED,
            validity=ValidityState.NOT_EVALUATED,
            created_at=NOW,
            value=pressure_value(),
            parent_result_ids=(result_id,),
        )
'@

Write-Utf8NoBomFile `
    -Path "$Repo\tests\unit\domain\test_results.py" `
    -Content $ResultTests


# ============================================================
# ADR-0003
# ============================================================

$ADR = @'
# ADR-0003: Canonical Engineering Quantity and Result Semantics

## Status

Proposed

## Context

StandAIlone V2 requires a common engineering language across
measurement, calibration, simulation, diagnostics, analysis,
validation, and intelligence.

Raw numerical values are insufficient because they do not identify:

- physical meaning
- unit
- dimensional compatibility
- derivation
- validity
- evidence
- uncertainty
- assumptions
- observation time

Allowing individual subsystems to define these concepts independently
would create incompatible interpretations and unsafe transformations.

## Decision

StandAIlone V2 adopts immutable canonical contracts for:

- engineering identifiers
- provenance
- validity
- physical dimensions
- units
- quantity values
- quantity specifications
- evidence references
- confidence
- measurement uncertainty
- engineering results

## Quantity Semantics

A quantity value combines:

1. numerical magnitude
2. explicit unit
3. physical dimension through the unit definition

Dimensioned quantities may not omit their units.

Zero is a valid numerical magnitude and is never used as a missing
value sentinel.

NaN is not the general representation of missing, unavailable,
invalid, stale, conflicting, or unevaluated data.

## Unit Semantics

Units convert through a canonical representation:

canonical = scale * source + offset

Only equal physical dimensions are convertible.

Gauge, absolute, and differential pressure semantics are not ordinary
unit aliases. Converting between pressure-reference types requires an
identified reference pressure and is an engineering transformation.

Temperature differences and absolute temperatures require distinct
semantics in a future extension.

## Angle Semantics

StandAIlone explicitly represents angle in the physical-dimension
vector.

This is an automotive-software semantic decision that prevents torque,
energy, rotational position, and angular-velocity values from becoming
silently interchangeable.

## Provenance and Validity

Provenance and validity are orthogonal.

Provenance describes how information was produced.

Validity describes whether information is usable for a stated purpose
and context.

AI_PROPOSED is never equivalent to VERIFIED, APPROVED, SAFE, or VALID.

A newly created AI-proposed result cannot begin in the VALID state.

## Missing and Invalid States

The following states remain distinct:

UNKNOWN
UNAVAILABLE
INVALID
OUTSIDE_ENVELOPE
STALE
CONFLICTING
NOT_EVALUATED

No state is silently converted to zero, false, NaN, or an estimate.

## Immutability

Canonical value objects and engineering results are immutable.

An engineering transformation creates a new result and preserves links
to parent results and evidence.

Display-unit conversion does not mutate the original value.

## Numeric Representation

Decimal is used for semantic scalar contracts, unit definitions,
thresholds, and serialized scalar quantities.

This decision does not require Decimal for internal numerical arrays,
simulation vectors, optimization routines, or signal-processing
implementations.

Numerical subsystems may use validated floating-point representations
internally but must restore domain semantics at public boundaries.

## Confidence and Uncertainty

Confidence and measurement uncertainty are separate concepts.

Confidence requires an identified method and is not interpreted as
probability unless its method explicitly defines that interpretation.

Measurement uncertainty retains physical dimension and cannot be
negative.

Missing uncertainty is represented as absent, not zero.

## Consequences

Positive:

- deterministic unit compatibility
- explicit missingness
- traceable derived results
- safer subsystem boundaries
- explicit AI provenance
- preserved forensic evidence
- common semantics across future subsystems

Costs:

- additional metadata
- additional validation
- more explicit transformations
- greater implementation discipline
- migration effort for external data sources

## Deferred Decisions

DOMAIN-0001 does not yet define:

- serialization format
- persistent database representation
- array-valued quantities
- uncertainty propagation
- logarithmic units
- gauge-to-absolute pressure transformation
- temperature-difference units
- calibration-specific envelopes
- domain approval workflows

These require dedicated architecture decisions.

## Governing Rule

No public calibration, simulation, diagnostic, measurement, or
intelligence interface may expose an unlabeled dimensioned numerical
value where engineering interpretation depends on its unit, provenance,
or validity.
'@

Write-Utf8NoBomFile `
    -Path "$Repo\docs\adr\ADR-0003-canonical-engineering-semantics.md" `
    -Content $ADR


# ============================================================
# Build Book record
# ============================================================

$BuildBook = @'
# DOMAIN-0001: Canonical Engineering Primitives

## Objective

Establish the immutable semantic kernel shared by all future
StandAIlone V2 engineering subsystems.

## Implemented Contracts

- EngineeringIdentifier
- ProvenanceKind
- ValidityState
- PhysicalDimension
- UnitDefinition
- UnitRegistry
- PressureReference
- QuantityValue
- QuantitySpecification
- EvidenceReference
- EvidenceType
- Confidence
- MeasurementUncertainty
- EngineeringResult
- domain-specific exception hierarchy

## Required Invariants

- unit-bearing values retain physical dimensions
- incompatible dimensions cannot convert or add
- missingness never becomes zero
- unavailable results cannot carry a normal value
- valid results require values
- verified results require evidence
- simulated results require model-run evidence
- calculated results require parents or evidence
- AI-proposed results cannot begin as valid
- uncertainty dimension matches result dimension
- timestamps are timezone-aware
- engineering value objects remain immutable

## Deferred Work

- serialization
- persistent storage
- quantity arrays
- uncertainty propagation
- pressure-reference transformations
- temperature-difference semantics
- complete production unit registry
- calibration-specific validation envelopes

## Verification Gate

DOMAIN-0001 passes only when:

1. Python source compiles.
2. pytest passes.
3. Ruff lint passes.
4. Ruff formatting verification passes.
5. all generated files are UTF-8 without BOM.
6. Git shows no virtual-environment or generated cache content.
'@

Write-Utf8NoBomFile `
    -Path "$Repo\docs\build-book\DOMAIN-0001-canonical-engineering-primitives.md" `
    -Content $BuildBook


# ============================================================
# Verification
# ============================================================

Write-Host ""
Write-Host "Formatting generated Python source..." -ForegroundColor Yellow

$GeneratedPythonPaths = @(
    "$Repo\src\standailone\domain",
    "$Repo\tests\unit\domain"
)

& $VenvPython -m ruff format @GeneratedPythonPaths

if ($LASTEXITCODE -ne 0) {
    throw "Ruff formatting of generated Python source failed."
}

Write-Host "Generated Python formatting PASS." -ForegroundColor Green

Write-Host ""
Write-Host "Running Python compile validation..." -ForegroundColor Yellow

& $VenvPython -m compileall -q "$Repo\src\standailone\domain"

if ($LASTEXITCODE -ne 0) {
    throw "Python compile validation failed."
}

Write-Host "Python compile validation PASS." -ForegroundColor Green

$RequiredFiles = @(
    "$Repo\src\standailone\domain\__init__.py",
    "$Repo\src\standailone\domain\errors.py",
    "$Repo\src\standailone\domain\primitives.py",
    "$Repo\src\standailone\domain\units.py",
    "$Repo\src\standailone\domain\quantities.py",
    "$Repo\src\standailone\domain\evidence.py",
    "$Repo\src\standailone\domain\results.py",
    "$Repo\tests\unit\domain\test_primitives.py",
    "$Repo\tests\unit\domain\test_units_and_quantities.py",
    "$Repo\tests\unit\domain\test_results.py",
    "$Repo\docs\adr\ADR-0003-canonical-engineering-semantics.md",
    "$Repo\docs\build-book\DOMAIN-0001-canonical-engineering-primitives.md"
)

$MissingFiles = @(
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
Write-Host "Missing files:  $($MissingFiles.Count)"
Write-Host "BOM failures:   $($BomFailures.Count)"

$FoundationPassed = (
    $MissingFiles.Count -eq 0 -and
    $BomFailures.Count -eq 0
)

Write-Host ""

if ($FoundationPassed) {
    Write-Host "DOMAIN-0001 FILE GENERATION: PASS" -ForegroundColor Green
}

if (-not $FoundationPassed) {
    Write-Host "DOMAIN-0001 FILE GENERATION: FAIL" -ForegroundColor Red
    throw "DOMAIN-0001 generation verification failed."
}

Write-Host ""
Write-Host "Git status:" -ForegroundColor Cyan
git status --short

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan