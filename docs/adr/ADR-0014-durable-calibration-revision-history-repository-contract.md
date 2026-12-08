# ADR-0014: Durable Calibration Revision History Repository Contract

## Status

Accepted architecture; DOMAIN-0012 implementation in progress.

This status accepts the architecture only. It does not mark the implementation
complete, frozen, or independently release-validated.

## Context

DOMAIN-0011 defines immutable calibration-scoped revision histories and admits
successors only through coherent DOMAIN-0010 application results. It does not
define a durable owner for a history, repository versioning, conditional
updates, or reconstruction from retained state.

Persistence must not become the authority on calibration lineage. The
repository boundary must preserve the DOMAIN-0011 contract while remaining
independent of a physical storage technology.

## Decision

Introduce a persistence-neutral `CalibrationRevisionHistoryRepository`
contract and an in-memory reference implementation under
`standailone.calibration`.

The reference implementation defines repository semantics only. It does not
claim physical persistence, crash recovery, power-loss safety, or
cross-process concurrency.

Within one repository instance, at most one retained history exists for a
given `calibration_id`. This does not establish process-wide, machine-wide, or
platform-wide uniqueness.

## Domain Ownership

DOMAIN-0011 remains authoritative for:

- root validity;
- calibration scope;
- exact parent linkage;
- successor admission evidence;
- duplicate revision identity;
- acyclic lineage and valid branching;
- deterministic revision queries.

The repository calls `CalibrationRevisionHistory.establish_root` and
`CalibrationRevisionHistory.admit_successor`. It does not reimplement those
rules or use DOMAIN-0011 private construction paths.

## Root Establishment

Establishing a root is insert-if-absent for its calibration identity in the
repository instance. The root is validated by DOMAIN-0011 before it is
retained. A second establishment conflicts and cannot replace existing
history. Root establishment does not imply root provenance, release, or
deployment status.

## Conditional Successor Commit

A successor commit requires:

- the exact calibration identity;
- the expected opaque repository-version token;
- one `CalibrationApplicationResult`.

The repository reconstructs the retained DOMAIN-0011 history, rejects a stale
token, then delegates candidate construction to
`history.admit_successor(application_result)`. The updated history and the
application result required to reconstruct it are retained together. A
successful mutation returns the new version token.

Stale writes are rejected; the repository does not auto-merge, rebase, or
retry. A caller may reload and explicitly retry if the result remains valid.
This preserves DOMAIN-0011 sibling branches while preventing lost updates.

## Repository Version

The version token is opaque and used only for conditional mutation. It is not
a calibration revision, root, application, content hash, timestamp,
chronological sequence, release number, or authenticity proof. Each successful
mutation changes the token; stale tokens cannot mutate newer retained state.

The reference implementation uses process-local token identity. Physical
adapters must provide equivalent non-reuse semantics for their supported
repository lifetime without assigning engineering meaning to the token.

## Retention and Reconstruction

The minimum retained facts are:

- the DOMAIN-0011 root revision;
- one `CalibrationApplicationResult` per admitted non-root revision.

The result already carries the successor and its application record, whose
decision retains the proposal and evaluation context. The repository does not
duplicate those objects in a generic audit store.

Retrieval reconstructs the aggregate by establishing the root through
DOMAIN-0011 and re-admitting results through its public API in deterministic
parent-before-child order. Eligible siblings are ordered by the established
`EngineeringIdentifier` key. Stored order does not imply chronology or
preference. Reconstruction does not rerun controlled application, proposal
validation, rule evaluation, or authority decisions.

Reconstruction failures are explicit. No arbitrary batch hydration or private
DOMAIN-0011 factory is introduced.

## Atomicity and Idempotency

A rejected root establishment or successor commit has no visible effect. The
new history state and its reconstructive evidence advance together. An
already-admitted result is not idempotent success; DOMAIN-0011 duplicate
revision semantics remain authoritative.

If a future adapter cannot determine whether a commit succeeded, it must report
an indeterminate outcome. The in-memory reference implementation does not
simulate physical persistence failures.

## Dependency Direction

`DOMAIN-0011 lineage truth -> DOMAIN-0012 repository semantics -> future
storage adapters`

Serialization, schemas, migrations, audit storage, hashes, signatures,
authenticity, authorization, current/head selection, release, and deployment
remain separate concerns.

## Consequences

Callers gain exact history lookup, insert-if-absent root establishment,
conditional successor acceptance, opaque repository versions, and deterministic
reconstruction without coupling the domain contract to a database or file
format.

The reference implementation demonstrates in-process semantics only. A future
adapter must separately define its durability and stored-representation
compatibility guarantees.
