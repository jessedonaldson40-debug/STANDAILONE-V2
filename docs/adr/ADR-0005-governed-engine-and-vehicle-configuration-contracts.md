# ADR-0005: Governed Engine and Vehicle Configuration Contracts

## Status

Proposed

## Context

StandAIlone V2 requires a governed representation of physical engine and
vehicle systems used by simulation, diagnostics, calibration analysis,
validation, and future calibration intelligence.

DOMAIN-0001 established canonical engineering primitives. DOMAIN-0002
established automotive units and semantic quantities. DOMAIN-0002B adds
volume as a derived dimension required for engine displacement.

Higher-level engineering models must not accept untyped or unlabeled
configuration scalars. A value such as `86.0` cannot safely represent bore
without unit, dimension, provenance, and evidence context.

## Decision

StandAIlone will represent engine and vehicle configuration using immutable,
compositional domain contracts. Individual configuration assertions use a
generic `ConfigurationFact[T]` contract carrying value, provenance, and
evidence references.

Successful object construction establishes structural consistency only. It
does not establish that the configuration accurately describes a particular
physical engine.

## Configuration Facts

A configuration fact contains:

- a typed value
- provenance
- zero or more evidence references

Provenance belongs to each individual fact, not to the aggregate engine
configuration.

`VERIFIED` facts require evidence. Evidence presence alone is not sufficient
to establish verification; verification remains an explicit classification
assigned after an identified process.

Duplicate evidence identifiers within one fact are rejected.

## Provenance Boundaries

Provenance identifies how an assertion entered or was derived within
StandAIlone. It does not establish correctness, validity, calibration status,
metrological traceability, safety, approval, certification, or fitness for
purpose.

`MEASURED` does not imply SI traceability. `VERIFIED` does not imply
calibration. `AI_PROPOSED` does not imply validity or approval.

## Engine Geometry

Initial geometry contains:

- positive integer cylinder count, with Boolean values rejected
- bore with LENGTH dimension and positive magnitude
- stroke with LENGTH dimension and positive magnitude
- geometric compression ratio with DIMENSIONLESS dimension and magnitude
  greater than one

The field is named `geometric_compression_ratio` to avoid conflation with
effective or dynamic compression ratio.

Bore and stroke may use any compatible registered length unit. Calculations
normalize them through the canonical quantity system.

## Displacement

Displacement is not stored as an independent authoritative geometry field when
bore, stroke, and cylinder count are available.

For a conventional reciprocating engine:

`Vd = N * pi/4 * B^2 * S`

Derived displacement is a new engineering claim with `CALCULATED` provenance.
It must not inherit the provenance classification of its input facts.

## Architecture Classifications

Initial classifications are deliberately constrained:

- engine cycle: FOUR_STROKE, TWO_STROKE
- ignition: SPARK_IGNITION, COMPRESSION_IGNITION
- cylinder arrangement: INLINE, V, FLAT
- induction: NATURALLY_ASPIRATED, TURBOCHARGED, SUPERCHARGED
- charge cooling: NONE, AIR_TO_AIR, AIR_TO_LIQUID
- fuel injection: PORT, DIRECT, DUAL

`DUAL` means combined port and direct injection capability. It does not mean
multiple injection events or multiple injectors of one architecture.

Unspecified topologies are deferred rather than hidden behind ambiguous
`OTHER` values.

## Operating Limits

Operating limits are immutable typed assertions containing:

- semantic quantity identifier
- configuration fact containing the quantity value
- limit kind: MECHANICAL, CALIBRATION, CONTINUOUS, MODEL_VALIDITY
- direction: MINIMUM or MAXIMUM

Duplicate `(quantity_id, kind, direction)` combinations in one engine
configuration are rejected. Different kinds or directions for the same
quantity are permitted.

## Engine Configuration Identity

`EngineConfiguration.configuration_id` identifies a configuration definition,
not necessarily a serialized physical engine asset. Physical asset identity is
deferred.

## Immutability

Configuration facts, geometry, architecture contracts, operating limits,
engine configuration, and vehicle configuration are immutable. Changes create
new state rather than mutating engineering history.

## Standards Posture

Alignment of names or structures with concepts appearing in SAE, ISO, ASAM,
or other standards does not constitute compliance, certification, or approval
under those standards.

## Deferred Work

- metrological traceability chains
- confidence scoring for configuration facts
- physical engine asset identity
- valvetrain and crank-angle event semantics
- fuel chemistry and injector characterization
- forced-induction topology beyond the initial classifications
- sensor transfer functions
- compressor and turbine maps
- drivetrain, tires, vehicle mass, and aerodynamics
- simulation state and calibration maps

## Consequences

Positive consequences include governed model inputs, dimension-safe geometry,
per-fact provenance, evidence retention, deterministic derived geometry, and
clear separation between hardware configuration and operating state.

Costs include additional verbosity, stricter validation, and the requirement
that callers construct governed facts instead of passing loose scalars.

## Governing Rule

No engineering model may require an unlabeled configuration scalar where
physical interpretation depends on unit, dimension, provenance, reference
semantics, or evidence.
