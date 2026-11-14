$ErrorActionPreference = "Stop"

$Repo = "C:\StandAIlone\repositories\standailone-v2"
Set-Location $Repo

if ((git status --short)) {
    throw "Working tree is not clean. Commit or stash changes before DOMAIN-0004 setup."
}

$head = (git rev-parse HEAD).Trim()
$expected = "25ef6e2c9ad6ed1a51c7c5b463ce805d390cb1cf"
if ($head -ne $expected) {
    throw "Expected baseline $expected but found $head."
}

function Write-Utf8File {
    param([string]$Path, [string]$Content)
    $parent = Split-Path -Parent $Path
    if ($parent) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
}

$signals = @'
"""Canonical transport-independent signal definitions and observations."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.domain.errors import (
    InvalidSignalError,
    InvalidSignalObservationError,
)
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.results import EngineeringResult


@dataclass(frozen=True, slots=True)
class SignalDefinition:
    """Immutable identity for a concrete engineering observation channel."""

    signal_id: EngineeringIdentifier
    quantity_id: EngineeringIdentifier
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.signal_id, EngineeringIdentifier):
            raise InvalidSignalError("signal_id must be an EngineeringIdentifier.")
        if not isinstance(self.quantity_id, EngineeringIdentifier):
            raise InvalidSignalError("quantity_id must be an EngineeringIdentifier.")
        if self.signal_id == self.quantity_id:
            raise InvalidSignalError(
                "Signal identity must be distinct from quantity identity."
            )

        if self.description is not None:
            if not isinstance(self.description, str) or not self.description.strip():
                raise InvalidSignalError("Signal description must be nonempty when provided.")
            if self.description != self.description.strip():
                raise InvalidSignalError("Signal description must be trimmed.")


@dataclass(frozen=True, slots=True)
class SignalObservation:
    """Validated association between a signal and an engineering result."""

    signal: SignalDefinition
    result: EngineeringResult

    def __post_init__(self) -> None:
        if not isinstance(self.signal, SignalDefinition):
            raise InvalidSignalObservationError("signal must be a SignalDefinition.")
        if not isinstance(self.result, EngineeringResult):
            raise InvalidSignalObservationError("result must be an EngineeringResult.")
        if self.signal.quantity_id != self.result.quantity_id:
            raise InvalidSignalObservationError(
                "Signal and result quantity identities must match exactly."
            )
'@
Write-Utf8File "$Repo\src\standailone\domain\signals.py" $signals

$registry = @'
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
'@
Write-Utf8File "$Repo\src\standailone\domain\signal_registry.py" $registry

$testsSignals = @'
from dataclasses import FrozenInstanceError, fields
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from standailone.domain import (
    EngineeringIdentifier,
    EngineeringResult,
    InvalidSignalError,
    InvalidSignalObservationError,
    ProvenanceKind,
    QuantityValue,
    SignalDefinition,
    SignalObservation,
    ValidityState,
)
from standailone.domain.automotive_quantities import (
    ENGINE_SPEED,
    MANIFOLD_ABSOLUTE_PRESSURE,
)
from standailone.domain.automotive_units import KILOPASCAL, REVOLUTION_PER_MINUTE


def signal_id(value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier("signal", value)


def result_for(quantity_id, value):
    return EngineeringResult(
        result_id=EngineeringIdentifier("result", "test"),
        quantity_id=quantity_id,
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.VALID,
        created_at=datetime.now(UTC),
        observed_at=datetime.now(UTC),
        value=value,
    )


def test_signal_definition_accepts_stable_identities():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    assert signal.quantity_id == ENGINE_SPEED.quantity_id


def test_signal_definition_is_frozen():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    with pytest.raises(FrozenInstanceError):
        signal.description = "changed"


@pytest.mark.parametrize("description", ["", " ", " leading", "trailing "])
def test_signal_description_must_be_nonempty_and_trimmed(description):
    with pytest.raises(InvalidSignalError):
        SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id, description)


def test_signal_and_quantity_identity_must_be_distinct():
    identity = ENGINE_SPEED.quantity_id
    with pytest.raises(InvalidSignalError):
        SignalDefinition(identity, identity)


def test_distinct_signals_can_reference_same_quantity():
    measured = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    requested = SignalDefinition(signal_id("engine_speed.requested"), ENGINE_SPEED.quantity_id)
    assert measured.signal_id != requested.signal_id
    assert measured.quantity_id == requested.quantity_id


def test_signal_definition_has_no_runtime_or_transport_fields():
    names = {field.name for field in fields(SignalDefinition)}
    forbidden = {
        "value", "provenance", "validity", "created_at", "observed_at",
        "evidence", "confidence", "uncertainty", "can_id", "pid", "did",
        "ecu_address", "scale", "offset", "byte_order",
    }
    assert names == {"signal_id", "quantity_id", "description"}
    assert names.isdisjoint(forbidden)


def test_compatible_signal_observation_is_accepted():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("3500"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    assert observation.signal is signal
    assert observation.result is result


def test_quantity_identity_mismatch_is_rejected_even_when_both_are_valid():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        MANIFOLD_ABSOLUTE_PRESSURE.quantity_id,
        QuantityValue(Decimal("100"), KILOPASCAL),
    )
    with pytest.raises(InvalidSignalObservationError):
        SignalObservation(signal, result)


def test_zero_value_remains_valid():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("0"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    assert observation.result.value.magnitude == 0
    assert observation.result.validity is ValidityState.VALID


def test_unavailable_result_does_not_fabricate_value():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = EngineeringResult(
        result_id=EngineeringIdentifier("result", "unavailable"),
        quantity_id=ENGINE_SPEED.quantity_id,
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.UNAVAILABLE,
        created_at=datetime.now(UTC),
    )
    observation = SignalObservation(signal, result)
    assert observation.result.value is None


def test_signal_observation_is_frozen():
    signal = SignalDefinition(signal_id("engine_speed.measured"), ENGINE_SPEED.quantity_id)
    result = result_for(
        ENGINE_SPEED.quantity_id,
        QuantityValue(Decimal("3500"), REVOLUTION_PER_MINUTE),
    )
    observation = SignalObservation(signal, result)
    with pytest.raises(FrozenInstanceError):
        observation.signal = signal
'@
Write-Utf8File "$Repo\tests\unit\domain\test_signals.py" $testsSignals

$testsRegistry = @'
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
'@
Write-Utf8File "$Repo\tests\unit\domain\test_signal_registry.py" $testsRegistry

# Append errors only if not already present.
$errorsPath = "$Repo\src\standailone\domain\errors.py"
$errorsText = Get-Content -LiteralPath $errorsPath -Raw
if ($errorsText -notmatch "class InvalidSignalError") {
    Add-Content -LiteralPath $errorsPath -Encoding utf8 -Value @'


class InvalidSignalError(DomainError):
    """Raised when a signal definition or registration violates invariants."""


class InvalidSignalObservationError(DomainError):
    """Raised when a signal-result association violates invariants."""
'@
}

# Update public exports using a controlled Python edit.
$edit = @'
from pathlib import Path

path = Path(r"C:\StandAIlone\repositories\standailone-v2\src\standailone\domain\__init__.py")
text = path.read_text(encoding="utf-8")

text = text.replace(
    "    InvalidResultStateError,\n",
    "    InvalidResultStateError,\n    InvalidSignalError,\n    InvalidSignalObservationError,\n",
)

anchor = "from standailone.domain.results import EngineeringResult\n"
addition = (
    "from standailone.domain.signal_registry import (\n"
    "    FrozenSignalRegistry,\n"
    "    SignalRegistry,\n"
    "    SignalRegistrySnapshot,\n"
    ")\n"
    "from standailone.domain.signals import SignalDefinition, SignalObservation\n"
)
if addition not in text:
    text = text.replace(anchor, anchor + addition)

exports = [
    "FrozenSignalRegistry",
    "InvalidSignalError",
    "InvalidSignalObservationError",
    "SignalDefinition",
    "SignalObservation",
    "SignalRegistry",
    "SignalRegistrySnapshot",
]
for name in exports:
    token = f'    "{name}",\n'
    if token not in text:
        text = text.replace("]\n", token + "]\n", 1)

path.write_text(text, encoding="utf-8")
'@
$edit | & python -

$adr = @'
# ADR-0006: Governed Signal Semantics and Engineering Observations

## Status
Accepted for DOMAIN-0004 implementation.

## Context
StandAIlone requires transport-independent identities for concrete observation channels while preserving existing canonical quantity, result, provenance, validity, evidence, confidence, uncertainty, timestamp, unit, and dimensional contracts.

The domain currently has both `QuantitySpecification` and `AutomotiveQuantityDefinition`. Both expose canonical `quantity_id` values but are not interchangeable. DOMAIN-0004 must not introduce a third quantity-definition abstraction.

## Decision
Introduce `SignalDefinition` with `signal_id`, `quantity_id`, and optional descriptive metadata. A signal identifies a concrete channel, location, role, or instance; the referenced quantity identifies the canonical engineering concept.

Introduce `SignalObservation` as immutable composition of a `SignalDefinition` and `EngineeringResult`. Association requires exact quantity-identity equality. Dimensional equality alone is insufficient.

Do not modify `EngineeringResult`. Not every engineering result is a signal observation.

Introduce mutable, snapshot, and frozen signal registries with deterministic ordering by identifier namespace and value. Initial registries support canonical IDs only; source-specific aliases are deferred.

## Reused contracts
- `EngineeringIdentifier` for signal and quantity identity.
- `EngineeringResult` for value, provenance, validity, timestamps, evidence, parent traceability, confidence, uncertainty, assumptions, and notes.
- Existing quantity definitions for engineering semantics.
- Existing unit and dimension contracts for physical behavior.

## Prohibited duplication
Signal contracts shall not redefine values, units, dimensions, bounds, pressure references, temperature semantics, provenance, validity, timestamps, evidence, confidence, uncertainty, or transport encoding.

## Transport boundary
CAN IDs, OBD PIDs, UDS DIDs, ECU addresses, byte order, bit layout, scale, offset, acquisition hardware, storage columns, and logging aliases belong to adapter or integration layers.

## Consequences
Multiple concrete signals may reference one quantity identity. A result may exist without a signal association. Signal observations remain self-validating without global registry state. Quantity-catalog existence and value-to-quantity validation remain separate concerns.

## Deferred
- Unified quantity-definition protocol or registry.
- Source-qualified aliases.
- High-rate sample containers.
- Clock-domain and sequence semantics.
- Staleness policy.
- Transport mappings.
'@
Write-Utf8File "$Repo\docs\adr\ADR-0006-governed-signal-semantics-and-engineering-observations.md" $adr

$buildBook = @'
# DOMAIN-0004: Governed Signal Semantics

DOMAIN-0004 introduces transport-independent signal identities, immutable signal-result associations, and deterministic signal registries.

## Contracts
- `SignalDefinition`: concrete signal identity plus canonical quantity identity.
- `SignalObservation`: exact quantity-identity association between a signal and `EngineeringResult`.
- `SignalRegistry`: controlled mutable registration.
- `SignalRegistrySnapshot`: deterministic immutable registry state.
- `FrozenSignalRegistry`: read-only registry projection.

## Boundaries
DOMAIN-0004 does not redefine quantity physics or result governance and does not contain transport metadata.

## Validation
Run `python -m pytest -v`. The pre-DOMAIN-0004 baseline is 108 passing tests; all baseline and new tests must pass.
'@
Write-Utf8File "$Repo\docs\build-book\DOMAIN-0004-governed-signal-semantics.md" $buildBook

Write-Host "`nDOMAIN-0004 files written. Running tests..." -ForegroundColor Cyan
& .\.venv-validation\Scripts\python.exe -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "DOMAIN-0004 tests failed." }

Write-Host "`nReview:" -ForegroundColor Cyan
git status --short
git diff --check
git diff --stat
