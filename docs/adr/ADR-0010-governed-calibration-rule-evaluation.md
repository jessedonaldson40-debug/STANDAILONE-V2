# ADR-0010: Governed Calibration Rule Evaluation

## Status

Proposed for architectural review after DOMAIN-0008 implementation.

## Context

DOMAIN-0006 establishes immutable authoritative calibration revisions and
deterministic cell resolution. DOMAIN-0007 establishes immutable change
proposals bound to an exact calibration and base revision. The platform needs
to evaluate explicit engineering constraints against either authoritative
cell values or proposed values without creating a competing calibration
representation or changing either input.

Rules must have deterministic physical meaning. A rule must not encode an
implicit approval decision, and an evaluation must not create a candidate
revision or make a proposal authoritative.

## Decision

Add immutable rule contracts and pure evaluators under
`standailone.calibration`. The supported rule types are:

- `MinimumCalibrationRule`: violation only when value `< minimum`.
- `MaximumCalibrationRule`: violation only when value `> maximum`.
- `BoundedCalibrationRule`: inclusive interval `minimum <= value <= maximum`.
- `ExactCalibrationRule`: exact canonical physical equality.

Each rule contains an exact canonical `AutomotiveQuantityDefinition`,
`RuleSeverity`, stable identity, rationale, optional description, and optional
immutable `EvidenceReference` tuple. Each type accepts only the threshold
fields meaningful to that rule. Thresholds reuse `QuantityValue`; no second
quantity abstraction is introduced. Physical comparisons use exact `Decimal`
canonical magnitudes without tolerance or float comparison. Equivalent
compatible units produce the same result. Absolute Celsius and Kelvin are
handled as affine absolute-temperature units; delta Celsius is not treated as
an absolute-temperature value.

`RuleSeverity` is limited to `ADVISORY`, `WARNING`, `ERROR`, and `CRITICAL` and
expresses engineering significance only. It has no blocking, approval,
authority, release, or deployment behavior.

Findings use `PASS`, `VIOLATION`, `NOT_APPLICABLE`, and `INDETERMINATE`.
Violations and other dispositions are ordinary immutable findings, never
exceptions. `INDETERMINATE` is reserved for an applicable quantity whose
catalog semantics require reference context that is absent. Malformed
contracts and evaluation failures raise rule-specific exceptions instead.

Applicability is determined by exact semantic quantity identity, not dimension
alone. Explicit one-cell evaluation reports a quantity mismatch as
`NOT_APPLICABLE`. Table and revision evaluation filter unrelated rules and
targets before cell processing, so unrelated cells do not generate findings.

Every evaluation declares `AUTHORITATIVE` or `PROPOSED` value role. Proposed
findings carry exact proposal and change identities. Authoritative findings
cannot carry either identity. Proposal evaluation first calls the frozen
DOMAIN-0007 `validate_calibration_proposal`, preserves its errors, and
evaluates each proposed `QuantityValue` directly against its target. It creates
no temporary, overlay, or candidate revision.

`CalibrationRuleSet` is a nonempty immutable ordered snapshot with unique rule
identities. Evaluations retain that exact object. Findings retain deterministic
rule, evaluation, calibration, revision, table-local cell, role, value,
disposition, severity, and explanation context. Finding identity is a
deterministic composite key; no random ID or premature content hash is added.
Rule evidence remains on the rule and is not copied into every finding.
Evidence references support rationale but do not claim that evidence has been
externally verified.

## Error Semantics

- `CalibrationRuleError` is the rule-specific base error.
- `InvalidCalibrationRuleError` identifies malformed rules, rule sets,
  findings, or evaluation result contracts.
- `CalibrationRuleEvaluationError` identifies a request that cannot be
  evaluated correctly, including an unresolved target.

`PASS`, `VIOLATION`, `NOT_APPLICABLE`, and `INDETERMINATE` are domain results,
not errors. Frozen DOMAIN-0006 and DOMAIN-0007 errors and contracts are not
modified for rule evaluation.

## Architectural Invariants

- Evaluation is read-only and does not apply or correct a change.
- Rules evaluate the authoritative DOMAIN-0006 tables and cells directly.
- A proposed value is evaluated directly from its validated DOMAIN-0007
  change; no alternate table or revision is introduced.
- Rules and findings do not grant approval, authority, safety, release, or
  deployment status.
- The future Basemap Constructor emits a DOMAIN-0007 proposal, which can be
  evaluated here, and cannot suppress findings, self-approve, mutate
  authoritative calibration, or create a successor revision.
- Rule ordering and cell traversal are supplied-order and row-major,
  respectively; evaluation injects or sorts no rules.

## Boundaries and Deferred Work

DOMAIN-0008 does not implement mutation, automatic correction, proposal
application, candidate revisions, approval or authority, release policy,
callbacks, expression languages, gradients, neighbor/region or cross-table
rules, interpolation, telemetry, physics execution, statistical or learned
rules, AI recommendations, Basemap equations, optimization, ECU/binary/
transport/vendor behavior, flashing, or deployment.

Persistent rule storage and rule-set versioning are deferred. Stable
identifiers and immutable in-memory snapshots do not establish repository-wide
identity/content enforcement. Canonical serialization of rules and rule sets
is also a future repository concern; this decision does not claim that
arbitrary in-memory rules have a canonical serialized representation.

## Consequences

The platform has a small deterministic rule vocabulary that can evaluate
authoritative and proposed values without changing calibration state. Later
governance and controlled application can consume traceable findings without
confusing engineering significance with authority.
