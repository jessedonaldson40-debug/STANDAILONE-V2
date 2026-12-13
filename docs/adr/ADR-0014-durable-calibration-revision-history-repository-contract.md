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

DOMAIN-0014 extends `CalibrationRevisionHistoryRepository` with
`find_application_result(calibration_id, successor_revision_id)`. The method
returns no result when the identity is absent, returns the unique retained
application result when present, and raises a repository error if retained
evidence contains duplicate results for that successor identity. Lookup is
read-only and does not change the retained history or its version. The in-memory
reference implementation and JSON adapter both implement this contract.

The offline workspace uses this lookup to reconcile an interrupted request
against retained child evidence. **Sequential and fresh-runtime retries
converge on one verified child under the current repository model. Simultaneous
multi-process writers are not guaranteed.** The protocol does not define a
cross-process lock, transaction, or compare-and-swap mechanism.
Concurrent same-identity requests, including requests with different payloads,
are therefore outside the tested guarantee. Process-termination crash-window
tests are deferred to a subprocess or integration harness; current coverage
injects failures at the persistence and response boundaries in-process.

The JSON commit-idempotency record carries a per-record
`representation_version`. Version 1 requires its proposal fingerprint, result,
parent revision, result fingerprint, and commit reason. Unversioned records are
treated as legacy only when they contain the legacy fields and none of the
extended metadata; partial or unknown representations fail explicitly. Legacy
records are accepted only after their retained result is checked against the
authoritative child. Missing version-1 metadata is corruption, not evidence of
equivalence.

## Workspace Read-Model Projection

The offline workspace publishes immutable projections for proposal, validation,
commit, and repository-read status. Proposal versions increase when workspace
proposal state changes. A validation projection records both the proposal
version evaluated and the version last validated; any subsequent edit, undo,
redo, discard, or revision switch makes older evaluation evidence stale or
clears it. A stale evaluation remains visible as historical evidence, but it
cannot satisfy the service's commit precondition.

The projection is presentation state, not authority. `commit()` independently
checks the exact in-memory proposal, its evaluation, and matching proposal
version. The UI's commit-button state is only a usability hint. The application
service also provides a typed commit-outcome projection for coordination
conflict, indeterminate persistence, and contradictory/corrupt evidence while
retaining the exception-raising `commit()` entry point for existing callers.
Repository availability is reported only when a read succeeds; read failures
remain explicit exceptions rather than being projected as a successful
fallback.

## M2 Milestone Acceptance Record

M2.1 is accepted. AC2-01 and AC2-04 are recorded as tested, and the complete
regression baseline remains 500 passing tests. No GUI smoke test was performed
for M2.1. A visual smoke test is mandatory for M2.2 before that milestone can
be accepted.

The next authorized scope is M2.2, Engineering Inspector: synchronized selected
and inspected coordinates; engineering-axis values and units; authoritative
and proposed values; absolute and relative deltas; calibration/revision
context; proposal identity/version; and validation state. Absolute delta is
proposed minus authoritative in the value unit (percentage-valued tables
display percentage points). Relative delta is
`(proposed - authoritative) / authoritative * 100`; it is undefined when the
authoritative value is zero. M2.3 and later milestones have not been started
or authorized by this acceptance record.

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
