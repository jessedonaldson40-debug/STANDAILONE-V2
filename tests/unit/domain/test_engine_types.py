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
