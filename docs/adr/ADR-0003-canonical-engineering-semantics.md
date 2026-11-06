# ADR-0003: Canonical Engineering Quantity and Result Semantics

## Status

Proposed

## Context

StandAIlone V2 requires a common engineering language across
measurement, calibration, simulation, diagnostics, analysis,
validation, and intelligence.

Raw numerical values are insufficient because they do not identify:

- physical meaning
- unit
- dimensional compatibility
- derivation
- validity
- evidence
- uncertainty
- assumptions
- observation time

Allowing individual subsystems to define these concepts independently
would create incompatible interpretations and unsafe transformations.

## Decision

StandAIlone V2 adopts immutable canonical contracts for:

- engineering identifiers
- provenance
- validity
- physical dimensions
- units
- quantity values
- quantity specifications
- evidence references
- confidence
- measurement uncertainty
- engineering results

## Quantity Semantics

A quantity value combines:

1. numerical magnitude
2. explicit unit
3. physical dimension through the unit definition

Dimensioned quantities may not omit their units.

Zero is a valid numerical magnitude and is never used as a missing
value sentinel.

NaN is not the general representation of missing, unavailable,
invalid, stale, conflicting, or unevaluated data.

## Unit Semantics

Units convert through a canonical representation:

canonical = scale * source + offset

Only equal physical dimensions are convertible.

Gauge, absolute, and differential pressure semantics are not ordinary
unit aliases. Converting between pressure-reference types requires an
identified reference pressure and is an engineering transformation.

Temperature differences and absolute temperatures require distinct
semantics in a future extension.

## Angle Semantics

StandAIlone explicitly represents angle in the physical-dimension
vector.

This is an automotive-software semantic decision that prevents torque,
energy, rotational position, and angular-velocity values from becoming
silently interchangeable.

## Provenance and Validity

Provenance and validity are orthogonal.

Provenance describes how information was produced.

Validity describes whether information is usable for a stated purpose
and context.

AI_PROPOSED is never equivalent to VERIFIED, APPROVED, SAFE, or VALID.

A newly created AI-proposed result cannot begin in the VALID state.

## Missing and Invalid States

The following states remain distinct:

UNKNOWN
UNAVAILABLE
INVALID
OUTSIDE_ENVELOPE
STALE
CONFLICTING
NOT_EVALUATED

No state is silently converted to zero, false, NaN, or an estimate.

## Immutability

Canonical value objects and engineering results are immutable.

An engineering transformation creates a new result and preserves links
to parent results and evidence.

Display-unit conversion does not mutate the original value.

## Numeric Representation

Decimal is used for semantic scalar contracts, unit definitions,
thresholds, and serialized scalar quantities.

This decision does not require Decimal for internal numerical arrays,
simulation vectors, optimization routines, or signal-processing
implementations.

Numerical subsystems may use validated floating-point representations
internally but must restore domain semantics at public boundaries.

## Confidence and Uncertainty

Confidence and measurement uncertainty are separate concepts.

Confidence requires an identified method and is not interpreted as
probability unless its method explicitly defines that interpretation.

Measurement uncertainty retains physical dimension and cannot be
negative.

Missing uncertainty is represented as absent, not zero.

## Consequences

Positive:

- deterministic unit compatibility
- explicit missingness
- traceable derived results
- safer subsystem boundaries
- explicit AI provenance
- preserved forensic evidence
- common semantics across future subsystems

Costs:

- additional metadata
- additional validation
- more explicit transformations
- greater implementation discipline
- migration effort for external data sources

## Deferred Decisions

DOMAIN-0001 does not yet define:

- serialization format
- persistent database representation
- array-valued quantities
- uncertainty propagation
- logarithmic units
- gauge-to-absolute pressure transformation
- temperature-difference units
- calibration-specific envelopes
- domain approval workflows

These require dedicated architecture decisions.

## Governing Rule

No public calibration, simulation, diagnostic, measurement, or
intelligence interface may expose an unlabeled dimensioned numerical
value where engineering interpretation depends on its unit, provenance,
or validity.
