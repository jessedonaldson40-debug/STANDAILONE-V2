# DOMAIN-0007: Governed Calibration Change Proposals

DOMAIN-0007 defines the shared immutable request contract for proposed changes
to existing authoritative calibration cell values.

## Baseline

- Branch: `feature/domain-0007-governed-calibration-change-proposals`
- Frozen DOMAIN-0006 commit: `fe71229edea8cc04c4ae3398b3c059634b4fd551`
- Regression baseline before DOMAIN-0007: 221 passing tests
- Python 3.14.x

## Public Contracts

- `CalibrationCellChange`
- `CalibrationProposal`
- `CalibrationProposalError`
- `InvalidCalibrationProposalError`
- `CalibrationProposalConflictError`
- `validate_calibration_proposal`

All contracts are exported from `standailone.calibration`. Proposal and change
objects are frozen dataclasses. `CalibrationProposalError` derives from the
existing `InvalidCalibrationError`; the DOMAIN-0006 error hierarchy is
unchanged.

## Fields and Invariants

`CalibrationCellChange` contains:

- `change_id`: unique `EngineeringIdentifier` within its proposal.
- `address`: one existing DOMAIN-0006 `CalibrationCellAddress`.
- `expected_current_value`: mandatory `QuantityValue` used to detect stale
  proposals.
- `proposed_value`: `QuantityValue` that differs physically from the expected
  value.
- `provenance`: existing `ProvenanceKind`.
- `evidence`: immutable tuple of existing `EvidenceReference` objects with
  unique evidence identities.
- `source_result_ids`: immutable tuple of unique `EngineeringIdentifier`
  values.
- `assumptions` and `notes`: immutable tuples containing only trimmed,
  nonblank strings.

Evidence types and identities are runtime-validated. Provenance expresses
origin only and does not imply correctness, validity, approval, or authority.
The complete traceability matrix is:

| Provenance | Minimum traceability |
| --- | --- |
| `VERIFIED` | At least one evidence reference. |
| `MEASURED` | Measurement evidence or source-result IDs. |
| `CALCULATED` | Evidence or source-result IDs. |
| `SIMULATED` | `MODEL_RUN` evidence; source-result IDs alone do not suffice. |
| `INFERRED` | Evidence or source-result IDs. |
| `AI_PROPOSED` | Evidence or source-result IDs. |
| `USER_PROVIDED` | Evidence identifying the supplied source artifact. |
| `MANUFACTURER_PROVIDED` | Evidence identifying the manufacturer source artifact. |
| `IMPORTED` | Evidence identifying the imported source artifact. |
| `UNKNOWN` | No traceability required; no acceptance, correctness, approval, or authority implication. |

No evidence types are added; all evidence uses the existing
`EvidenceReference`/`EvidenceType` vocabulary. For `USER_PROVIDED`,
`MANUFACTURER_PROVIDED`, and `IMPORTED`, source-result IDs alone do not satisfy
the artifact-evidence requirement.

`CalibrationProposal` contains a stable `proposal_id`, exact `calibration_id`,
exact `base_revision_id`, and a nonempty immutable tuple of changes. Change
identities and target addresses must be unique. Supplied change order is
preserved; duplicate targets are rejected without sorting, merging, or
last-write-wins behavior.

## Validation Semantics

`validate_calibration_proposal(proposal, base_revision) -> None` is pure and
all-or-nothing. It:

1. Checks exact calibration identity and revision identity.
2. Resolves every table-local address against the supplied DOMAIN-0006
   `CalibrationRevision`.
3. Derives the required dimension from the resolved table definition; no
   dimension or quantity semantics are duplicated in DOMAIN-0007.
4. Checks expected and proposed value dimensions.
5. Compares expected and stored physical values using canonical magnitudes,
   including compatible and affine units.
6. Raises `CalibrationProposalConflictError` for a base-identity mismatch or
   stale expected value.
7. Raises `InvalidCalibrationProposalError` for malformed proposals,
   unresolved/out-of-range addresses, or dimensional incompatibility.

The validator does not mutate its inputs, partially accept changes, or create
or return a candidate revision. A valid proposal is still only a request.

## Error Architecture

`CalibrationProposalError` intentionally extends
`InvalidCalibrationError`, as approved; no standalone third domain exception
tree is introduced and no DOMAIN-0006 behavior changes. Its malformed and
conflict subclasses allow callers to distinguish invalid request structure
from a valid request that no longer matches the claimed base.

## Architectural Boundaries

All calibration-change producers—including manual editors, optimizers,
physics models, imported comparisons, Tune Inspector, AI recommendations, and
the future Basemap Constructor—must emit `CalibrationProposal`. None may
directly mutate an authoritative revision, construct a competing calibration
representation, or bypass subsequent rules, authority, validation, and release
governance.

DOMAIN-0007 does not include authorship, approval, authority, candidate-revision
generation, revision storage or ancestry, structural axis/table/shape changes,
Rule Engine execution, Basemap equations, interpolation, autotuning, AI
optimization, telemetry correlation, non-catalog quantities, ECU or binary
details, CAN/OBD/UDS, vendor formats, or release deployment. It does not add
confidence, measurement uncertainty, or validity state.

## Acceptance and Validation

- Run `scripts/DOMAIN-0007-Setup.ps1` from the expected feature branch and
  frozen baseline.
- Pass the focused DOMAIN-0007 test module.
- Preserve and pass the full regression suite.
- Pass repository-wide Ruff lint and format verification.
- Pass `git diff --check`.
- Review the final diff for candidate-revision, application, authority, and
  transport leakage.

## Validation Result

- Focused DOMAIN-0007 tests: 65 passed.
- Complete regression suite: 286 passed (221 baseline plus 65 new).
- Ruff format: passed repository-wide.
- Ruff lint: passed repository-wide.
- `git diff --check`: passed.
- `scripts/DOMAIN-0007-Setup.ps1`: passed end-to-end.
