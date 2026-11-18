"""Deterministic registries for canonical signal definitions."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from types import MappingProxyType

from standailone.domain.errors import InvalidSignalError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.signals import SignalDefinition


@dataclass(frozen=True, slots=True)
class SignalRegistrySnapshot:
    """Deterministic immutable snapshot of signal-registry state."""

    signals: tuple[SignalDefinition, ...]


class SignalRegistry:
    """Mutable registry keyed by canonical signal identity."""

    def __init__(self) -> None:
        self._signals: dict[EngineeringIdentifier, SignalDefinition] = {}

    def register(self, signal: SignalDefinition) -> None:
        if not isinstance(signal, SignalDefinition):
            raise InvalidSignalError("Only SignalDefinition instances may be registered.")
        if signal.signal_id in self._signals:
            raise InvalidSignalError(f"Duplicate signal ID: {signal.signal_id}")
        self._signals[signal.signal_id] = signal

    def get(self, signal_id: EngineeringIdentifier) -> SignalDefinition:
        try:
            return self._signals[signal_id]
        except KeyError as error:
            raise InvalidSignalError(f"Unknown signal ID: {signal_id}") from error

    def contains(self, signal_id: EngineeringIdentifier) -> bool:
        return signal_id in self._signals

    def snapshot(self) -> SignalRegistrySnapshot:
        return SignalRegistrySnapshot(
            signals=tuple(
                self._signals[key]
                for key in sorted(
                    self._signals,
                    key=lambda item: (item.namespace, item.value),
                )
            )
        )

    def __contains__(self, signal_id: object) -> bool:
        return signal_id in self._signals

    def __len__(self) -> int:
        return len(self._signals)


class FrozenSignalRegistry:
    """Read-only snapshot of a validated mutable SignalRegistry."""

    __slots__ = ("_signals",)

    def __init__(self, signals: dict[EngineeringIdentifier, SignalDefinition]) -> None:
        self._signals = MappingProxyType(dict(signals))

    @classmethod
    def from_registry(cls, registry: SignalRegistry) -> FrozenSignalRegistry:
        snapshot = registry.snapshot()
        return cls(signals={signal.signal_id: signal for signal in snapshot.signals})

    def get(self, signal_id: EngineeringIdentifier) -> SignalDefinition:
        try:
            return self._signals[signal_id]
        except KeyError as error:
            raise InvalidSignalError(f"Unknown signal ID: {signal_id}") from error

    def contains(self, signal_id: EngineeringIdentifier) -> bool:
        return signal_id in self._signals

    def signals(self) -> tuple[SignalDefinition, ...]:
        return tuple(
            self._signals[key]
            for key in sorted(
                self._signals,
                key=lambda item: (item.namespace, item.value),
            )
        )

    def ids(self) -> tuple[EngineeringIdentifier, ...]:
        return tuple(signal.signal_id for signal in self.signals())

    def __contains__(self, signal_id: object) -> bool:
        return signal_id in self._signals

    def __iter__(self) -> Iterable[SignalDefinition]:
        return iter(self.signals())

    def __len__(self) -> int:
        return len(self._signals)
