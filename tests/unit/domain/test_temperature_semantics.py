"""Tests for absolute and differential temperature semantics."""

from standailone.domain.automotive_quantities import (
    COOLANT_TEMPERATURE,
    INTAKE_AIR_TEMPERATURE,
)
from standailone.domain.automotive_units import (
    DEGREE_CELSIUS,
    DELTA_DEGREE_CELSIUS,
)
from standailone.domain.semantic_types import TemperatureSemantic


def test_coolant_temperature_is_absolute() -> None:
    assert COOLANT_TEMPERATURE.temperature_semantic is TemperatureSemantic.ABSOLUTE


def test_intake_air_temperature_is_absolute() -> None:
    assert INTAKE_AIR_TEMPERATURE.temperature_semantic is TemperatureSemantic.ABSOLUTE


def test_absolute_and_delta_celsius_are_distinct_units() -> None:
    assert DEGREE_CELSIUS.unit_id != DELTA_DEGREE_CELSIUS.unit_id
    assert DEGREE_CELSIUS.offset_to_canonical != (DELTA_DEGREE_CELSIUS.offset_to_canonical)
