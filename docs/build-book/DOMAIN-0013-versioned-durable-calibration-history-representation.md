# DOMAIN-0013: Versioned Durable Calibration History Representation

## Objective

Define a versioned, storage-neutral logical representation of DOMAIN-0012
retained calibration history that preserves embedded engineering meaning and
reconstructs only through frozen domain constructors and DOMAIN-0011 public
history operations.

## Phase Status

- Architecture: accepted.
- Controlled implementation: in progress.
- Frozen/release-accepted status: not claimed.
- Controlled commit: not authorized.
- Independent committed-tree release validation: not authorized.

## Frozen Baseline

- Branch: `feature/domain-0012-durable-calibration-revision-history-repository`
- Accepted commit: `ae86a35b4d9e20963660c6c32a6eb7f6c4abcca4`
- Parent: `e32da71a039b91eda87ed236abd9c5e2cf41bf19`
- DOMAIN-0006 through DOMAIN-0012 are frozen predecessors.

## Responsibility Boundary

DOMAIN-0013 owns:

- a typed logical snapshot of one retained calibration history;
- a representation discriminator and representation version;
- exact representation of retained root and successor application evidence;
- embedded engineering definitions and current-catalog compatibility assessment;
- strict transformations between supported domain values and logical
  representation values;
- deterministic reconstruction through DOMAIN-0011 public operations;
- representation, compatibility, construction, and reconstruction errors.

It does not own bytes, physical storage, or DOMAIN-0012 runtime concurrency
tokens.

## Retained Snapshot

The logical snapshot contains the repository calibration identity, root
revision, and retained `CalibrationApplicationResult` values. It includes the
complete nested proposal, evaluation, authority, application, calibration,
quantity, unit, identifier, enum, and evidence values required by the frozen
constructors.

It does not contain a reconstructed history cache, private repository map,
generic audit events, physical-storage metadata, or
`CalibrationRevisionHistoryRepositoryVersion`.

The envelope identity must match the root and reconstructed history. Domain
identifiers remain scoped namespace/value pairs.

## Engineering-Semantic Binding

Unit and automotive quantity definitions are embedded as complete frozen
values. A current canonical definition is a compatibility reference only; it
must never replace an embedded historical definition.

Exact current matches may reconstruct. Unknown custom units remain permitted
where existing constructors allow them. Missing or changed canonical
automotive quantities, same-identifier unit-definition changes, and
conflicting embedded definitions are reported explicitly and fail closed for
compatible reconstruction.

No catalog version or content digest is introduced. There is no current
cross-version catalog identity to reuse.

## Round-Trip and Primitive Semantics

Supported values must round-trip with frozen-domain equality and engineering
meaning. Decimal values preserve finite mathematical value and never pass
through floating point; incidental Decimal scale is not a separate semantic
identity. Enums use explicit type-specific representation tokens. Ordered
engineering collections are preserved. Retained-result order is not
chronology; retained application results are ordered by successor identity for
deterministic logical representation. This is not a canonical byte stream.

Existing `EvidenceReference.content_hash` values are preserved as opaque
domain strings. DOMAIN-0013 does not calculate, validate, or treat them as
representation-integrity or authenticity evidence.

The representation version is independent of software version, Git commit,
repository token, engineering identifier, storage schema, release version, or
content identity. Unsupported versions fail closed.

## Reconstruction

The path is:

`logical representation -> strict validation -> catalog compatibility
assessment -> ordinary domain constructors -> DOMAIN-0011 root establishment
-> DOMAIN-0011 successor admission -> complete history`

Reconstruction is deterministic, parent-before-child, and explicit about
unresolved evidence. It does not rerun historical proposal evaluation,
authority decisions, or controlled application.

## Error Semantics

Distinguish invalid representation, unsupported type/version, embedded
semantic-definition conflict, current-catalog incompatibility,
domain-construction failure, and history-reconstruction failure. Do not
silently default, coerce, omit, substitute, or normalize engineering values.
No byte parser exists in this increment. A later codec must define duplicate
and unknown-field handling, required-field enforcement, and hostile-input
limits before treating those as validated boundaries.

## Explicitly Deferred

No physical persistence, JSON or other byte format, canonical byte stream,
migrations, catalog version, hash, signature, authenticity mechanism, generic
audit store, global identity, lifecycle selection, promotion, deployment, or
vehicle communication is introduced.

Resource limits are not invented without supporting engineering requirements.
Physical adapter durability, atomicity, and cross-process concurrency remain
future contracts.

## Validation Plan

Focused validation covers typed representation round trips, complete nested
evidence, identifiers, Decimal semantics, enum tokens, unit and quantity
catalog drift, table ordering, root-only and branched snapshots, deterministic
public-API reconstruction, explicit failure cases, and immutability.

Before controlled commit authorization, run repository Ruff check-only,
format check-only, focused DOMAIN-0013 tests, full regression, public API
smoke, frozen-predecessor integrity checks, Git whitespace checks, and
deterministic uncommitted-candidate validation.

No physical storage, release artifact, commit, or independent committed-tree
release validation is part of this phase.
