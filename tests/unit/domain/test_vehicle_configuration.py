"""Tests for the minimal vehicle configuration shell."""

from dataclasses import FrozenInstanceError

import pytest

from standailone.domain.engine_configuration import EngineConfiguration
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.vehicle_configuration import VehicleConfiguration


def test_vehicle_configuration_is_frozen() -> None:
    vehicle = object.__new__(VehicleConfiguration)
    object.__setattr__(
        vehicle, "configuration_id", EngineeringIdentifier("configuration", "vehicle-001")
    )
    object.__setattr__(vehicle, "engine", object.__new__(EngineConfiguration))

    with pytest.raises(FrozenInstanceError):
        vehicle.configuration_id = EngineeringIdentifier("configuration", "other")  # type: ignore[misc]
