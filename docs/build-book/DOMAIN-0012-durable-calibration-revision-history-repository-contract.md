# DOMAIN-0012: Durable Calibration Revision History Repository Contract

## Objective

Define persistence-neutral repository semantics for retaining, retrieving,
reconstructing, and conditionally updating DOMAIN-0011 calibration revision
histories without allowing storage infrastructure to define lineage validity.

## Phase Status

- Architecture: accepted.
- Implementation: in progress.
- Frozen/release-accepted status: not claimed.
- Independent committed-tree release validation: not performed.

## Frozen Baseline

- Parent branch: `feature/domain-0011-authoritative-calibration-revision-history`
- Accepted parent commit:
  `e32da71a039b91eda87ed236abd9c5e2cf41bf19`
- DOMAIN-0006 through DOMAIN-0011 are frozen predecessors.

## Responsibility Boundary

DOMAIN-0011 remains the sole owner of root validity, lineage, branch
admissibility, duplicate revision identity, and history query semantics.
DOMAIN-0012 consumes its public immutable contracts and operations.

The repository contract owns:

- exact lookup by `calibration_id`;
- explicit absence;
- one retained history per calibration within one repository instance;
- insert-if-absent root establishment;
- opaque repository-version tokens;
- expected-version successor commits and stale-state conflicts;
- retention of the minimum evidence required to reconstruct the history;
- deterministic reconstruction through DOMAIN-0011 public operations;
- all-or-nothing visible aggregate/evidence updates.

This repository-scoped uniqueness is not global uniqueness.

## Repository Values

A returned retained value exposes an immutable reconstructed
`CalibrationRevisionHistory` and an opaque repository version. The version is
only a conditional-write token. It is not a revision identity, timestamp,
sequence, content hash, release state, or authenticity evidence.

## Root Establishment

Root validity is established by `CalibrationRevisionHistory.establish_root`.
Repository establishment is insert-if-absent for that calibration identity.
A duplicate establishment conflicts without replacing the retained history.
No root-origin provenance or operational status is implied.

## Successor Commit

A commit identifies the calibration, supplies the expected repository version,
and supplies one `CalibrationApplicationResult`. The repository reconstructs
the current history and delegates candidate lineage validation to
`CalibrationRevisionHistory.admit_successor`.

Only a matching expected version may be committed. A stale write fails without
changing state. The repository does not merge, rebase, or retry. A caller may
reload and explicitly attempt a still-valid sibling result.

The new history and the result needed to reconstruct its successor are
accepted together or not at all. A successful mutation returns a new opaque
version. Duplicate revision identity remains a DOMAIN-0011 conflict, not an
idempotent-success case.

## Retained Evidence and Reconstruction

Retain the root revision and one `CalibrationApplicationResult` for each
non-root revision. The result carries the successor and its existing
application/decision/proposal/evaluation object graph; separate copies are
unnecessary.

Reconstruction establishes the root and re-admits each result through
DOMAIN-0011 public operations in deterministic parent-before-child order.
Sibling ordering uses the established engineering-identifier ordering and
does not imply chronology or preference. Reconstruction does not rerun
application, proposal validation, rule evaluation, or authority decisions.

Incompatible retained evidence fails explicitly. This phase does not define a
serialization format, schema migration, arbitrary batch hydration, or private
DOMAIN-0011 construction path.

## Error Semantics

The repository boundary distinguishes invalid contract input, absent history,
duplicate establishment, stale repository version, reconstruction failure,
unsupported retained evidence, persistence unavailability, and indeterminate
commit outcome.

DOMAIN-0011 validation errors remain recognizable. The in-memory reference
implementation does not claim physical-persistence errors or durability
guarantees.

## Explicitly Deferred

DOMAIN-0012 does not implement a physical persistence adapter, database,
serialization format, schema, canonical encoding, migration framework,
generic event/audit store, hashes, signatures, tamper evidence, actor identity,
authentication, RBAC, global uniqueness, current/head selection, release,
deployment, rollback, merge/rebase, or vehicle communications.

The in-memory reference implementation demonstrates semantic behavior only; it
does not claim crash recovery, power-loss safety, or cross-process concurrency.

## Validation Plan

Focused validation covers absence and root uniqueness; retrieval and
immutability; opaque version changes and stale rejection; successor admission;
branch concurrency and explicit retry; deterministic reconstruction; evidence
retention; duplicate retries; failure atomicity; and scope exclusions.

Repository-wide lint, focused tests, complete regression, predecessor
integrity, and deterministic uncommitted-candidate validation are required
before requesting controlled commit authorization. No commit or independent
committed-tree release validation is part of this phase.
