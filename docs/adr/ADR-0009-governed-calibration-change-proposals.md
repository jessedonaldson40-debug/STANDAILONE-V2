# ADR-0009: Governed Calibration Change Proposals

## Status

Accepted after DOMAIN-0007 implementation and validation.

## Context

Authoritative calibration revisions must not be directly mutated by human
editors, automated tools, physics models, the future Basemap Constructor, Tune
Inspector recommendations, imported comparisons, optimizers, or AI
recommendations. All such sources need one common representation for requesting
cell-value changes against an exact authoritative base.

DOMAIN-0006 supplies immutable calibration revisions, table definitions,
table-local cell addresses, exact cell resolution, and canonical physical
dimensions. DOMAIN-0007 must reuse those contracts without creating a competing
calibration or quantity representation.

## Decision

Add immutable `CalibrationCellChange` and `CalibrationProposal` value objects
under `standailone.calibration`, together with a pure
`validate_calibration_proposal` operation.

A proposal is a nonempty immutable tuple of changes bound to one calibration
identity and one exact base revision identity. Each change targets one
`CalibrationCellAddress`, carries a mandatory expected current value and a
proposed value, and reuses `ProvenanceKind`, `EvidenceReference`, and
`EngineeringIdentifier` from the existing domain contracts.

Each proposal and change has its own stable `EngineeringIdentifier`. Change IDs
are unique within a proposal, and a proposal may target each table-local cell
address only once. Duplicate targets or IDs are invalid; changes are never
sorted, merged, or resolved by last-write-wins behavior.

Expected-current-value is mandatory. During validation, its canonical
magnitude is compared with the exact stored cell magnitude to detect stale
proposals. A physically unchanged value, including a value expressed in an
equivalent or affine unit, is rejected when constructing a change.

Dimensional compatibility is derived from the resolved DOMAIN-0006 table
definition. DOMAIN-0007 adds no quantity-definition abstraction or duplicated
dimension field. Both expected and proposed values must match that table's
`value_dimension`.

Evidence and source-result identities must be unique within a change.
Assumptions and notes are optional immutable tuples of trimmed nonblank text.
Provenance records origin only. It does not imply correctness, validity,
approval, or authority. The full traceability matrix is:

| Provenance | Minimum traceability |
| --- | --- |
| `VERIFIED` | At least one evidence reference. |
| `MEASURED` | Measurement evidence or source-result IDs. |
| `CALCULATED` | Evidence or source-result IDs. |
| `SIMULATED` | Evidence of type `MODEL_RUN`; source-result IDs alone do not suffice. |
| `INFERRED` | Evidence or source-result IDs. |
| `AI_PROPOSED` | Evidence or source-result IDs. |
| `USER_PROVIDED` | At least one evidence reference identifying the supplied source artifact. |
| `MANUFACTURER_PROVIDED` | At least one evidence reference identifying the manufacturer source artifact. |
| `IMPORTED` | At least one evidence reference identifying the imported source artifact. |
| `UNKNOWN` | No traceability required; it carries no acceptance implication. |

DOMAIN-0007 reuses the existing `EvidenceReference` and `EvidenceType`
vocabulary and introduces no new evidence types. The artifact-specific
provenance kinds require evidence rather than source-result IDs alone.

`validate_calibration_proposal(proposal, base_revision) -> None` first checks
exact calibration and revision identity, then resolves each address against
that supplied revision, checks dimensions, and compares expected and stored
physical values canonically. It performs no mutation, does not create or return
a candidate revision, and succeeds only when every change matches the base.

## Error Semantics

`CalibrationProposalError` derives from `InvalidCalibrationError`, preserving
DOMAIN-0006's existing calibration error boundary. No DOMAIN-0006 error
behavior is changed.

`InvalidCalibrationProposalError` identifies malformed or semantically invalid
proposal data, including unknown tables, unresolved/out-of-range addresses,
and dimension mismatches. `CalibrationProposalConflictError` identifies a
structurally valid proposal whose calibration, base revision, or expected
current value does not match the supplied authoritative base.

## Architectural Invariants

- Proposals are requests, not authoritative calibration state.
- No proposal API mutates a revision or constructs a successor revision.
- A cell address remains table-local; validation supplies its revision context.
- Every producer of a calibration change, including the future Basemap
  Constructor, must emit this same proposal representation.
- No producer may maintain a private competing calibration representation or
  bypass later rules, authority, validation, or release governance.
- Validation is all-or-nothing; partial acceptance is not represented.
- Only cell values can be proposed. Axis, table, and shape changes are deferred.

## Boundaries

DOMAIN-0007 does not implement approval or authorization, authorship, authority,
Rule Engine execution, Basemap equations, interpolation, autotuning, AI
optimization, telemetry correlation, a revision repository or ancestry graph,
non-catalog quantities, ECU or binary layout, transport, vendor formats, or
release deployment.

Confidence, measurement uncertainty, and validity state are intentionally not
proposal fields. Proposal provenance and traceability do not represent the
validity or acceptance state of an engineering result.

## Consequences

All future sources can request changes through one stable, auditable contract
against an exact immutable base. Stale proposals and mismatched targets are
distinguished from malformed requests. Governance, rule evaluation, candidate
revision construction, and release remain separate future responsibilities.
