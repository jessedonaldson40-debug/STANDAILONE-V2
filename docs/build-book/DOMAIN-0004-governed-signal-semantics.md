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
