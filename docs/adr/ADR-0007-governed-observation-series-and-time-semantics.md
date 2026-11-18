# ADR-0007: Governed Observation Series and Time Semantics

## Status

Accepted after DOMAIN-0005 implementation and validation.

## Context

DOMAIN-0004 established transport-independent SignalDefinition and SignalObservation contracts.

SignalObservation associates one SignalDefinition with one EngineeringResult. EngineeringResult already owns the optional timezone-aware observed_at timestamp representing observation time.

StandAIlone now requires deterministic contracts for ordered collections of observations without introducing transport metadata, storage formats, analysis algorithms, or artificial synchronization assumptions.

High-rate sample containers, clock-domain semantics, sequence semantics, and staleness policy were explicitly deferred by ADR-0006.

## Decision

DOMAIN-0005 introduces governed temporal observation contracts around the existing SignalObservation abstraction.

EngineeringResult.observed_at remains the authoritative observation timestamp. DOMAIN-0005 shall not introduce a second competing observation-time field.

Sequence order and observation time are separate concepts. Equal timestamps do not imply duplicate observations, and sequence order shall not be inferred solely from timestamps.

Introduce an explicit clock-domain identity so observations may declare the timing domain in which ordering or synchronization claims are meaningful.

A clock-domain association does not establish synchronization between different clock domains.

Introduce an immutable observation-sequence representation for observations belonging to one concrete signal identity.

All observations in a homogeneous signal sequence shall reference exactly the same signal_id and quantity_id.

Sequence construction shall preserve the supplied observations and shall not mutate EngineeringResult, SignalObservation, provenance, evidence, uncertainty, confidence, validity, or timestamps.

DOMAIN-0005 shall provide deterministic ordering semantics when sufficient ordering information exists.

Duplicate timestamps are permitted. Timestamp equality alone shall not cause observations to be discarded, merged, or overwritten.

Out-of-order input shall not result in silent mutation or loss of observations.

Staleness is a policy evaluation relative to a reference time and threshold. Evaluating staleness shall not silently rewrite the validity state of the underlying immutable EngineeringResult.

Missing intervals or temporal gaps shall initially be derived conditions. DOMAIN-0005 shall not create synthetic SignalObservation objects to represent missing measurements.

## Reused Contracts

- EngineeringIdentifier for stable domain identity.
- SignalDefinition for concrete signal identity.
- SignalObservation for signal-to-result association.
- EngineeringResult for value, provenance, validity, observation time, evidence, confidence, uncertainty, assumptions, notes, and parent traceability.
- Existing quantity, unit, and physical-dimension contracts.

## Required Invariants

- Observation sequences are immutable once constructed.
- Every observation in a homogeneous sequence has the same signal identity.
- Every observation therefore has the same canonical quantity identity.
- Sequence metadata cannot redefine observation values or engineering-result metadata.
- observed_at values, when used for temporal ordering, must already satisfy EngineeringResult timezone-awareness requirements.
- Equal observed_at values remain valid.
- No cross-clock synchronization may be inferred solely from timestamp representation.
- No observation may be discarded merely because another observation has the same timestamp.

## Staleness

Staleness evaluation requires an explicit reference time and explicit policy or threshold.

Absence of an observation timestamp prevents timestamp-based staleness determination.

Staleness evaluation produces a derived determination and does not mutate the source EngineeringResult.

## Transport Boundary

DOMAIN-0005 shall not contain:

- CAN identifiers
- OBD PIDs
- UDS DIDs
- ECU addresses
- byte or bit layout
- byte order
- transport scaling or offsets
- acquisition hardware configuration
- logging aliases
- storage-column mappings

Those concerns belong to communications, adapter, integration, or storage layers.

## Analysis Boundary

DOMAIN-0005 shall not implement filtering, interpolation, smoothing, resampling, statistical analysis, frequency-domain analysis, or model fitting.

Those concerns belong to analysis or model layers.

## Simulation Boundary

DOMAIN-0005 shall not implement simulation stepping, solver integration, model execution, or synthetic physical behavior.

Simulation may consume DOMAIN-0005 contracts later.

## Storage Boundary

DOMAIN-0005 shall not make CSV, MDF, Parquet, database, serialization, or persistence formats part of the domain contract.

## Deferred

- Cross-clock synchronization and clock correlation.
- Clock drift estimation.
- Transport timestamp mapping.
- High-performance numerical array storage.
- Resampling and interpolation.
- Gap filling.
- Source-qualified aliases.
- Persistent time-series formats.
- Multisignal synchronized frames.
- Simulation-specific sample containers.
- Analysis-specific windowing.


## Initial API Contract

DOMAIN-0005 initially introduces four public contracts.

### ClockDomain

An immutable identity describing the clock domain associated with a sequence.

Required fields:

- clock_id: EngineeringIdentifier
- description: optional trimmed nonempty string

ClockDomain identifies a timing domain only. It does not prove synchronization, accuracy, resolution, drift, or correlation with another clock.

### SequencedObservation

An immutable association between:

- sequence_index: nonnegative integer
- observation: SignalObservation

The sequence index expresses deterministic order within one governed sequence. It does not redefine EngineeringResult.observed_at and does not imply transport frame numbering.

Sequence indices must be unique and strictly increasing in an ObservationSequence.

### ObservationSequence

An immutable homogeneous collection containing:

- sequence_id: EngineeringIdentifier
- signal: SignalDefinition
- clock_domain: ClockDomain
- observations: tuple of SequencedObservation

Every contained observation must reference exactly the declared signal identity and quantity identity.

The supplied tuple order is authoritative and must agree with strictly increasing sequence indices.

Observation timestamps may be equal, increasing, absent, or out of timestamp order. Construction shall not silently sort, overwrite, merge, or discard observations.

An empty sequence is permitted because it can represent a defined acquisition stream for which no observations are available.

### StalenessPolicy

An immutable policy containing:

- maximum_age: datetime.timedelta

maximum_age must be nonnegative.

Staleness evaluation requires:

- a SignalObservation;
- an explicit timezone-aware reference time;
- an explicit StalenessPolicy.

Evaluation returns a derived boolean determination and never modifies EngineeringResult.validity.

If EngineeringResult.observed_at is absent, timestamp-based staleness cannot be determined and evaluation returns no determination rather than guessing.

A reference time earlier than EngineeringResult.observed_at is contradictory evaluation context and is rejected.
## Deterministic Ordering

Sequence order is determined only by sequence_index.

observed_at remains engineering observation time and is not used as an implicit substitute for sequence order.

Equal timestamps are valid.

Timestamp order and sequence order may differ without invalidating the sequence because acquisition order and physical observation time are separate facts.

## Initial Public Surface

The initial public surface is limited to:

- ClockDomain
- SequencedObservation
- ObservationSequence
- StalenessPolicy
- evaluate_staleness
- InvalidObservationSequenceError

No mutable sequence builder, registry, multisignal frame, transport mapping, persistence adapter, interpolation function, or resampling operation is included in DOMAIN-0005.

## Future-Dated Observation Evaluation

A reference time earlier than observed_at is contradictory for age evaluation.

DOMAIN-0005 rejects that evaluation context rather than treating a negative age as non-stale.

This does not invalidate or mutate the source observation. It only rejects the requested staleness evaluation.


