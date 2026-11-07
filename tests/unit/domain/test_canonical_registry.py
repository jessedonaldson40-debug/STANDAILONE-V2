"""Tests for the read-only canonical automotive unit registry."""

import pytest

from standailone.domain.automotive_units import (
    AUTOMOTIVE_UNITS,
    KILOPASCAL,
    PASCAL,
)
from standailone.domain.errors import InvalidUnitError
from standailone.domain.primitives import EngineeringIdentifier


def test_registry_contains_known_unit() -> None:
    assert AUTOMOTIVE_UNITS.contains(PASCAL.unit_id)


def test_registry_returns_known_unit() -> None:
    assert AUTOMOTIVE_UNITS.get(KILOPASCAL.unit_id) is KILOPASCAL


def test_registry_rejects_unknown_unit() -> None:
    with pytest.raises(InvalidUnitError):
        AUTOMOTIVE_UNITS.get(EngineeringIdentifier("unit", "does_not_exist"))


def test_registry_iteration_is_deterministic() -> None:
    first = tuple(unit.unit_id for unit in AUTOMOTIVE_UNITS)
    second = tuple(unit.unit_id for unit in AUTOMOTIVE_UNITS)

    assert first == second


def test_registry_ids_are_unique() -> None:
    ids = AUTOMOTIVE_UNITS.ids()

    assert len(ids) == len(set(ids))
