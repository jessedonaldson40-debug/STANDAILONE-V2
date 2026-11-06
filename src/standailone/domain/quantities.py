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
            raise InvalidQuantityError("Boolean values cannot be quantity magnitudes.")

        try:
            magnitude = to_decimal(self.magnitude)
        except Exception as error:
            raise InvalidQuantityError(f"Invalid quantity magnitude: {self.magnitude!r}") from error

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
            raise DimensionMismatchError("Cannot add quantities with different dimensions.")

        converted = other.convert_to(self.unit)
        return QuantityValue(
            magnitude=self.magnitude + converted.magnitude,
            unit=self.unit,
        )

    def __sub__(self, other: QuantityValue) -> QuantityValue:
        if not isinstance(other, QuantityValue):
            return NotImplemented

        if self.dimension != other.dimension:
            raise DimensionMismatchError("Cannot subtract quantities with different dimensions.")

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
            raise DimensionMismatchError("Canonical unit dimension does not match specification.")

        if self.minimum is not None and self.minimum.dimension != self.dimension:
            raise DimensionMismatchError("Minimum bound has an incompatible dimension.")

        if self.maximum is not None and self.maximum.dimension != self.dimension:
            raise DimensionMismatchError("Maximum bound has an incompatible dimension.")

        if self.minimum is not None and self.maximum is not None:
            minimum = self.minimum.convert_to(self.canonical_unit)
            maximum = self.maximum.convert_to(self.canonical_unit)

            if minimum.magnitude > maximum.magnitude:
                raise InvalidQuantityError("Quantity minimum cannot exceed quantity maximum.")
