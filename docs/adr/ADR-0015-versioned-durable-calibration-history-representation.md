# ADR-0015: Versioned Durable Calibration History Representation

## Status

Accepted architecture; DOMAIN-0013 implementation in progress.

This decision defines a storage-neutral logical representation. It does not
mark DOMAIN-0013 complete, frozen, committed, or independently release-validated.

## Context

DOMAIN-0012 defines repository behavior and retains a root revision plus one
`CalibrationApplicationResult` for each admitted successor. It intentionally
does not define a durable representation of that retained state. Python
dataclasses alone do not define representation versioning, field semantics,
catalog compatibility, or reconstruction behavior.

Calibration quantities and units carry engineering semantics. Resolving a
persisted identifier only through a later runtime catalog could silently
reinterpret an older calibration artifact. The current canonical automotive
quantity catalog has no cross-version identity, and frozen constructors
require an exact current-catalog definition for table, axis, and rule
quantities.

## Decision

Define a versioned, storage-neutral logical snapshot for one calibration
history. The snapshot contains:

- a representation discriminator and version;
- the calibration identity;
- the root `CalibrationRevision`;
- the retained `CalibrationApplicationResult` values required to reconstruct
  every successor;
- all nested values and complete engineering definitions required to preserve
  their meaning.

The reference implementation uses immutable typed representation values and
explicit transformations. It does not select a byte format or physical
storage technology.

## Semantic Binding

Engineering identifiers are represented as exact namespace/value pairs.
Identifiers alone do not define historical engineering meaning.

Unit definitions are embedded with their identifier, symbol, dimension, scale,
and offset. Where a unit identifier exists in the current canonical unit
registry, the embedded definition is compared with the current definition.
Unknown self-describing units remain permitted where frozen domain
constructors permit them. A same-identifier definition conflict is explicit;
the runtime definition is never substituted.

Automotive quantity definitions are embedded with all frozen semantic fields.
The current canonical quantity catalog is used only for compatibility
assessment. Exact matches may reconstruct normally. Missing or changed
definitions fail current-domain reconstruction explicitly because frozen
constructors require current canonical membership and equality. DOMAIN-0013
does not bypass those constructors or fabricate catalog entries.

There is no global catalog version, catalog digest, or representation-level
semantic-definition digest. The representation version selects logical
interpretation rules and is independent of repository versions, product
versions, Git commits, and engineering identities.

## Values and Ordering

Decimal values preserve finite mathematical value without conversion through
binary floating point. Decimal scale and exponent formatting are not
independent engineering meaning under the frozen contracts.

Enum values use explicit, type-specific DOMAIN-0013 tokens. Python member names
are not representation semantics.

Engineering-significant order, including axis order, breakpoints, and
row-major table values, is preserved. Retained application results represent
graph dependencies, not chronology, and are ordered by successor revision
identity in the logical representation. Other tuple order is not normalized
indiscriminately. This defines deterministic logical ordering, not canonical
bytes.

Existing `EvidenceReference.content_hash` strings are retained as opaque domain
values. DOMAIN-0013 neither calculates nor verifies them, and they do not
establish representation integrity or authenticity.

## Reconstruction

Decoding constructs ordinary frozen domain values through their constructors.
The snapshot is reconstructed only by calling DOMAIN-0011 public root
establishment and successor-admission operations in deterministic
parent-before-child order. Private history factories, direct internal-map
restoration, arbitrary graph hydration, and repository runtime-version token
serialization are prohibited.

Representation validity and current-catalog compatibility are separate
results. A structurally valid historical representation can remain
inspectable when current-domain reconstruction is incompatible.

## Errors and Compatibility

The representation boundary distinguishes invalid representation values,
unsupported type/version, conflicting embedded definitions, current-catalog
incompatibility, domain-construction failure, and history-reconstruction
failure. Unsupported or incompatible state is never silently defaulted,
dropped, rewritten, or reinterpreted.

No migrations are implemented. Unsupported representation versions fail
closed.

The typed logical contract has no text/binary parser, so duplicate fields and
unknown serialized fields are not accepted as inputs in this phase. A future
codec must define and enforce duplicate-field rejection, unknown-field policy,
required-field handling, parser limits, and malformed-input behavior before
adapters can claim that boundary.

## Explicitly Deferred

DOMAIN-0013 does not define JSON, YAML, XML, pickle, Protobuf, MessagePack, or
another byte format; canonical bytes; filesystem or database persistence;
SQL/ORM schemas; migrations; resource limits without engineering evidence;
hashes, signatures, tamper evidence, authenticity, or actor identity; generic
audit storage; global uniqueness; lifecycle or promotion; deployment; or
vehicle communications.

Physical parser limits and adapter atomicity, durability, and cross-process
concurrency belong to later contracts.

## Consequences

Independent future adapters can target the same logical snapshot without
inventing engineering representation rules. They must own their persisted
state and implement the DOMAIN-0012 repository protocol; DOMAIN-0012 does not
expose its private retained state for export.

Catalog drift is never hidden. If a changed or missing canonical quantity
prevents frozen constructors from rebuilding the domain history, the
representation is retained as incompatible and reconstruction fails until a
compatible runtime or explicit future migration exists.
