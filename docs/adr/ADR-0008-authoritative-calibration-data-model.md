# ADR-0008: Authoritative Calibration Data Model

## Status

Accepted after DOMAIN-0006 quantity-semantic hardening and validation.

## Context

StandAIlone requires one canonical calibration representation beneath governed
proposals, rule evaluation, cell inspection, physical models, validation, and
release management. Calibration data must remain independent of vendor storage
formats and transport details.

The future Basemap Constructor must address the same authoritative calibration
tables and cells used by all other engineering capabilities. It must not create
a private competing representation or bypass rules, authority, validation, or
release governance.

## Decision

Introduce immutable calibration definitions, revisions, axes, table
definitions, tables, cell addresses, and resolved cells under
`standailone.calibration`.

DOMAIN-0006 supports scalar, one-dimensional curve, and two-dimensional map
shapes. Table dimensions are represented as tuples so the row-major address
model can extend to N dimensions later, but higher-dimensional table
definitions are rejected until separately specified and validated.

`CalibrationAxis.quantity` and
`CalibrationTableDefinition.value_quantity` reference the existing immutable
`AutomotiveQuantityDefinition`. Their quantity IDs and dimensions are derived
from that object; constructors do not accept separately supplied IDs or
dimensions that could disagree.

Calibration validates each supplied definition against the immutable
`AUTOMOTIVE_QUANTITY_DEFINITIONS` tuple and stores the canonical catalog entry.
It does not consult the mutable `AUTOMOTIVE_QUANTITIES` mapping or any hidden
registry state.

ADR-0006 identifies both `QuantitySpecification` and
`AutomotiveQuantityDefinition` and explicitly defers a unified quantity
abstraction. They are not interchangeable. Since this product's calibration
catalog is automotive and already has canonical automotive quantity semantics,
DOMAIN-0006 accepts `AutomotiveQuantityDefinition` only. It does not introduce
a third quantity abstraction or a union that could admit conflicting semantics.

`EngineeringIdentifier` and `QuantityValue` remain the authoritative lower
level identity and magnitude/unit contracts. Axis breakpoint dimensions must
match the canonical axis quantity dimension; table values must match the
canonical table-value quantity dimension.

An axis preserves supplied `QuantityValue` breakpoints and validates strict
increase by their canonical magnitudes. It never sorts or normalizes the
supplied data. Each axis is dimensionally homogeneous.

Table values are an immutable row-major tuple. A scalar has no axes and exactly
one value; a curve has one axis and one value per breakpoint; a map has two
axes and the product of their lengths in values. A cell address is table-local:
it contains the table identity and integer coordinate, but is not globally
revision-qualified. Axis values are supplied exactly from the addressed
breakpoints. Callers must resolve an address in an explicit revision context.

A future governed cross-revision reference may wrap the address with
`calibration_id` and `revision_id`, yielding the complete
`(calibration_id, revision_id, table_id, coordinate)` context. That reference
is intentionally not part of DOMAIN-0006.

A revision is an immutable snapshot, names its calibration and optionally
identifies its parent revision. A revision cannot parent itself, and table
identities are unique within that revision. This value model does not resolve
parent existence, cycles, or cross-revision calibration ownership; those
require an authoritative revision repository or governance boundary.

## Invariants

- Calibration, revision, table, axis, and cell-address identities use
  `EngineeringIdentifier`.
- Breakpoints, axes, table values, revision tables, and cell coordinates use
  immutable tuples.
- Axis breakpoint dimensions are homogeneous and canonical magnitudes are
  strictly increasing in caller-supplied order.
- Scalar, curve, and map value counts exactly match their topology.
- Table values have the dimension declared by their table definition.
- Cell coordinates contain nonnegative integers (booleans are not integers for
  this contract), have exactly the table dimensionality, and are in range.
- Cell resolution is exact and deterministic; no interpolation, padding,
  truncation, sorting, merging, or fabricated values occur.
- Axis identities are unique within a table and table identities are unique
  within a revision.
- Axis and table quantity identities and dimensions come from canonical
  immutable automotive quantity definitions.
- A resolved cell's axis-value dimensionality equals its address dimensionality.

## Error Hierarchy

`InvalidCalibrationError` derives from the existing `DomainError`. This is
intentional: callers can catch the domain-wide contract base while retaining a
specific calibration error for invariant failures. A separate calibration
error base is not introduced while this subsystem has only one public error.

## Boundaries

DOMAIN-0006 contains no CAN/OBD/UDS transport, ECU memory addresses, binary
offsets, byte order, checksums, flashing logic, vendor-specific file formats,
interpolation algorithms, autotuning, AI-generated tuning recommendations,
authorization workflow, telemetry correlation, or release deployment.

The model does not implement editing, proposals, rule evaluation, authority,
validation, persistence, or revision lifecycle governance. Those capabilities
must operate against these authoritative identities without introducing a
competing calibration store.

## Consequences

Cell-level inspection and future governed changes can use stable table and
coordinate identities independent of vendor representation. Adapters may map
external data into the canonical model while preserving source evidence outside
the calibration table contract.

## Deferred

- N-dimensional table support.
- A unified contract spanning generic `QuantitySpecification` and automotive
  `AutomotiveQuantityDefinition`; any such change requires a separate ADR.
- Revision graph resolution, cycle checks, and calibration ownership checks.
- Calibration proposal, authorization, validation, and release workflows.
- Persistence, transport, and vendor-file mappings.
