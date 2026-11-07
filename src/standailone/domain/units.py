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
            raise InvalidUnitError(f"Value cannot be represented as Decimal: {value!r}") from error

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
            raise InvalidUnitError("Unit symbol cannot contain surrounding whitespace.")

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
            raise AmbiguousUnitError(f"Alias {alias!r} is already assigned to {existing}.")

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

        aliases = tuple((alias, self._aliases[alias]) for alias in sorted(self._aliases))

        return UnitRegistrySnapshot(
            units=units,
            aliases=aliases,
        )
