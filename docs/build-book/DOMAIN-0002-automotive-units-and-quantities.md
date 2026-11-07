# DOMAIN-0002: Automotive Units and Semantic Quantities

## Status

DOMAIN-0002A implementation candidate.

## Prerequisite

DOMAIN-0001 canonical engineering primitives.

COMMIT-0003:

985bb2029e1e6e35898665dbf5c11589fe44d235

## Objective

Establish the initial controlled automotive unit registry and semantic
quantity catalog shared by StandAIlone V2 engineering subsystems.

## DOMAIN-0002A Scope

Implemented:

- read-only canonical unit registry
- dimensionless quantity units
- time units
- length units
- mass units
- mass-flow units
- pressure units
- absolute and differential temperature units
- angular units
- angular velocity units
- vehicle-speed units
- force
- torque
- energy
- power
- voltage
- current
- initial automotive quantity catalog
- pressure-reference semantics
- temperature semantics
- semantic completeness state

## Critical Semantic Rules

A physical unit does not define automotive semantic identity.

Examples:

manifold_absolute_pressure != boost_gauge_pressure

lambda != equivalence_ratio

throttle_position != accelerator_position

air_mass_flow != fuel_mass_flow

torque != energy

## Pressure

Pressure references remain explicit:

- ABSOLUTE
- GAUGE
- DIFFERENTIAL

Gauge-to-absolute conversion is not an ordinary unit conversion.

## Temperature

Absolute and differential temperature semantics remain distinct.

degree_celsius uses an affine offset.

delta_degree_celsius does not use the absolute-temperature offset.

## Pi-Based Conversions

Degree and RPM conversions use a documented high-precision Decimal pi
approximation.

Tests validate results to specified tolerances.

## Deferred

- crankshaft and camshaft angle references
- BTDC / ATDC event semantics
- fuel reference definitions
- AFR definitions
- ECU signal definitions
- hardware sensor definitions
- calibration maps
- simulation

## Verification Gate

DOMAIN-0002A passes only when:

1. generated Python compiles
2. canonical unit IDs are unique
3. automotive quantity IDs are unique
4. exact decimal conversions pass
5. pi-based conversions pass tolerance tests
6. torque cannot convert to energy
7. absolute and delta temperature behavior is distinct
8. pressure references are explicit
9. semantic quantity distinctions are tested
10. pytest passes
11. Ruff lint passes
12. Ruff formatting passes
13. generated files are UTF-8 without BOM
14. transient development artifacts remain excluded from Git

## Control Loop

Define
-> Generate
-> Format
-> Compile
-> Test
-> Lint
-> Verify Encoding
-> Inspect Git
-> Commit
