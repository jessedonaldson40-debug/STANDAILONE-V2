# DOMAIN-0010: Controlled Calibration Application and Successor Revision Construction

## Objective

Introduce the controlled state-transition boundary that converts one exact
approved calibration proposal into one new immutable authoritative successor
revision.

The governed calibration lifecycle is now:

`Authoritative Revision -> Proposal -> Evaluation -> Authority Decision -> Controlled Application -> Successor Authoritative Revision`

DOMAIN-0010 owns only the controlled application and successor-construction
stage.

It does not own proposal creation, engineering evaluation, authority policy,
deployment, ECU communication, or flashing.

## Frozen Predecessor

DOMAIN-0010 is developed directly from the accepted DOMAIN-0009 implementation
commit:

`9f65abf8d9e76a8a383ec69ea3451128daf5ec49`

DOMAIN-0006 through DOMAIN-0009 remain frozen.

DOMAIN-0010 consumes their existing contracts without weakening or modifying
them.

## Architecture

The governing separation is:

`Proposal != Evaluation != Decision != Application != Deployment`

The domain responsibilities remain:

- DOMAIN-0006 owns immutable authoritative calibration revisions and revision
  lineage.
- DOMAIN-0007 owns immutable requested calibration changes and
  expected-current-value concurrency assumptions.
- DOMAIN-0008 owns immutable engineering evaluation and findings.
- DOMAIN-0009 owns immutable governance decisions.
- DOMAIN-0010 owns controlled authoritative state transition.

Successful application creates new authoritative truth.

It never edits existing authoritative history.

## Public Contracts

DOMAIN-0010 introduces:

- `CalibrationApplicationRecord`
- `CalibrationApplicationResult`
- `CalibrationApplicationError`
- `InvalidCalibrationApplicationError`
- `CalibrationApplicationConflictError`
- `apply_calibration_authority_decision`

These contracts are publicly exported through `standailone.calibration`.

## Application Input

`apply_calibration_authority_decision` consumes:

- `application_id: EngineeringIdentifier`
- `decision: CalibrationAuthorityDecision`
- `base_revision: CalibrationRevision`
- `successor_revision_id: EngineeringIdentifier`
- optional successor description

The application identity and successor revision identity are explicit.

DOMAIN-0010 does not generate engineering identities implicitly.

## Authority Requirement

Only an exact `APPROVED` DOMAIN-0009 decision may advance through controlled
application.

`REJECTED` cannot be applied.

`DEFERRED` cannot be applied.

DOMAIN-0010 invokes the existing DOMAIN-0009 validation contract before
application.

It does not duplicate or reinterpret DOMAIN-0009 proposal/evaluation binding
rules.

## Findings versus Application

Application authority remains independent from engineering findings.

An APPROVED decision can structurally contain engineering violations and still
be eligible for controlled application.

A REJECTED decision cannot be applied even when every engineering finding is
PASS.

DOMAIN-0010 does not introduce a second authority-policy system after the
DOMAIN-0009 decision has already been made.

## Exact Base Binding

The supplied authoritative base must match the governed proposal.

Application requires:

- proposal calibration identity equal to base calibration identity;
- proposal base-revision identity equal to supplied base revision identity.

DOMAIN-0010 does not search for or substitute another revision.

## Time-of-Application Concurrency Validation

An authority decision can be valid while the state it approved later becomes
stale.

For that reason, DOMAIN-0010 reruns the frozen DOMAIN-0007
`validate_calibration_proposal` operation immediately before constructing new
authoritative state.

This rechecks the proposal against the authoritative base actually supplied for
application.

The validation includes expected-current-value comparison.

Therefore:

> Prior approval does not override current authoritative state.

If an expected-current value no longer matches, application fails.

This creates a deliberate optimistic-concurrency barrier between authority
decision and authoritative state transition.

## Atomicity

Controlled application is atomic at the DOMAIN-0010 boundary.

Either all proposal changes appear in the successful successor or no successful
application result is returned.

DOMAIN-0010 does not implement:

- partial application;
- best-effort application;
- skip-invalid behavior;
- last-write-wins;
- fallback calibration values;
- silent omission of failed changes.

DOMAIN-0007 already guarantees unique proposal addresses, so a proposal cannot
contain multiple changes competing for the same cell.

## Table Reconstruction

DOMAIN-0006 stores authoritative table values as immutable row-major tuples.

DOMAIN-0010 retains that representation.

For an affected table:

1. the exact `CalibrationTableDefinition` is retained;
2. the existing immutable authoritative values are used as the starting state;
3. governed proposal coordinates are deterministically converted to row-major
   flat indexes;
4. only targeted values are replaced;
5. a new immutable `CalibrationTable` is constructed.

Untargeted values remain unchanged.

Table definitions remain unchanged.

Axes and breakpoints remain unchanged.

Table ordering remains unchanged.

Unaffected immutable tables may be retained directly.

## Scalar, Curve, and Map Application

DOMAIN-0010 application is validated across the existing DOMAIN-0006 supported
table forms.

### Scalar

An empty coordinate targets the scalar value.

### Curve

One integer coordinate selects one value from a one-dimensional row-major
table.

### Map

Two integer coordinates select one value from a two-dimensional row-major
table.

Tests explicitly exercise the DOMAIN-0006 row-major behavior so application
cannot silently reinterpret addressing semantics.

## Addressing Duplication

DOMAIN-0010 currently contains a local flat-index calculation matching the
frozen DOMAIN-0006 `CalibrationTable.resolve` coordinate semantics.

This avoids modifying a frozen predecessor merely to extract a new shared
helper.

The duplication is narrow and explicitly tested across scalar, curve, and map
cases.

Potential future consolidation of immutable coordinate-index calculation is
recorded as a follow-up rather than changing DOMAIN-0006 during DOMAIN-0010.

## Successor Revision Construction

A successful application constructs one new immutable
`CalibrationRevision`.

The successor:

- receives the caller-supplied successor revision identity;
- preserves the authoritative calibration identity;
- contains the deterministically reconstructed table tuple;
- sets `parent_revision_id` to the exact supplied base revision identity;
- may carry an optional validated description.

The predecessor revision remains unchanged.

The successor revision identity must differ from the predecessor identity.

## Lineage

DOMAIN-0006 already defines revision lineage using:

`CalibrationRevision.parent_revision_id`

DOMAIN-0010 uses that existing contract directly.

For:

`R1 -> R2`

the transition requires:

`R2.parent_revision_id == R1.revision_id`

No duplicate lineage representation is introduced on
`CalibrationRevision`.

## Application Record

`CalibrationApplicationRecord` provides immutable forensic traceability from
governance authority to successor revision identity.

It retains:

- application identity;
- exact authority decision;
- exact base-revision identity;
- exact successor-revision identity.

The record itself enforces minimum historical truth conditions.

It cannot validly represent:

- a REJECTED decision as an application;
- a DEFERRED decision as an application;
- an incoherent authority decision;
- a base revision different from the decision's governed proposal base;
- a successor revision identity equal to the base revision identity.

This prevents public record construction from falsely claiming an unauthorized
state transition occurred.

## Application Result

`CalibrationApplicationResult` binds:

- one exact `CalibrationApplicationRecord`;
- one exact successor `CalibrationRevision`.

The result verifies:

- successor identity matches the record;
- successor parent identity matches the record base;
- successor calibration identity matches the governed proposal calibration.

The result is immutable.

## Forensic Chain

DOMAIN-0010 establishes the complete governed transition chain:

`R1 -> P1 -> E1 -> D1 -> A1 -> R2`

Where:

- `R1` is the authoritative predecessor revision;
- `P1` is the governed proposal;
- `E1` is the retained engineering evaluation;
- `D1` is the authority decision;
- `A1` is the controlled application record;
- `R2` is the authoritative successor revision.

No predecessor object must be mutated to create this chain.

## Immutability

Focused tests verify that successful application does not mutate:

- the predecessor revision;
- the proposal;
- the evaluation;
- the authority decision.

Application records and application results are immutable.

Affected calibration tables are reconstructed.

Unaffected immutable tables may be structurally shared because their state
cannot be changed through their contracts.

## Error Boundary

DOMAIN-0010 introduces:

### `CalibrationApplicationError`

Base controlled-application error derived from the calibration error boundary.

### `InvalidCalibrationApplicationError`

Represents malformed or internally invalid application contracts.

Examples include:

- wrong application identity type;
- wrong successor identity type;
- wrong decision type;
- wrong base-revision type;
- successor identity equal to base identity;
- malformed application records;
- malformed application results;
- application records containing non-approved decisions;
- record base identity inconsistent with the governed proposal.

### `CalibrationApplicationConflictError`

Represents valid governed artifacts that cannot form the requested
authoritative transition.

Examples include:

- REJECTED or DEFERRED decisions presented for application;
- authority-decision coherence failure;
- calibration identity mismatch;
- base-revision mismatch;
- stale proposal expected-current values;
- governed cells that cannot be resolved against the supplied authoritative
  base.

Known predecessor-domain failures are translated at the controlled-application
boundary.

Unexpected programming failures are not intentionally swallowed by broad
exception handling.

## Exception Discipline

The initial DOMAIN-0010 implementation candidate used broad exception catches
around predecessor validation and cell resolution.

Adversarial review rejected that approach.

The implementation was tightened to catch established predecessor-domain
exception boundaries specifically:

- `CalibrationAuthorityError`
- `CalibrationProposalError`
- `InvalidCalibrationError`

This preserves meaningful controlled-application conflict semantics without
misrepresenting arbitrary programming defects as ordinary governance conflicts.

## Static Typing Discipline

The internal application change map retains proposed values as
`QuantityValue`.

The initial implementation candidate temporarily used `object` during early
construction.

That was tightened before acceptance so the internal representation reflects
the actual frozen calibration value type.

## Test Strategy

DOMAIN-0010 focused tests cover:

- approved scalar transition;
- predecessor immutability;
- exact scalar replacement;
- exact one-dimensional curve replacement;
- exact two-dimensional row-major map replacement;
- multiple changes across different tables;
- atomic transitions;
- preservation of untargeted values;
- table-order preservation;
- affected table reconstruction;
- exact table-definition preservation;
- exact axis preservation;
- application-record traceability;
- application-record immutability;
- application-result immutability;
- proposal immutability;
- evaluation immutability;
- decision immutability;
- rejection of REJECTED authority;
- rejection of DEFERRED authority;
- APPROVED decisions with violations remaining structurally applicable;
- REJECTED decisions with PASS findings remaining non-applicable;
- stale expected-current-value conflicts;
- wrong base-revision conflicts;
- wrong calibration conflicts;
- successor/predecessor identity collision;
- description validation;
- optional successor description;
- exact identifier typing;
- exact decision typing;
- exact base-revision typing;
- malformed application-record contracts;
- malformed application-result successor identity;
- malformed application-result lineage;
- no partial successor on application failure;
- application-record rejection of non-approved decisions;
- application-record rejection of governed-base mismatch.

Parameterized tests expand several test functions into multiple runtime cases.

## Adversarial Review

The initial core passed functional tests but adversarial review identified an
important public-contract weakness:

`CalibrationApplicationRecord` could originally be manually constructed using a
non-approved or mismatched decision context even though
`apply_calibration_authority_decision` would refuse that transition.

The record constructor was strengthened before public exposure.

The corrected record now requires:

- APPROVED authority;
- coherent DOMAIN-0009 decision;
- governed base identity matching the proposal;
- distinct successor identity.

A proposed test attempting to manufacture an internally inconsistent
DOMAIN-0008 evaluation was removed because DOMAIN-0008's own immutable
constructor correctly rejects that impossible state before DOMAIN-0010 can
receive it.

This preserves domain ownership rather than bypassing predecessor invariants
solely for test construction.

## Current Validation Evidence

At the current pre-documentation checkpoint:

- DOMAIN-0010 focused application suite: `36 passed`
- complete repository regression suite: `405 passed`
- accepted DOMAIN-0009 predecessor suite: `369 passed`
- repository-wide Ruff lint: passed
- repository-wide Ruff format verification: passed
- `git diff --check`: passed
- DOMAIN-0010 public API smoke test: passed
- working changes remain restricted to the intended DOMAIN-0010 files

The final deterministic DOMAIN-0010 validation script must reproduce these
gates before commit.

## Frozen-Domain Protection

DOMAIN-0010 must not modify accepted DOMAIN-0006 through DOMAIN-0009
implementation or test contracts.

The accepted predecessor commit is:

`9f65abf8d9e76a8a383ec69ea3451128daf5ec49`

The DOMAIN-0010 deterministic validation procedure must verify that frozen
predecessor paths remain unchanged.

## Evidence Boundary

DOMAIN-0010 does not add a generic application-evidence collection.

Proposal/change evidence remains governed by DOMAIN-0007.

Engineering evaluation context remains governed by DOMAIN-0008.

Decision rationale and decision evidence remain governed by DOMAIN-0009.

Application-specific evidence should only be introduced once the platform has a
defined execution artifact that requires representation.

This avoids creating multiple ambiguous evidence channels for the same state
transition.

## Persistent Integrity Boundary

DOMAIN-0010 creates in-memory immutable traceability contracts.

It does not independently establish:

- persistent repository integrity;
- canonical calibration serialization;
- content-addressed revision identity;
- canonical application serialization;
- application hashing;
- digital signatures;
- durable decision/application lineage storage.

Those require cross-domain persistence and artifact-integrity architecture.

## AI Boundary

AI-generated calibration proposals, rule evaluations, analyses, or
recommendations do not grant permission to create authoritative successor
state.

Controlled application requires a coherent APPROVED DOMAIN-0009 authority
decision.

DOMAIN-0010 does not implement AI self-approval or AI-controlled release of
authoritative calibration changes.

## Deferred Responsibilities

DOMAIN-0010 intentionally defers:

- persistent revision repositories;
- persistent decision repositories;
- persistent application repositories;
- revision rollback execution;
- application reversal;
- branch/merge semantics for calibration revisions;
- canonical application serialization;
- calibration-content hashing;
- application hashing;
- cryptographic signing;
- authentication;
- organizations or user accounts;
- RBAC;
- permission grants;
- credentials;
- delegation;
- policy scripting;
- ECU memory addressing;
- ROM layouts;
- binary calibration representation;
- checksums;
- flashing;
- CAN;
- OBD;
- UDS;
- vehicle connectivity;
- online programming;
- deployment;
- release distribution;
- telemetry feedback;
- automatic tuning;
- optimization;
- Basemap calculations;
- model-derived calibration application;
- AI-controlled authority.

## Implementation Boundary

The initial DOMAIN-0010 implementation is intentionally narrow.

It provides a deterministic authoritative state transition.

It does not attempt to solve the entire calibration deployment lifecycle.

The next architectural layers can consume DOMAIN-0010 successor revisions while
retaining the complete governed forensic chain that led to their creation.

## Governing Result

The DOMAIN-0010 governing result is:

> An APPROVED authority decision can produce one new authoritative calibration
> revision only when the exact governed proposal still applies to the exact
> current authoritative base.

And:

> Successful application preserves authoritative history, applies the complete
> proposal atomically, changes no unrelated calibration state, and records the
> governance chain that created the successor.