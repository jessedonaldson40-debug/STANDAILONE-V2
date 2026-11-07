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
        InductionConfiguration(
            fact(InductionType.TURBOCHARGED), fact(ChargeCoolingType.AIR_TO_AIR)
        ),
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
