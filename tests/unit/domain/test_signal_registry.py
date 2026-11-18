from dataclasses import FrozenInstanceError

import pytest

from standailone.domain import (
    EngineeringIdentifier,
    FrozenSignalRegistry,
    InvalidSignalError,
    SignalDefinition,
    SignalRegistry,
    SignalRegistrySnapshot,
)
from standailone.domain.automotive_quantities import ENGINE_SPEED, VEHICLE_SPEED


def make_signal(value: str, quantity_id=ENGINE_SPEED.quantity_id):
    return SignalDefinition(EngineeringIdentifier("signal", value), quantity_id)


def test_registry_registers_and_gets_signal():
    registry = SignalRegistry()
    signal = make_signal("engine_speed.measured")
    registry.register(signal)
    assert registry.get(signal.signal_id) is signal


def test_registry_rejects_duplicate_identity():
    registry = SignalRegistry()
    registry.register(make_signal("engine_speed.measured"))
    with pytest.raises(InvalidSignalError):
        registry.register(make_signal("engine_speed.measured"))


def test_registry_rejects_unknown_identity():
    registry = SignalRegistry()
    with pytest.raises(InvalidSignalError):
        registry.get(EngineeringIdentifier("signal", "missing"))


def test_registry_contains_and_length():
    registry = SignalRegistry()
    signal = make_signal("engine_speed.measured")
    registry.register(signal)
    assert signal.signal_id in registry
    assert registry.contains(signal.signal_id)
    assert len(registry) == 1


def test_snapshot_is_deterministic():
    a = make_signal("a", VEHICLE_SPEED.quantity_id)
    b = make_signal("b")
    first = SignalRegistry()
    second = SignalRegistry()
    for signal in (b, a):
        first.register(signal)
    for signal in (a, b):
        second.register(signal)
    assert first.snapshot() == second.snapshot()
    assert first.snapshot().signals == (a, b)


def test_snapshot_is_frozen():
    snapshot = SignalRegistrySnapshot(signals=(make_signal("a"),))
    with pytest.raises(FrozenInstanceError):
        snapshot.signals = ()


def test_frozen_registry_is_independent_of_later_mutation():
    mutable = SignalRegistry()
    a = make_signal("a")
    mutable.register(a)
    frozen = FrozenSignalRegistry.from_registry(mutable)
    mutable.register(make_signal("b"))
    assert frozen.ids() == (a.signal_id,)
    assert len(frozen) == 1


def test_frozen_registry_iteration_and_ids_are_deterministic():
    mutable = SignalRegistry()
    b = make_signal("b")
    a = make_signal("a", VEHICLE_SPEED.quantity_id)
    mutable.register(b)
    mutable.register(a)
    frozen = FrozenSignalRegistry.from_registry(mutable)
    assert tuple(frozen) == (a, b)
    assert frozen.ids() == (a.signal_id, b.signal_id)
    assert frozen.get(a.signal_id) is a


def test_frozen_registry_rejects_unknown_signal():
    frozen = FrozenSignalRegistry.from_registry(SignalRegistry())
    with pytest.raises(InvalidSignalError):
        frozen.get(EngineeringIdentifier("signal", "missing"))
