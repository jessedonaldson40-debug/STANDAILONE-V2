# ADR-0012: Controlled Calibration Application and Successor Revision Construction

## Status

Proposed

## Context

DOMAIN-0006 establishes immutable authoritative calibration revisions and
explicit predecessor lineage through `CalibrationRevision.parent_revision_id`.

DOMAIN-0007 establishes immutable calibration proposals against one exact
authoritative base revision. Proposal validation verifies calibration identity,
base-revision identity, addressed cells, dimensional compatibility, and each
change's expected-current value.

DOMAIN-0008 establishes immutable engineering rule evaluations and findings over
authoritative or proposed calibration values.

DOMAIN-0009 establishes immutable governance decisions over one complete
proposal and its exact proposed-value evaluation.

The remaining state-transition boundary is controlled application:

> How may an exact approved proposal become new authoritative calibration truth
> without modifying its predecessor, bypassing governance, accepting stale
> assumptions, partially applying changes, or silently changing unrelated
> calibration content?

DOMAIN-0010 establishes that boundary.

The governing lifecycle is:

`Authoritative Revision -> Proposal -> Evaluation -> Authority Decision -> Controlled Application -> Successor Authoritative Revision`

Application is the first stage in this lifecycle that is permitted to create new
authoritative calibration values.

## Decision

Introduce controlled calibration application under
`standailone.calibration`.

DOMAIN-0010 introduces:

- `CalibrationApplicationRecord`
- `CalibrationApplicationResult`
- `CalibrationApplicationError`
- `InvalidCalibrationApplicationError`
- `CalibrationApplicationConflictError`
- `apply_calibration_authority_decision`

A successful application consumes:

- an explicit application identity;
- one exact `CalibrationAuthorityDecision`;
- one exact authoritative `CalibrationRevision`;
- an explicit successor revision identity;
- an optional successor description.

It produces:

- one immutable `CalibrationApplicationRecord`;
- one new immutable successor `CalibrationRevision`;
- one immutable `CalibrationApplicationResult` binding those artifacts.

## Governing Invariant

An approved proposal may create new authoritative calibration truth only through
a deterministic, atomic transition from the exact authoritative revision
against which that proposal was validated, evaluated, and authorized.

Application never edits authoritative history.

Successful application creates a new immutable successor revision whose parent
is the exact governed base revision.

## Separation of Powers

DOMAIN-0010 preserves the existing separation:

`Proposal != Evaluation != Decision != Application != Deployment`

The responsibilities remain:

- DOMAIN-0006 owns authoritative calibration representation and revision
  lineage.
- DOMAIN-0007 owns requested calibration changes and optimistic concurrency
  assumptions.
- DOMAIN-0008 owns engineering evaluation and findings.
- DOMAIN-0009 owns governance decisions.
- DOMAIN-0010 owns controlled construction of successor authoritative
  calibration state.

DOMAIN-0010 does not become another proposal, rule, authority-policy, security,
deployment, or ECU-communication layer.

## Application Authorization

Only a `CalibrationAuthorityDecision` with disposition `APPROVED` may be
applied.

`REJECTED` decisions cannot be applied.

`DEFERRED` decisions cannot be applied.

DOMAIN-0010 invokes the existing DOMAIN-0009 authority validator rather than
duplicating its proposal/evaluation coherence rules.

An APPROVED decision containing engineering violations remains structurally
applicable.

A REJECTED decision containing only passing engineering findings remains
non-applicable.

This preserves the DOMAIN-0008 and DOMAIN-0009 distinction between engineering
findings and governance authority.

## Base Revision Binding

The supplied authoritative base revision must match the governed proposal.

Application requires:

- base calibration identity equal to proposal calibration identity;
- base revision identity equal to proposal base-revision identity.

DOMAIN-0010 does not search for, infer, or substitute another base revision.

## Time-of-Application Proposal Validation

Authority approval does not make proposal assumptions permanently valid.

Immediately before constructing successor state, DOMAIN-0010 invokes the
existing DOMAIN-0007 `validate_calibration_proposal` operation against the
supplied authoritative base revision.

This revalidates, among other predecessor guarantees:

- calibration identity;
- base-revision identity;
- addressed-cell existence;
- value dimensional compatibility;
- expected-current values against actual current authoritative values.

A proposal that was valid when approved can therefore become non-applicable if
the supplied authoritative state no longer satisfies the proposal's
expected-current assumptions.

Approval does not defeat optimistic concurrency.

## Atomic Application

Application is atomic at the DOMAIN-0010 contract boundary.

Either all changes in the governed proposal are incorporated into the returned
successor revision or no successful `CalibrationApplicationResult` is returned.

DOMAIN-0010 does not support:

- partial application;
- skip-invalid-and-continue behavior;
- best-effort application;
- silent omission;
- fallback values;
- last-write-wins conflict resolution.

DOMAIN-0007 already guarantees that a proposal cannot target the same cell more
than once.

## Immutable Table Reconstruction

DOMAIN-0006 represents authoritative table values as immutable row-major tuples.

DOMAIN-0010 preserves that model.

For affected tables, controlled application:

1. retains the exact immutable `CalibrationTableDefinition`;
2. preserves axes, breakpoints, quantity definitions, table identity, shape,
   description, and dimensional semantics;
3. deterministically resolves each governed cell coordinate to its row-major
   value position;
4. substitutes only the approved proposed values;
5. constructs a new immutable `CalibrationTable`.

Unaffected tables may be retained directly because DOMAIN-0006 calibration
tables are immutable.

Table ordering remains unchanged.

Untargeted values remain unchanged.

## Addressing Semantics

DOMAIN-0010 follows the same deterministic row-major coordinate semantics used
by DOMAIN-0006 `CalibrationTable.resolve`.

Scalar tables use an empty coordinate.

One-dimensional curve coordinates select one row-major position.

Two-dimensional map coordinates select one deterministic row-major position.

DOMAIN-0010 currently performs its own internal flat-index calculation matching
the frozen DOMAIN-0006 addressing rules.

This duplication is accepted within the current frozen-domain boundary but is a
future consolidation candidate if shared immutable addressing infrastructure is
introduced.

DOMAIN-0010 must not modify frozen DOMAIN-0006 solely to remove this local
duplication.

## Successor Revision

A successful application constructs a new `CalibrationRevision`.

The successor:

- uses the explicitly supplied successor revision identity;
- retains the base calibration identity;
- contains the deterministically reconstructed successor tables;
- sets `parent_revision_id` to the exact supplied base revision identity;
- may contain an optional validated description.

The successor revision identity is never generated implicitly.

The successor revision identity must differ from the base revision identity.

The predecessor revision remains unchanged.

## Revision Lineage

DOMAIN-0006 already provides authoritative predecessor lineage through:

`CalibrationRevision.parent_revision_id`

DOMAIN-0010 reuses that established contract.

It does not introduce competing revision-lineage fields or modify
`CalibrationRevision`.

For a transition:

`R1 -> R2`

DOMAIN-0010 requires:

`R2.parent_revision_id == R1.revision_id`

## Application Record

`CalibrationApplicationRecord` is an immutable forensic trace connecting
governance authority to successor calibration truth.

It contains:

- `application_id`
- exact `CalibrationAuthorityDecision`
- `base_revision_id`
- `successor_revision_id`

The record requires:

- exact identifier types;
- an exact `CalibrationAuthorityDecision`;
- an `APPROVED` decision;
- a coherent DOMAIN-0009 decision;
- base identity equal to the decision's governed proposal base;
- successor identity different from base identity.

A public application record must not be constructible in a way that falsely
claims a rejected, deferred, mismatched, or incoherent decision produced
authoritative successor state.

## Application Result

`CalibrationApplicationResult` binds:

- one exact `CalibrationApplicationRecord`;
- one exact successor `CalibrationRevision`.

The result requires:

- record successor identity equal to successor revision identity;
- record base identity equal to successor parent-revision identity;
- successor calibration identity equal to the governed proposal calibration
  identity.

The result does not modify or replace the predecessor domain contracts.

## Forensic Trace

DOMAIN-0010 provides the following governed trace:

`R1 -> P1 -> E1 -> D1 -> A1 -> R2`

where:

- `R1` is the authoritative base revision;
- `P1` is the immutable proposal;
- `E1` is the immutable engineering evaluation;
- `D1` is the immutable authority decision;
- `A1` is the immutable application record;
- `R2` is the new immutable authoritative successor revision.

This trace is represented through retained immutable objects and stable
engineering identifiers.

Persistent repositories, canonical serialization, and cryptographic artifact
integrity remain separate concerns.

## Mutation Boundary

DOMAIN-0010 creates new authoritative calibration state without mutating prior
authoritative state.

It does not mutate:

- the base revision;
- proposal changes;
- the proposal;
- rule evaluations;
- rule findings;
- authority decisions;
- table definitions;
- calibration axes.

Affected tables are reconstructed as new immutable tables.

Unaffected immutable tables may be structurally shared.

## Error Semantics

`CalibrationApplicationError` derives from the existing calibration error
boundary.

`InvalidCalibrationApplicationError` represents malformed or internally invalid
application contracts.

Examples include:

- invalid identifier types;
- invalid application-record members;
- invalid application-result members;
- successor identity equal to base identity;
- application records containing non-approved decisions;
- application records whose base identity disagrees with the governed proposal.

`CalibrationApplicationConflictError` represents structurally valid governed
artifacts that cannot form the requested authoritative transition.

Examples include:

- rejected or deferred authority decisions presented for application;
- decision/proposal/evaluation incoherence;
- supplied base calibration mismatch;
- supplied base revision mismatch;
- stale expected-current values;
- governed addresses that cannot resolve against the supplied base.

DOMAIN-0010 translates established predecessor-domain contract failures at the
application boundary without masking unrelated programming defects.

## Evidence Semantics

DOMAIN-0010 does not introduce an additional generic evidence tuple.

DOMAIN-0007 already governs proposal/change evidence.

DOMAIN-0008 retains rule-set and finding context.

DOMAIN-0009 owns authority-decision rationale and evidence.

Adding application evidence without a concrete execution-evidence requirement
would create ambiguous semantics.

Application-specific execution evidence may be introduced later if a defined
engineering requirement justifies it.

## Adversarial Requirements

DOMAIN-0010 validation must demonstrate:

- scalar application;
- one-dimensional curve application;
- two-dimensional row-major map application;
- multiple changes across multiple tables;
- atomic application;
- preservation of untargeted values;
- preservation of table ordering;
- preservation of table definitions and axes;
- exact successor revision identity;
- exact calibration identity;
- exact predecessor lineage;
- predecessor immutability;
- proposal immutability;
- evaluation immutability;
- authority-decision immutability;
- application-record immutability;
- application-result immutability;
- rejected decisions cannot apply;
- deferred decisions cannot apply;
- approved decisions with engineering violations can structurally apply;
- rejected decisions with passing findings cannot apply;
- stale expected-current values block application after prior approval;
- wrong base revision blocks application;
- wrong calibration blocks application;
- malformed application contracts are rejected;
- application records cannot represent non-approved authority decisions;
- application records cannot misstate the governed base revision.

## Deferred Responsibilities

DOMAIN-0010 intentionally does not implement:

- ECU memory layouts;
- calibration binary encoding;
- checksum algorithms;
- ROM manipulation;
- ECU flashing;
- UDS transport;
- CAN transport;
- OBD behavior;
- deployment;
- vehicle connectivity;
- online programming;
- release distribution;
- rollback execution;
- persistent revision repositories;
- persistent application repositories;
- authentication;
- users or organizations;
- RBAC;
- permission grants;
- credentials;
- delegation;
- digital signatures;
- arbitrary policy execution;
- canonical application serialization;
- application hashing;
- content-addressed revision identity;
- cloud synchronization;
- telemetry feedback;
- automatic tuning;
- optimization;
- Basemap calculations;
- AI-controlled application authority.

## AI Boundary

AI-generated proposals, evaluations, explanations, or recommendations do not
confer authority to apply calibration changes.

DOMAIN-0010 requires an existing coherent APPROVED DOMAIN-0009 decision.

AI cannot bypass the authority-decision boundary or self-authorize a successor
revision through DOMAIN-0010.

## Frozen Predecessors

DOMAIN-0010 treats DOMAIN-0006 through DOMAIN-0009 as frozen.

It consumes their public contracts and validation behavior without weakening or
modifying them.

The accepted DOMAIN-0009 predecessor is:

`9f65abf8d9e76a8a383ec69ea3451128daf5ec49`

## Consequences

StandAIlone gains a governed state-transition mechanism from approved proposed
calibration values to new authoritative calibration truth.

The system can now distinguish, trace, and independently govern:

- existing authoritative calibration;
- requested changes;
- engineering findings;
- authority decisions;
- controlled application;
- successor authoritative calibration.

The result is not merely a mechanism that changes calibration numbers.

It is an auditable, immutable, concurrency-aware calibration state-transition
model in which authoritative history is preserved and each successful successor
can be traced back through the complete governed decision chain.