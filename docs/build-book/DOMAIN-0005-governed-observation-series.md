# DOMAIN-0005: Governed Observation Series

DOMAIN-0005 introduces transport-independent temporal collection semantics for governed SignalObservation objects.

## Baseline

DOMAIN-0005 begins from the independently validated DOMAIN-0004 artifact.

Baseline regression suite: 131 passing tests.

All existing tests must continue to pass.

## Contracts

DOMAIN-0005 will introduce the minimum contracts necessary for:

- explicit clock-domain identity;
- immutable homogeneous observation sequences;
- deterministic sequence semantics;
- preservation of duplicate timestamps;
- controlled handling of out-of-order observations;
- derived staleness evaluation;
- deterministic temporal inspection without modification of source observations.

## Existing Contracts Reused

- EngineeringIdentifier
- EngineeringResult
- SignalDefinition
- SignalObservation
- ValidityState

EngineeringResult.observed_at remains the authoritative observation timestamp.

DOMAIN-0005 must not create a duplicate measurement timestamp.

## Core Invariants

1. Raw observations remain immutable.
2. Sequence construction does not alter EngineeringResult.
3. A homogeneous sequence contains exactly one signal identity.
4. Quantity identity consistency follows exact signal and result identity contracts.
5. Equal timestamps are permitted.
6. Equal timestamps do not imply duplicate engineering evidence.
7. Input observations are never silently discarded.
8. Ordering behavior must be deterministic.
9. Clock domains must not imply synchronization that has not been established.
10. Staleness requires explicit policy context.
11. Staleness evaluation must not mutate source validity.
12. Missing samples are not represented by fabricated observations.

## Boundaries

DOMAIN-0005 contains no transport encoding, storage format, filtering, interpolation, resampling, simulation solver, calibration decision, diagnostic protocol, or AI recommendation logic.

## Error Contract

DOMAIN-0005 may introduce InvalidObservationSequenceError for violations of observation-series invariants.

Existing DOMAIN-0001 through DOMAIN-0004 exceptions remain unchanged unless a separately justified architectural change is approved.

## Validation

The DOMAIN-0004 baseline is 131 passing tests.

DOMAIN-0005 acceptance requires:

- all baseline tests passing;
- all new DOMAIN-0005 tests passing;
- Ruff lint passing;
- Ruff format verification passing;
- deterministic behavior demonstrated by unit tests;
- no transport or persistence concerns introduced into domain contracts.

## Deferred

- Multisignal synchronized frames.
- Cross-clock synchronization.
- Clock drift correction.
- High-rate optimized storage.
- Resampling.
- Interpolation.
- Gap filling.
- Transport mappings.
- File-format mappings.
- Simulation execution semantics.

## Initial Public API

The initial implementation is limited to:

- ClockDomain
- SequencedObservation
- ObservationSequence
- StalenessPolicy
- evaluate_staleness
- InvalidObservationSequenceError

ObservationSequence uses explicit nonnegative sequence indices for deterministic ordering.

Sequence indices must be unique and strictly increasing in supplied tuple order.

Observation timestamps are preserved exactly and are not used to silently reorder the sequence.

An empty ObservationSequence is permitted.

Staleness evaluation returns:

- true when the observation age exceeds the policy threshold;
- false when it does not;
- no determination when observed_at is absent.

The implementation must not modify EngineeringResult, SignalObservation, or their validity state.

## Hardened Temporal Evaluation

Reference times earlier than observed_at are rejected for staleness evaluation.

A negative observation age is not interpreted as fresh data.

The source SignalObservation and EngineeringResult remain unchanged.

## Acceptance Result

DOMAIN-0005 passed implementation validation.

- Original regression baseline: 131 tests.
- Final collected test count: 163 tests.
- Ruff lint: passed.
- Ruff formatting: passed.
- Fresh-artifact verification: required before canonical release.
