"""Tests for deterministic immutable UnitRegistry snapshots."""

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from standailone.domain import (
    PRESSURE,
    EngineeringIdentifier,
    UnitDefinition,
    UnitRegistry,
)

PASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "pascal"),
    symbol="Pa",
    dimension=PRESSURE,
)

KILOPASCAL = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "kilopascal"),
    symbol="kPa",
    dimension=PRESSURE,
    scale_to_canonical=Decimal("1000"),
)


def test_equivalent_registries_produce_identical_snapshots() -> None:
    first = UnitRegistry()
    first.register(KILOPASCAL, aliases=("kPa", "kilopascal"))
    first.register(PASCAL, aliases=("Pa", "pascal"))

    second = UnitRegistry()
    second.register(PASCAL, aliases=("pascal", "Pa"))
    second.register(KILOPASCAL, aliases=("kilopascal", "kPa"))

    assert first.snapshot() == second.snapshot()


def test_snapshot_orders_units_by_stable_identifier() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)
    registry.register(KILOPASCAL)

    snapshot = registry.snapshot()

    assert tuple(unit.unit_id for unit in snapshot.units) == (
        KILOPASCAL.unit_id,
        PASCAL.unit_id,
    )


def test_snapshot_orders_aliases_deterministically() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL, aliases=("pascal", "Pa"))

    snapshot = registry.snapshot()

    assert snapshot.aliases == (
        ("Pa", PASCAL.unit_id),
        ("pascal", PASCAL.unit_id),
    )


def test_snapshot_does_not_change_after_registry_mutation() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    registry.register(KILOPASCAL)

    assert tuple(unit.unit_id for unit in snapshot.units) == (PASCAL.unit_id,)


def test_snapshot_collections_are_immutable_tuples() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    assert isinstance(snapshot.units, tuple)
    assert isinstance(snapshot.aliases, tuple)


def test_snapshot_dataclass_is_frozen() -> None:
    registry = UnitRegistry()
    registry.register(PASCAL)

    snapshot = registry.snapshot()

    with pytest.raises(FrozenInstanceError):
        snapshot.units = ()  # type: ignore[misc]
