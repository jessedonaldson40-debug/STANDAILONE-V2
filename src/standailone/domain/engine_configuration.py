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
            (item.quantity_id, item.kind, item.direction) for item in self.operating_limits
        )
        if len(keys) != len(set(keys)):
            raise InvalidEngineConfigurationError(
                "Duplicate operating-limit identity within engine configuration."
            )
