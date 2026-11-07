"""Tests for automotive semantic quantity definitions."""

from standailone.domain.automotive_quantities import (
    ACCELERATOR_POSITION,
    AIR_MASS_FLOW,
    AUTOMOTIVE_QUANTITIES,
    BOOST_GAUGE_PRESSURE,
    ENGINE_SPEED,
    EQUIVALENCE_RATIO,
    FUEL_MASS_FLOW,
    FUEL_RAIL_PRESSURE,
    LAMBDA,
    MANIFOLD_ABSOLUTE_PRESSURE,
    THROTTLE_POSITION,
)
from standailone.domain.semantic_types import QuantitySemanticStatus
from standailone.domain.units import PressureReference


def test_quantity_ids_are_unique() -> None:
    definitions = tuple(AUTOMOTIVE_QUANTITIES.values())
    ids = tuple(item.quantity_id for item in definitions)

    assert len(ids) == len(set(ids))


def test_engine_speed_uses_rpm_for_display() -> None:
    assert ENGINE_SPEED.preferred_display_unit.symbol == "rpm"


def test_map_is_absolute_pressure() -> None:
    assert MANIFOLD_ABSOLUTE_PRESSURE.pressure_reference is PressureReference.ABSOLUTE


def test_boost_is_gauge_pressure() -> None:
    assert BOOST_GAUGE_PRESSURE.pressure_reference is PressureReference.GAUGE


def test_fuel_rail_pressure_requires_reference_definition() -> None:
    assert FUEL_RAIL_PRESSURE.semantic_status is QuantitySemanticStatus.REQUIRES_REFERENCE


def test_lambda_and_equivalence_ratio_are_semantically_distinct() -> None:
    assert LAMBDA.quantity_id != EQUIVALENCE_RATIO.quantity_id


def test_throttle_and_accelerator_are_semantically_distinct() -> None:
    assert THROTTLE_POSITION.quantity_id != ACCELERATOR_POSITION.quantity_id


def test_air_and_fuel_mass_flow_are_semantically_distinct() -> None:
    assert AIR_MASS_FLOW.quantity_id != FUEL_MASS_FLOW.quantity_id
