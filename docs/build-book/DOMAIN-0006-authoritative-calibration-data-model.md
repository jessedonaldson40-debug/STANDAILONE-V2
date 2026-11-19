# DOMAIN-0006: Authoritative Calibration Data Model

DOMAIN-0006 defines the immutable canonical calibration identity, revision,
axis, table, cell-address, and resolved-cell contracts.

## Baseline

- Branch baseline commit: `bd93f22`
- Regression baseline: 163 passing tests
- Python 3.14.x
- Ruff lint and formatting clean

## Public Contracts

- `CalibrationDefinition`
- `CalibrationRevision`
- `CalibrationAxis`
- `CalibrationTableDefinition`
- `CalibrationTable`
- `CalibrationCellAddress`
- `CalibrationCell`
- `InvalidCalibrationError`

## Quantity Semantics

`CalibrationAxis` takes an immutable canonical `AutomotiveQuantityDefinition`
as `quantity`; its `quantity_id` and `dimension` are derived properties.
`CalibrationTableDefinition` takes `value_quantity`; its
`value_quantity_id` and `value_dimension` are derived properties. Both
definitions must match an entry in the immutable
`AUTOMOTIVE_QUANTITY_DEFINITIONS` tuple. The generic `QuantitySpecification`
is not accepted because ADR-0006 defers a unified quantity contract and it
cannot establish canonical automotive identity by itself.

`InvalidCalibrationError` intentionally extends the existing `DomainError`.
This preserves the common domain exception boundary without adding an
unnecessary calibration-specific base class.

## Initial Topology

- Scalar: zero axes and exactly one value.
- Curve: one axis and one value per breakpoint.
- Map: two axes and row-major values equal to the product of axis lengths.
- Axis breakpoints preserve caller order and must be strictly increasing by
  canonical magnitude.
- Table values must match the declared physical dimension.
- Cell addresses use a stable table identity and a coordinate tuple of
  nonnegative integers with exact table dimensionality and bounds.
- `CalibrationCellAddress` is table-local, not globally revision-qualified.
  Resolution always occurs through an explicit table obtained in revision
  context. A future governed reference can combine calibration ID, revision
  ID, table ID, and coordinate without changing this local address.
- Resolution returns the exact stored value and associated axis breakpoints;
  it does not interpolate or repair data.

## Revision Semantics

Each revision has a stable revision ID and calibration ID and may reference a
parent revision ID. Self-parenting and duplicate table IDs within a revision
are rejected. Parent existence, cycle detection, and cross-revision ownership
checks require an authoritative revision repository and are not inferred by
this immutable value object.

## Architectural Boundary

The future Basemap Constructor must generate governed proposals against these
authoritative tables and cells. It must not own a parallel calibration
representation or bypass rules, authority, validation, or release governance.

DOMAIN-0006 excludes ECU transport and memory representation, binary layouts,
vendor formats, interpolation, autotuning, AI recommendations, authorization,
telemetry correlation, and release deployment.

## Acceptance

- Preserve all 163 baseline tests.
- Pass all focused DOMAIN-0006 tests.
- Pass Ruff formatting and lint.
- Pass the complete pytest suite.
- Pass `git diff --check`.
- Keep all calibration contracts under `standailone.calibration`.

## Validation Result

- Focused DOMAIN-0006 tests: 58 passed.
- Complete regression suite: 221 passed (163 baseline plus 58 new).
- Ruff format: passed.
- Ruff lint: passed.
- `git diff --check`: passed.
