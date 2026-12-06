# ADR-0013: Authoritative Calibration Revision History and Lineage Governance

## Status

Proposed

## Context

DOMAIN-0006 defines immutable `CalibrationRevision` values with a calibration
identity and optional parent revision identity. It intentionally does not
resolve parents or govern history-wide identity, calibration ownership, or
cycles.

DOMAIN-0010 creates an immutable successor from a coherent approved
`CalibrationApplicationResult`. It does not register that successor into a
multi-revision history.

The platform therefore needs a domain contract that validates calibration
revision history without making persistence infrastructure the source of
lineage truth.

## Decision

Introduce an immutable, calibration-scoped `CalibrationRevisionHistory` under
`standailone.calibration`.

The history:

- is scoped to one `calibration_id`;
- is established from exactly one explicit root revision;
- admits non-root revisions only from a coherent DOMAIN-0010
  `CalibrationApplicationResult`;
- preserves valid sibling branches;
- rejects duplicate revision identities within that history;
- provides deterministic lookup and traversal;
- does not retain application records or duplicate the forensic chain.

The domain boundary validates in-memory history coherence. It does not provide
durable, transactional, or concurrent-writer guarantees.

## Root Establishment

`CalibrationRevisionHistory.establish_root(root_revision)` establishes a
history only when the exact `CalibrationRevision` has no parent.

The root's `calibration_id` establishes the history scope. Root establishment
does not assert how the root was produced, sourced, validated, approved,
released, deployed, or obtained from an ECU or OEM.

An established history has one immutable root. There is no operation to add,
replace, or silently re-establish a root within that history.

This in-memory value contract does not enforce a process-wide singleton history
for a calibration. Independent root-establishment calls can produce separate
history values; coordinating which aggregate is retained is outside this
domain boundary.

## Successor Admission

`history.admit_successor(application_result)` accepts only an exact
`CalibrationApplicationResult`.

Admission rechecks result-to-record binding through the existing
`CalibrationApplicationResult` constructor and consumes the immutable
`CalibrationApplicationRecord` under its existing constructor contract. It
does not recreate that record or duplicate proposal validation, rule
evaluation, authority decision, or controlled application logic.

Admission additionally requires:

- the application record's base revision identity resolves in the history;
- the base and successor belong to the history calibration;
- the result and record identify the same successor;
- the successor parent is the exact admitted base revision;
- the successor revision identity is not already present;
- adding the successor preserves valid acyclic lineage.

Arbitrary child-revision insertion is not part of the public API.

History admission establishes domain-level coherence, not proof that the
application function executed or that the in-memory evidence is authentic.
Authentication and artifact integrity remain outside this contract.

## Lineage and Branching

Each revision has at most one parent, represented by the existing
`parent_revision_id`. Every admitted non-root revision has exactly one
previously admitted parent. A parent may have any number of children.

Sibling revisions are valid. The history does not identify a preferred,
latest, current, active, released, production, deployable, or head revision.
No merge, rebase, or branch reconciliation is defined.

## Identity and Immutability

Revision IDs are unique within one history. Reusing an ID is rejected even
when the second revision appears equal to the existing revision. Duplicate
registration is not idempotent, and IDs do not prove content identity.
Global platform-wide revision-ID uniqueness is not claimed.

History changes return a new immutable history value. Previously admitted
revision objects and the prior history remain unchanged. Failed operations
return no partially modified history.

Internal membership and query results use immutable tuples. The history does
not expose mutable indexes.

## Deterministic Queries

General revision collections and child collections are ordered by the
canonical identifier key `(namespace, value)`.

Ancestors are returned from direct parent toward the root. Descendants are
returned breadth-first, with siblings ordered by the canonical identifier key.
Queries do not use insertion order or infer chronology.

Unknown revision lookups and traversals fail with a domain-specific error.

## Error Boundary

DOMAIN-0011 introduces a narrow error hierarchy under the existing
`InvalidCalibrationError` boundary. It distinguishes malformed history/root
contracts from history conflicts, including duplicate identity, unknown
parent, unknown query, inconsistent application evidence, and lineage/cycle
conflicts.

Errors contain deterministic identifier context and do not retain mutable
domain objects.

## Dependency Direction

The history contract depends only on calibration domain contracts and
DOMAIN-0010 application contracts required for successor admission. It does
not depend on storage, filesystem, database, ORM, API, or application-service
infrastructure.

Future infrastructure may persist a history and must preserve this domain
contract. It must not define parent resolution, root semantics, or graph
validity.

## Deferred and Prohibited Scope

DOMAIN-0011 does not introduce:

- persistence, database, SQL, ORM, serialization, or hydration;
- durable transactions, concurrent-writer guarantees, or retry idempotency;
- global revision registries or global ID uniqueness;
- root provenance or root-source fabrication;
- content hashing, canonical serialization, signatures, or content-addressed
  identity;
- promotion, release, deployment, rollback, merge, rebase, or current/head
  selection;
- authentication, RBAC, ECU flashing, calibration binaries, CAN, OBD, UDS,
  automatic tuning, Basemap calculations, or AI authorization.

## Consequences

The domain can reason over a validated immutable calibration-scoped revision
graph while preserving branches and the frozen DOMAIN-0006 through DOMAIN-0010
contracts. Persistent storage integrity and operational revision selection
remain separate future concerns.
