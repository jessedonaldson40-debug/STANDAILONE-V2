# ADR-0004: Automotive Unit and Semantic Quantity Catalog

## Status

Proposed

## Context

DOMAIN-0001 established the canonical engineering contracts for
dimensions, units, quantities, provenance, validity, evidence, and
results.

Future StandAIlone subsystems require a controlled automotive
vocabulary built on those contracts.

Physical dimensional compatibility alone is insufficient to define
automotive semantic equivalence.

## Decision

StandAIlone V2 adopts a controlled automotive unit registry and
semantic quantity catalog.

Canonical unit definitions have stable EngineeringIdentifier values.

Runtime consumers receive a frozen registry snapshot rather than
unrestricted mutation access to the underlying registry builder.

## Unit Identity

Unit symbols are presentation attributes and are not stable identity.

Stable unit IDs use the namespace:

unit:<name>

## Quantity Identity

Automotive semantic quantities use:

quantity:<name>

Two quantities may share a physical dimension and unit while remaining
semantically distinct.

## Pressure Reference

Pressure unit identity does not encode pressure reference.

ABSOLUTE, GAUGE, and DIFFERENTIAL remain semantic reference states.

Gauge-to-absolute conversion requires a reference pressure and is an
engineering transformation rather than ordinary unit conversion.

## Temperature

Absolute temperature uses affine unit conversion.

Temperature difference must not apply an absolute temperature offset.

degree_celsius and delta_degree_celsius therefore remain distinct unit
definitions.

## Angular Conversion

Degree and revolution-per-minute conversion depend on pi.

DOMAIN-0002 uses a documented high-precision Decimal approximation of
pi and validates conversion behavior to declared tolerances.

This does not assert that the decimal representation of pi is exact.

## Torque and Energy

Torque and energy remain semantically and dimensionally distinct under
the StandAIlone DOMAIN-0001 angle-aware physical dimension system.

They are not ordinarily convertible.

## Deferred Work

This ADR does not define:

- crank-angle event references
- BTDC / ATDC semantics
- fuel stoichiometric references
- ECU signal catalogs
- sensor transfer functions
- calibration maps
- vehicle or engine definitions
- simulation models

## Consequences

Positive:

- deterministic automotive vocabulary
- controlled unit meanings
- explicit pressure semantics
- safer temperature handling
- deterministic registry access
- semantic distinctions independent of units

Costs:

- stricter boundary validation
- additional semantic metadata
- platform-specific quantities require explicit extension

## Governing Rule

Unit compatibility never implies semantic quantity equivalence.
## DOMAIN-0002B Addendum: Volume

Volume is represented as the derived physical dimension LENGTH cubed.
The canonical volume unit is cubic metre. Litre and cubic centimetre
use exact decimal conversion factors to cubic metre.

The abbreviation cc is not a canonical unit identity. External adapters
may recognize it as an input alias for cubic centimetre when required.
