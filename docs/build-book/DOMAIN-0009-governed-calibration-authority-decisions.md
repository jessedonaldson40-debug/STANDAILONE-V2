# DOMAIN-0009: Governed Calibration Authority Decisions

## Objective

Introduce the immutable governance-decision boundary between DOMAIN-0008
engineering findings and future controlled calibration application.

The governed calibration lifecycle is:

`Authoritative Revision -> CalibrationProposal -> Rule Evaluation/Findings -> Authority Decision -> future controlled application -> future successor revision`

DOMAIN-0009 ends at the authority decision.

It does not apply calibration changes or create new authoritative calibration
state.

## Frozen Predecessor

DOMAIN-0009 is developed from the accepted DOMAIN-0008 implementation commit:

`2e06bbfb2504c6614b3b0e22444f1e2b34d4c81f`

DOMAIN-0006, DOMAIN-0007, and DOMAIN-0008 remain frozen.

DOMAIN-0009 does not modify predecessor calibration model, proposal, rule,
finding, or evaluation contracts.

## Architecture

DOMAIN-0009 preserves the following separation of powers:

`Proposal != Evaluation != Decision != Application`

Each layer owns a distinct concept:

- DOMAIN-0006 owns authoritative calibration state.
- DOMAIN-0007 owns requested calibration changes.
- DOMAIN-0008 owns engineering evaluation and findings.
- DOMAIN-0009 owns governance decisions.
- Future controlled application will own authorized calibration state
  transition.

No layer may silently absorb the responsibility of another.

## Public Contracts

DOMAIN-0009 introduces:

- `CalibrationDecisionDisposition`
- `CalibrationAuthorityDecision`
- `CalibrationAuthorityError`
- `InvalidCalibrationAuthorityError`
- `CalibrationAuthorityConflictError`
- `validate_calibration_authority_decision`

These contracts are publicly exported through `standailone.calibration`.

## Decision Disposition

`CalibrationDecisionDisposition` contains exactly:

- `APPROVED`
- `REJECTED`
- `DEFERRED`

### APPROVED

The exact retained proposal under the exact retained evaluation may advance to
a future controlled-application stage.

Approval does not apply the proposal and does not mean the calibration has been
released, deployed, flashed, or proven universally safe.

### REJECTED

The exact retained proposal is not permitted to advance under the decision.

The proposal and decision remain immutable historical engineering records.

### DEFERRED

The decision does not assert terminal approval or rejection.

Further review or additional evidence can be represented through rationale and
decision evidence without introducing overlapping decision states.

## Authority Decision Contract

`CalibrationAuthorityDecision` is immutable.

It retains:

- `decision_id: EngineeringIdentifier`
- `authority_id: EngineeringIdentifier`
- `proposal: CalibrationProposal`
- `evaluation: CalibrationRuleEvaluation`
- `disposition: CalibrationDecisionDisposition`
- mandatory nonblank trimmed rationale
- optional immutable decision-specific evidence

Identifiers use the canonical `EngineeringIdentifier` contract.

Decision evidence uses the canonical `EvidenceReference` contract.

## Authority Identity Boundary

`authority_id` identifies the authority asserting a decision.

It does not prove:

- authentication;
- authorization;
- permission;
- organizational role;
- credential validity;
- delegation;
- digital signature validity.

DOMAIN-0009 records governance decisions without prematurely introducing a
security, identity-management, or organizational authorization subsystem.

Identity and authorization remain separate concepts.

## Whole-Proposal Governance

A DOMAIN-0009 decision governs one complete immutable
`CalibrationProposal`.

Individual `CalibrationCellChange` objects cannot be independently approved or
rejected by this domain.

Partial proposal approval is deliberately unsupported.

If only a subset of changes should proceed, that subset must become another
governed proposal with its own:

- proposal identity;
- DOMAIN-0007 validation;
- DOMAIN-0008 evaluation;
- DOMAIN-0009 decision.

This prevents the authority layer from silently manufacturing a different
proposal.

## Evaluation Binding

A decision retains the exact immutable `CalibrationRuleEvaluation` reviewed by
the authority.

Pure validation requires:

- `RuleValueRole.PROPOSED`;
- evaluation proposal identity matching proposal identity;
- evaluation calibration identity matching proposal calibration identity;
- evaluation revision identity matching proposal base-revision identity.

The retained evaluation carries its immutable DOMAIN-0008 rule-set snapshot.

An authoritative-value evaluation cannot substitute for a proposal
evaluation.

## Engineering Findings versus Authority Decisions

Engineering findings remain independent from governance decisions.

DOMAIN-0009 does not implement these implications:

- `PASS -> APPROVED`
- `VIOLATION -> REJECTED`
- `CRITICAL -> REJECTED`
- `INDETERMINATE -> DEFERRED`

Focused tests explicitly demonstrate:

- `APPROVED` can structurally coexist with a rule violation;
- `REJECTED` can structurally coexist with passing findings.

These tests prove separation of engineering findings from authority
disposition.

They do not prescribe operational policy.

Future governance policy may constrain allowed decisions without changing the
fundamental DOMAIN-0009 decision representation.

## Rationale and Evidence

Every decision requires explicit nonblank trimmed rationale.

Decision-specific evidence is optional.

When supplied, decision evidence:

- must be an immutable tuple;
- must contain exact `EvidenceReference` instances;
- must not contain duplicate evidence identities.

Evidence can support decision rationale.

Evidence cannot confer authority.

## Error Boundary

DOMAIN-0009 uses:

### `CalibrationAuthorityError`

Base calibration-authority error.

### `InvalidCalibrationAuthorityError`

Raised for malformed or semantically invalid authority contracts.

### `CalibrationAuthorityConflictError`

Raised when structurally valid authority data conflicts with the retained
governed proposal/evaluation context.

Decision dispositions remain domain results rather than exceptions.

## Pure Validation

`validate_calibration_authority_decision` validates proposal/evaluation
coherence without mutation.

Validation does not:

- modify the decision;
- modify the proposal;
- modify the evaluation;
- modify findings;
- modify authoritative calibration;
- apply proposed values;
- create candidate calibration state;
- construct a successor revision.

## Test Strategy

DOMAIN-0009 focused tests cover:

- exact disposition vocabulary;
- exact engineering-identifier typing;
- decision immutability;
- mandatory nonblank trimmed rationale;
- immutable evidence representation;
- duplicate evidence rejection;
- valid proposal/evaluation binding;
- rejection of authoritative-value evaluations;
- mismatched proposal identity;
- mismatched calibration identity;
- mismatched base-revision identity;
- approval coexisting with engineering violations;
- rejection coexisting with passing findings;
- validation without proposal/evaluation mutation;
- invalid contract types;
- exact decision-type validation.

Parameterized tests expand several test functions into multiple runtime cases.

## Current Validation Evidence

At the current development checkpoint:

- DOMAIN-0009 focused tests: `20 passed`
- complete repository test suite: `369 passed`
- frozen predecessor regression floor: `349 passed`
- repository-wide Ruff lint: passed
- repository-wide Ruff format verification: passed
- `git diff --check`: passed
- public DOMAIN-0009 calibration imports: passed
- VS Code/Pylance import diagnostics: resolved by selecting the repository
  `.venv`

Nothing is staged or committed at this checkpoint.

## Frozen-Domain Protection

DOMAIN-0009 must not modify:

- DOMAIN-0006 authoritative calibration contracts;
- DOMAIN-0007 proposal contracts;
- DOMAIN-0008 rule/evaluation contracts;
- their associated focused tests;
- their frozen ADR and Build Book records.

The DOMAIN-0009 validation procedure must verify these paths remain unchanged.

## Adversarial Review Findings

The implementation was reviewed specifically for:

- identity being confused with authorization;
- findings being confused with decisions;
- rule severity becoming authority policy;
- partial proposal approval;
- proposal/evaluation substitution;
- authoritative evaluation substitution;
- calibration/revision mismatch;
- mutation hidden within validation;
- evidence being treated as authority;
- calibration application leaking into the decision layer;
- predecessor-domain modification.

No controlled-application or calibration-mutation path exists in DOMAIN-0009.

## Integrity Limitation

DOMAIN-0009 verifies that the retained evaluation declares context coherent with
the retained proposal.

It does not independently prove that the evaluation was produced by a trusted
persistent evaluator or that another evaluation with matching declared
identities could not be reconstructed.

The following remain deferred:

- canonical evaluation serialization;
- content-addressed evaluation identity;
- evaluation hashing;
- trusted evaluator identity;
- evaluator-version identity;
- persistent artifact integrity;
- cryptographic signatures.

These concerns require cross-domain integrity and persistence architecture and
must not be invented privately inside DOMAIN-0009.

## Deferred Responsibilities

DOMAIN-0009 intentionally defers:

- controlled proposal application;
- authoritative successor revision construction;
- candidate revisions;
- partial proposal approval;
- decision supersession repositories;
- persistent decision storage;
- authentication;
- organizations and users;
- RBAC;
- permission or authority grants;
- credentials;
- delegation;
- digital signatures;
- executable authority policy;
- complete-rule-coverage policy;
- canonical decision serialization;
- decision hashing;
- deployment;
- calibration release;
- ECU flashing;
- binary generation;
- vendor calibration formats;
- CAN, OBD, or UDS behavior;
- Basemap calculations;
- automatic tuning;
- optimization;
- AI self-approval.

## Governing Invariant

The DOMAIN-0009 governing invariant is:

`Proposal production -> engineering evaluation -> authority decision -> controlled application`

Each stage is independently governed and traceable.

An authority decision can permit a later controlled operation.

It is never the controlled operation itself.