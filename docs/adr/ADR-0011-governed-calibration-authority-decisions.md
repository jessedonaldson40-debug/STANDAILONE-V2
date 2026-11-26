# ADR-0011: Governed Calibration Authority Decisions

## Status

Proposed

## Context

DOMAIN-0006 establishes immutable authoritative calibration revisions.

DOMAIN-0007 establishes governed calibration proposals bound to one exact
calibration and one exact base revision.

DOMAIN-0008 evaluates authoritative or proposed calibration values and produces
immutable engineering findings without approving, applying, or mutating
calibration state.

The remaining governance boundary is an explicit decision concerning one
complete calibration proposal and its exact proposed-value rule evaluation.

Engineering findings and governance decisions are different concepts.

A passing engineering finding does not grant approval. A violation does not
itself require rejection. Finding severity expresses engineering significance,
not decision authority.

DOMAIN-0009 therefore requires an immutable authority-decision contract without
absorbing future authorization policy, authentication, controlled application,
or calibration-state transition responsibilities.

## Decision

Introduce governed calibration authority decisions under
`standailone.calibration`.

DOMAIN-0009 introduces:

- `CalibrationDecisionDisposition`
- `CalibrationAuthorityDecision`
- `CalibrationAuthorityError`
- `InvalidCalibrationAuthorityError`
- `CalibrationAuthorityConflictError`
- `validate_calibration_authority_decision`

### Decision Disposition

`CalibrationDecisionDisposition` contains exactly:

- `APPROVED`
- `REJECTED`
- `DEFERRED`

`APPROVED` means the exact retained proposal, under the exact retained
evaluation context, may advance to a future controlled-application stage.

It does not mean the proposal has been applied, released, deployed, flashed, or
proven universally safe.

`REJECTED` means the exact retained proposal is not permitted to advance under
that decision.

`DEFERRED` records that the decision does not assert terminal approval or
rejection. Additional review or evidence can be described through rationale and
evidence without creating overlapping disposition states.

### Authority Decision

`CalibrationAuthorityDecision` is immutable and retains:

- `decision_id`
- `authority_id`
- the exact immutable `CalibrationProposal`
- the exact immutable `CalibrationRuleEvaluation`
- decision disposition
- mandatory rationale
- optional decision-specific evidence

`decision_id` and `authority_id` reuse the canonical `EngineeringIdentifier`
contract.

### Authority Identity

`authority_id` identifies the authority asserting the decision.

It does not itself prove:

- authentication;
- organizational authorization;
- permission;
- role membership;
- credential validity;
- delegation;
- digital-signature validity.

DOMAIN-0009 records an authority decision. It does not implement the security or
organizational policy system that proves whether an authority is entitled to
make that decision.

Identity and authorization therefore remain explicitly distinct.

### Whole-Proposal Decisions

A DOMAIN-0009 decision applies to one complete `CalibrationProposal`.

Individual `CalibrationCellChange` objects are not independently approved or
rejected.

Partial approval is intentionally unsupported.

When only a subset of proposed changes should proceed, that subset must become
a new governed proposal with its own identity, validation, evaluation, and
decision history.

This preserves proposal immutability and prevents the authority layer from
silently manufacturing a different proposal.

## Evaluation Binding

A calibration authority decision requires an exact DOMAIN-0008 proposed-value
evaluation.

`validate_calibration_authority_decision` requires:

- `evaluation.value_role` to be `RuleValueRole.PROPOSED`;
- evaluation proposal identity to equal proposal identity;
- evaluation calibration identity to equal proposal calibration identity;
- evaluation revision identity to equal proposal base-revision identity.

The decision retains the complete immutable `CalibrationRuleEvaluation`.

The evaluation in turn retains its exact immutable rule-set snapshot under the
DOMAIN-0008 contract.

An authoritative-value evaluation cannot substitute for the proposed-value
evaluation associated with a calibration proposal.

## Findings and Authority Are Separate

DOMAIN-0009 does not transform rule findings into decision policy.

The following implications are explicitly invalid:

- `PASS -> APPROVED`
- `VIOLATION -> REJECTED`
- `CRITICAL -> REJECTED`
- `INDETERMINATE -> DEFERRED`

An approved decision can structurally coexist with engineering violations.

A rejected decision can structurally coexist with passing findings.

Those possibilities establish semantic separation between engineering findings
and governance decisions. They do not prescribe whether a particular decision
is good operational policy.

Future governance policy may constrain which dispositions are permitted under
particular engineering conditions without changing the fundamental DOMAIN-0009
decision representation.

## Rationale

Every `CalibrationAuthorityDecision` requires a nonblank, trimmed rationale.

The rationale makes the immutable decision record explain not only what was
decided but why the authority asserted that disposition.

## Evidence

A decision may retain an immutable tuple of `EvidenceReference` objects.

Decision evidence is distinct from proposal evidence and rule evidence.

Evidence identities must be unique within a decision.

Evidence can support a decision rationale.

Evidence does not confer decision authority.

## Error Semantics

`CalibrationAuthorityError` derives from the existing calibration error
boundary.

`InvalidCalibrationAuthorityError` represents malformed or semantically invalid
authority contracts.

`CalibrationAuthorityConflictError` represents a structurally valid authority
decision whose retained evaluation conflicts with the retained proposal
context.

Decision dispositions are domain results, not exceptions.

## Validation

`validate_calibration_authority_decision` is a pure validation operation.

It verifies structural and referential coherence between the retained proposal
and evaluation.

It does not:

- alter the proposal;
- alter the evaluation;
- alter findings;
- alter authoritative calibration;
- apply proposed values;
- construct a candidate revision;
- construct a successor revision.

## Architectural Invariants

DOMAIN-0009 establishes the following invariants:

1. Proposal production, engineering evaluation, authority decision, and
   authoritative application are separate powers.

2. Authority decisions are immutable.

3. Decisions apply to complete proposals only.

4. Authority identity does not imply authentication or authorization.

5. Evidence does not confer authority.

6. Engineering findings and severity do not automatically determine authority
   disposition.

7. Authority validation is pure and performs no calibration mutation.

8. Approval is permission for a future controlled operation, not the operation
   itself.

9. DOMAIN-0009 creates no new authoritative calibration revision.

10. AI provenance, AI-generated proposals, or AI-generated engineering analysis
    never confer decision authority.

11. DOMAIN-0006, DOMAIN-0007, and DOMAIN-0008 remain frozen sources of their
    respective concepts.

## Deferred Responsibilities

DOMAIN-0009 intentionally does not implement:

- controlled calibration application;
- calibration mutation;
- candidate-revision construction;
- successor-revision construction;
- partial proposal approval;
- persistent decision storage;
- decision supersession repositories;
- users or organizations;
- authentication;
- roles or RBAC;
- permission or authority grants;
- credentials;
- delegation;
- digital signatures;
- executable authority-policy engines;
- canonical decision serialization;
- decision content hashing;
- trusted persistent evaluation identity;
- evaluator-version identity;
- complete-rule-coverage policy;
- deployment;
- release;
- flashing;
- ECU binary behavior;
- vendor calibration formats;
- CAN, OBD, or UDS behavior;
- Basemap calculations;
- automatic tuning or optimization;
- AI self-approval.

## Integrity Limitation

DOMAIN-0009 verifies that the retained evaluation declares context consistent
with the retained proposal.

It does not independently prove that an evaluation was produced by a trusted
persistent evaluator or has not been reconstructed elsewhere with matching
identities.

Canonical serialization, content-addressed identity, signatures,
evaluator-version identity, and persistent artifact-integrity enforcement
remain future infrastructure concerns.

DOMAIN-0009 must not invent those mechanisms locally because doing so would
duplicate or prematurely redefine cross-domain integrity semantics.

## Consequences

StandAIlone gains an explicit immutable governance-decision layer between
engineering evaluation and future controlled application.

The architecture preserves a defensible separation between:

`Proposal -> Evaluation/Findings -> Authority Decision -> Future Controlled Application`

Future controlled-application functionality can require an appropriate approved
decision before producing a successor authoritative revision without allowing
DOMAIN-0009 itself to mutate calibration truth.