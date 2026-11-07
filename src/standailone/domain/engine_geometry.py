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
            raise InvalidEngineGeometryError("Geometric compression ratio must be dimensionless.")
        if ratio.canonical_magnitude() <= 1:
            raise InvalidEngineGeometryError(
                "Geometric compression ratio must be greater than one."
            )
