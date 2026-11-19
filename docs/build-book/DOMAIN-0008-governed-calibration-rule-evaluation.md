# DOMAIN-0008: Governed Calibration Rule Evaluation

DOMAIN-0008 adds a deterministic, immutable rule model and pure evaluators for
authoritative calibration cells and validated DOMAIN-0007 proposals.

## Baseline and Scope

- Frozen parent: DOMAIN-0007 commit
  `ba4af569c17b21513df302bc600f5c000bb5690c`.
- Branch: `feature/domain-0008-governed-calibration-rule-evaluation`.
- Regression baseline before DOMAIN-0008: 286 tests.
- Runtime: Python 3.14.x.
- Package boundary: `standailone.calibration`.

The public API is exported by `standailone.calibration`. DOMAIN-0006
calibration definitions, tables, revisions, cells, addresses, identifiers,
quantities, dimensions, and units are reused without modifying the frozen
contracts. DOMAIN-0007 proposal contracts and validation are likewise reused.

## Rule Contracts

The immutable rule types are:

| Contract | Meaning | Threshold fields |
| --- | --- | --- |
| `MinimumCalibrationRule` | Violation iff value is below minimum. | `minimum` |
| `MaximumCalibrationRule` | Violation iff value is above maximum. | `maximum` |
| `BoundedCalibrationRule` | Inclusive interval; violation outside it. | `minimum`, `maximum` |
| `ExactCalibrationRule` | Violation iff canonical physical value differs. | `exact_value` |

Rules share stable `rule_id`, nonblank `name` and `rationale`, canonical
`AutomotiveQuantityDefinition`, `RuleSeverity`, optional trimmed `description`,
and an immutable optional tuple of `EvidenceReference`. Only each rule's
meaningful threshold parameter(s) are accepted. Thresholds use the existing
`QuantityValue`; there is no duplicate quantity abstraction.

Rule identity is supplied and stable. A `CalibrationRuleSet` has a stable ID,
a nonempty immutable tuple of exactly supported rule objects, and unique rule
IDs. Supplied order is retained with no registration, sorting, or injection.
The evaluation retains the exact immutable rule-set snapshot.

`RuleSeverity` values are `ADVISORY`, `WARNING`, `ERROR`, and `CRITICAL`.
Severity describes engineering significance only and has no blocking,
approval, authority, release, or deployment behavior.

## Physical and Semantic Evaluation

Threshold dimensions must match their rule's canonical quantity. Comparisons
use exact `Decimal` canonical magnitudes, without float comparisons or
tolerance. Compatible-unit equivalents therefore yield identical dispositions,
canonical evaluated values, deterministic explanations, and finding keys.
Bounded thresholds are ordered using their canonical magnitudes.

For absolute temperature rules, only the quantity definition's canonical or
preferred display units are authorized. This accepts the catalog's Kelvin and
Celsius units and rejects delta Celsius and other dimension-compatible but
unauthorized units. Affine absolute-temperature conversions use the existing
unit contracts. No unit is accepted merely because its affine conversion is
mathematically possible.

Applicability uses exact `quantity_id`, not dimension equality. Explicit
single-cell evaluation returns `NOT_APPLICABLE` for a semantic quantity
mismatch. Table and revision evaluators filter semantically irrelevant
rule/target pairs before cell traversal. Relevant cells are visited in
row-major order; rules retain supplied order.

The dispositions are:

- `PASS`
- `VIOLATION`
- `NOT_APPLICABLE`
- `INDETERMINATE`

`INDETERMINATE` is only for an applicable quantity whose existing catalog
semantics require reference context that is absent. Findings are normal
results, never exceptions.

## Evaluation Roles and Context

Every evaluation has an explicit `RuleValueRole`:

- `AUTHORITATIVE`: evaluates resolved DOMAIN-0006 cell values and carries no
  proposal or change identity.
- `PROPOSED`: carries exact proposal and change context and evaluates the
  proposal's `proposed_value` directly.

Proposal evaluation first invokes
`validate_calibration_proposal(proposal, base_revision)`. DOMAIN-0007 malformed
or conflict errors are preserved. No temporary revision, overlay, candidate
revision, or successor is constructed. Both current and proposed evaluation
are read-only.

Each immutable `CalibrationRuleFinding` carries evaluation and rule-set IDs,
rule ID, calibration and revision IDs, table-local cell address, canonical
evaluated value, explicit role, disposition, severity, deterministic
explanation, and (only for proposed findings) proposal and change IDs.
`finding_key` is a deterministic composite identity, not a random identifier
or canonical content hash. A `CalibrationRuleEvaluation` retains the exact
rule-set snapshot and a tuple of findings.

Rule evidence remains on the rule. It is not automatically copied into
findings and does not imply external verification or authenticity.

## Operations and Errors

- `evaluate_calibration_cell(rule_set, revision, address, evaluation_id)`
- `evaluate_calibration_table(rule_set, revision, table_id, evaluation_id)`
- `evaluate_calibration_revision(rule_set, revision, evaluation_id)`
- `evaluate_calibration_proposal(rule_set, proposal, base_revision, evaluation_id)`

`CalibrationRuleError` is the rule-specific base exception.
`InvalidCalibrationRuleError` represents malformed rule, rule-set, finding, or
evaluation contracts. `CalibrationRuleEvaluationError` represents a request
that cannot correctly be evaluated, including unresolved cell targets.
Findings with any disposition, including `VIOLATION`, are not errors.

## Architectural Boundaries

The intended path remains:

`Basemap Constructor -> DOMAIN-0007 CalibrationProposal -> DOMAIN-0008 rule evaluation/findings -> future authority/governance -> future controlled application -> authoritative successor revision`

DOMAIN-0008 does not mutate calibration, correct values, apply proposals,
create candidate/successor revisions, approve changes, authorize release, or
expose safety or deployment decisions. Basemap cannot suppress findings,
self-approve, directly mutate authoritative calibration, or create
authoritative successor revisions.

This domain does not include callbacks, expression languages, gradients,
neighbor/region or cross-table rules, interpolation, telemetry, physics-model
execution, statistical or learned rules, AI recommendations, Basemap
equations, optimization, ECU/binary/transport/vendor behavior, flashing, or
deployment.

Persistent rule storage and versioning are future repository concerns.
Stable IDs and immutable in-memory snapshots do not enforce authoritative
identity/content globally. Canonical serialization of rules and rule sets is
also deferred.

## Validation Procedure

Run `scripts/DOMAIN-0008-Setup.ps1` on the DOMAIN-0008 feature branch at the
frozen DOMAIN-0007 parent. The script checks the change boundary and frozen
files, then runs the focused tests, complete suite, repository Ruff checks,
and diff whitespace validation. Expected current counts are 63 focused rule
tests and 349 total tests.

## Validation Result

- Focused DOMAIN-0008 tests: 63 passed.
- Complete regression suite: 349 passed (286 baseline plus 63 new).
- Ruff format verification: passed.
- Repository-wide Ruff lint: passed after import cleanup.
- `git diff --check`: passed.
