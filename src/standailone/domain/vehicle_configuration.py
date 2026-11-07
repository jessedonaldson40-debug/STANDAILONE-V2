"""Minimal immutable vehicle configuration shell."""

from dataclasses import dataclass

from standailone.domain.engine_configuration import EngineConfiguration
from standailone.domain.primitives import EngineeringIdentifier


@dataclass(frozen=True, slots=True)
class VehicleConfiguration:
    configuration_id: EngineeringIdentifier
    engine: EngineConfiguration
