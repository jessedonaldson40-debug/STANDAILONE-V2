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
            raise InvalidIdentifierError("Identifier value cannot contain surrounding whitespace.")

        if any(character.isspace() for character in self.namespace):
            raise InvalidIdentifierError("Identifier namespace cannot contain whitespace.")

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
                self.thermodynamic_temperature + other.thermodynamic_temperature
            ),
            amount_of_substance=(self.amount_of_substance + other.amount_of_substance),
            luminous_intensity=(self.luminous_intensity + other.luminous_intensity),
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
                self.thermodynamic_temperature - other.thermodynamic_temperature
            ),
            amount_of_substance=(self.amount_of_substance - other.amount_of_substance),
            luminous_intensity=(self.luminous_intensity - other.luminous_intensity),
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
            thermodynamic_temperature=(self.thermodynamic_temperature * exponent),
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
