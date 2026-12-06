# DOMAIN-0011: Authoritative Calibration Revision History and Lineage Governance

## Objective

Establish an immutable calibration-scoped domain history that admits one
explicit root and admits each successor only through coherent DOMAIN-0010
application evidence.

DOMAIN-0011 governs in-memory lineage coherence. Persistence infrastructure
may later store the contract but does not define engineering lineage truth.

## Frozen Baseline

- Parent branch: `feature/domain-0010-controlled-calibration-application`
- Accepted parent commit:
  `e065767dd6b55e2487a7cc9435e0264ab765026f`
- DOMAIN-0006 through DOMAIN-0010 are frozen predecessors.
- Accepted DOMAIN-0010 validation: 36 focused tests and 405 total tests.

## Accepted Architecture

One `CalibrationRevisionHistory` belongs to exactly one `calibration_id`.
It contains one explicit root and an immutable directed graph. A non-root
revision has one parent, and a parent may have multiple children.

The root is established by `CalibrationRevisionHistory.establish_root`.
DOMAIN-0011 establishes only that the revision is the root of this governed
history; it makes no claim about how the root was created or sourced.
The immutable in-memory contract guarantees one root per history value, not a
process-wide singleton for a calibration. An external owner must coordinate
which aggregate is retained.

Successor admission consumes `CalibrationApplicationResult` and requires its
base revision to exist in the history. It rechecks result-to-record binding
through the existing DOMAIN-0010 result contract, consumes the immutable
application record under its existing constructor contract, and verifies
history scope, identity uniqueness, exact parent linkage, and acyclic lineage.

Arbitrary child insertion is not exposed. The history retains revision
membership and derives lineage from the frozen `parent_revision_id`; it does
not retain the proposal/evaluation/decision/application chain.

Admission establishes domain-level coherence. It does not prove that the
application function executed or that in-memory evidence is authentic.

## Public Contract

The intended public API is:

- `CalibrationRevisionHistory.establish_root(root_revision)`
- `history.admit_successor(application_result)`
- `history.calibration_id`
- `history.root_revision`
- `history.revisions`
- `history.contains_revision(revision_id)`
- `history.get_revision(revision_id)`
- `history.get_parent_revision(revision_id)`
- `history.get_child_revisions(revision_id)`
- `history.get_ancestors(revision_id)`
- `history.get_descendants(revision_id)`

General revision and child results are sorted by `(namespace, value)`.
Ancestors are ordered direct-parent first. Descendants use breadth-first
traversal with deterministically sorted siblings.

## Invariants

- Exactly one calibration identity per history.
- Exactly one explicit immutable root per history.
- Every member belongs to that calibration.
- Every non-root revision is admitted from a coherent DOMAIN-0010 result.
- Every admitted base exists exactly in this history.
- Every successor parent ID equals its admitted base ID.
- Revision IDs are unique within the history; duplicates are rejected even
  when the objects compare equal.
- Every member is reachable from the root and ancestry is acyclic.
- Branches are valid; no branch is selected as current or preferred.
- Successful operations return a new history; failures do not mutate the old
  history or expose partial state.
- No insertion order or timestamp is interpreted as chronology.

## Error Taxonomy

DOMAIN-0011 errors distinguish:

- invalid history/root contracts;
- calibration-scope conflicts;
- duplicate revision identity;
- unknown parent revision;
- unknown queried revision;
- inconsistent DOMAIN-0010 application evidence;
- lineage/cycle conflicts.

All errors remain under the existing calibration domain error boundary.
Frozen predecessor exceptions are not modified.

## Explicit Boundaries

DOMAIN-0011 does not implement filesystem/database persistence, serialization,
bulk hydration, global ID uniqueness, root-source provenance, content hashing,
signatures, current/latest/head selection, release, deployment, rollback,
merge/rebase, authentication/RBAC, ECU/binary/vehicle communications,
automatic tuning, Basemap calculations, or AI authorization.

Domain atomicity is limited to immutable in-memory value transitions; no
durable transaction or concurrent-writer guarantee is made.

## Predecessor Impact

DOMAIN-0006 through DOMAIN-0010 must remain unchanged. Existing revision IDs,
calibration IDs, parent IDs, and DOMAIN-0010 result/record contracts are
sufficient for the authorized history boundary.

## Implementation and Validation Evidence

The implementation candidate is complete on
`feature/domain-0011-authoritative-calibration-revision-history` at the
unmodified DOMAIN-0010 parent commit. It remains uncommitted and is not marked
accepted or frozen.

Validated with repository Python
`.venv\Scripts\python.exe` (Python 3.14.10):

- Ruff check on DOMAIN-0011 Python implementation/test files: passed.
- Focused command
  `python -m pytest tests/unit/calibration/test_revision_history.py -q`:
  26 passed.
- Complete regression command `python -m pytest -q`: 431 passed.
- DOMAIN-0011 deterministic validation via separate `powershell.exe
  -NoProfile -File scripts/DOMAIN-0011-Setup.ps1` child process: exit code 0.
- The same script supports `-CommittedTreeValidation`; that mode verifies the
  exact candidate commit subject, the frozen DOMAIN-0010 parent, the seven-file
  committed inventory, and a clean working tree before reporting success.
- The deterministic script also passed repository Ruff lint, format
  verification, public API smoke test, focused/full tests, frozen-predecessor
  checks, and Git whitespace checks.

The script failure path now exits the process with code 1; complete success
explicitly exits with code 0. Native command exit codes, including final
`git status`, are checked.

## Adversarial Review

Focused tests cover malformed roots, arbitrary-child rejection, wrong or
unknown bases, calibration mismatch, application result/record identity
incoherence, duplicate IDs with equal and differing revision contents,
branching, deterministic ordering and breadth-first traversal, immutable
updates, unknown queries, and cycle detection in graph traversal.

History admission proves in-memory contract coherence; it does not prove that
the application function executed or authenticate the result. The history
also cannot enforce one process-wide history instance per calibration.
Persistence, artifact authenticity, and aggregate coordination remain outside
DOMAIN-0011.

No DOMAIN-0006 through DOMAIN-0010 predecessor files were modified. No commit,
push, package, release artifact, or committed-tree release validation was
performed.
