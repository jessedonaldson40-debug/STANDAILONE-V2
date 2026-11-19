Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Repository = Split-Path -Parent $PSScriptRoot
Set-Location $Repository

$ExpectedBranch = "feature/domain-0006-authoritative-calibration"
$Branch = (git branch --show-current).Trim()
if ($Branch -ne $ExpectedBranch) {
    throw "Expected branch $ExpectedBranch but found $Branch."
}

$ExpectedBaseline = "bd93f22"
$Baseline = (git rev-parse --short=7 HEAD).Trim()
if ($Baseline -ne $ExpectedBaseline) {
    throw "Expected baseline $ExpectedBaseline but found $Baseline."
}

$AllowedPaths = @(
    "scripts/DOMAIN-0006-Setup.ps1",
    "docs/adr/ADR-0008-authoritative-calibration-data-model.md",
    "docs/build-book/DOMAIN-0006-authoritative-calibration-data-model.md",
    "src/standailone/calibration/errors.py",
    "src/standailone/calibration/model.py",
    "src/standailone/calibration/__init__.py",
    "tests/unit/calibration/test_authoritative_calibration.py"
)
$Unexpected = git status --short --untracked-files=all | Where-Object {
    $Path = $_.Substring(3).Replace("\", "/")
    $AllowedPaths -notcontains $Path
}
if ($Unexpected) {
    $Unexpected | Write-Host
    throw "Unexpected repository changes exist. Refusing to generate DOMAIN-0006 files."
}

function Write-Utf8NoBom {
    param(
        [Parameter(Mandatory)] [string] $Path,
        [Parameter(Mandatory)] [string] $Content
    )

    $FullPath = [System.IO.Path]::GetFullPath((Join-Path $Repository $Path))
    $Parent = Split-Path -Parent $FullPath
    [System.IO.Directory]::CreateDirectory($Parent) | Out-Null
    [System.IO.File]::WriteAllText(
        $FullPath,
        $Content.TrimStart("`r", "`n") + "`n",
        [System.Text.UTF8Encoding]::new($false)
    )
}

Write-Host "`n===== DOMAIN-0006: AUTHORITATIVE CALIBRATION DATA MODEL =====" -ForegroundColor Cyan

Write-Utf8NoBom "docs\adr\ADR-0008-authoritative-calibration-data-model.md" @'
# ADR-0008: Authoritative Calibration Data Model

## Status

Accepted after DOMAIN-0006 quantity-semantic hardening and validation.

## Context

StandAIlone requires one canonical calibration representation beneath governed
proposals, rule evaluation, cell inspection, physical models, validation, and
release management. Calibration data must remain independent of vendor storage
formats and transport details.

The future Basemap Constructor must address the same authoritative calibration
tables and cells used by all other engineering capabilities. It must not create
a private competing representation or bypass rules, authority, validation, or
release governance.

## Decision

Introduce immutable calibration definitions, revisions, axes, table
definitions, tables, cell addresses, and resolved cells under
`standailone.calibration`.

DOMAIN-0006 supports scalar, one-dimensional curve, and two-dimensional map
shapes. Table dimensions are represented as tuples so the row-major address
model can extend to N dimensions later, but higher-dimensional table
definitions are rejected until separately specified and validated.

`CalibrationAxis.quantity` and
`CalibrationTableDefinition.value_quantity` reference the existing immutable
`AutomotiveQuantityDefinition`. Their quantity IDs and dimensions are derived
from that object; constructors do not accept separately supplied IDs or
dimensions that could disagree.

Calibration validates each supplied definition against the immutable
`AUTOMOTIVE_QUANTITY_DEFINITIONS` tuple and stores the canonical catalog entry.
It does not consult the mutable `AUTOMOTIVE_QUANTITIES` mapping or any hidden
registry state.

ADR-0006 identifies both `QuantitySpecification` and
`AutomotiveQuantityDefinition` and explicitly defers a unified quantity
abstraction. They are not interchangeable. Since this product's calibration
catalog is automotive and already has canonical automotive quantity semantics,
DOMAIN-0006 accepts `AutomotiveQuantityDefinition` only. It does not introduce
a third quantity abstraction or a union that could admit conflicting semantics.

`EngineeringIdentifier` and `QuantityValue` remain the authoritative lower
level identity and magnitude/unit contracts. Axis breakpoint dimensions must
match the canonical axis quantity dimension; table values must match the
canonical table-value quantity dimension.

An axis preserves supplied `QuantityValue` breakpoints and validates strict
increase by their canonical magnitudes. It never sorts or normalizes the
supplied data. Each axis is dimensionally homogeneous.

Table values are an immutable row-major tuple. A scalar has no axes and exactly
one value; a curve has one axis and one value per breakpoint; a map has two
axes and the product of their lengths in values. A cell address is table-local:
it contains the table identity and integer coordinate, but is not globally
revision-qualified. Axis values are supplied exactly from the addressed
breakpoints. Callers must resolve an address in an explicit revision context.

A future governed cross-revision reference may wrap the address with
`calibration_id` and `revision_id`, yielding the complete
`(calibration_id, revision_id, table_id, coordinate)` context. That reference
is intentionally not part of DOMAIN-0006.

A revision is an immutable snapshot, names its calibration and optionally
identifies its parent revision. A revision cannot parent itself, and table
identities are unique within that revision. This value model does not resolve
parent existence, cycles, or cross-revision calibration ownership; those
require an authoritative revision repository or governance boundary.

## Invariants

- Calibration, revision, table, axis, and cell-address identities use
  `EngineeringIdentifier`.
- Breakpoints, axes, table values, revision tables, and cell coordinates use
  immutable tuples.
- Axis breakpoint dimensions are homogeneous and canonical magnitudes are
  strictly increasing in caller-supplied order.
- Scalar, curve, and map value counts exactly match their topology.
- Table values have the dimension declared by their table definition.
- Cell coordinates contain nonnegative integers (booleans are not integers for
  this contract), have exactly the table dimensionality, and are in range.
- Cell resolution is exact and deterministic; no interpolation, padding,
  truncation, sorting, merging, or fabricated values occur.
- Axis identities are unique within a table and table identities are unique
  within a revision.
- Axis and table quantity identities and dimensions come from canonical
  immutable automotive quantity definitions.
- A resolved cell's axis-value dimensionality equals its address dimensionality.

## Error Hierarchy

`InvalidCalibrationError` derives from the existing `DomainError`. This is
intentional: callers can catch the domain-wide contract base while retaining a
specific calibration error for invariant failures. A separate calibration
error base is not introduced while this subsystem has only one public error.

## Boundaries

DOMAIN-0006 contains no CAN/OBD/UDS transport, ECU memory addresses, binary
offsets, byte order, checksums, flashing logic, vendor-specific file formats,
interpolation algorithms, autotuning, AI-generated tuning recommendations,
authorization workflow, telemetry correlation, or release deployment.

The model does not implement editing, proposals, rule evaluation, authority,
validation, persistence, or revision lifecycle governance. Those capabilities
must operate against these authoritative identities without introducing a
competing calibration store.

## Consequences

Cell-level inspection and future governed changes can use stable table and
coordinate identities independent of vendor representation. Adapters may map
external data into the canonical model while preserving source evidence outside
the calibration table contract.

## Deferred

- N-dimensional table support.
- A unified contract spanning generic `QuantitySpecification` and automotive
  `AutomotiveQuantityDefinition`; any such change requires a separate ADR.
- Revision graph resolution, cycle checks, and calibration ownership checks.
- Calibration proposal, authorization, validation, and release workflows.
- Persistence, transport, and vendor-file mappings.
'@

Write-Utf8NoBom "docs\build-book\DOMAIN-0006-authoritative-calibration-data-model.md" @'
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
'@

Write-Utf8NoBom "src\standailone\calibration\errors.py" @'
"""Calibration-specific contract violations."""

from standailone.domain.errors import DomainError


class InvalidCalibrationError(DomainError):
    """Raised when authoritative calibration invariants are violated."""
'@

Write-Utf8NoBom "src\standailone\calibration\model.py" @'
"""Immutable authoritative calibration contracts."""

from __future__ import annotations

from dataclasses import dataclass
from math import prod

from standailone.calibration.errors import InvalidCalibrationError
from standailone.domain.automotive_quantities import (
    AUTOMOTIVE_QUANTITY_DEFINITIONS,
    AutomotiveQuantityDefinition,
)
from standailone.domain.primitives import EngineeringIdentifier, PhysicalDimension
from standailone.domain.quantities import QuantityValue


def _require_identifier(value: object, field_name: str) -> EngineeringIdentifier:
    if not isinstance(value, EngineeringIdentifier):
        raise InvalidCalibrationError(f"{field_name} must be an EngineeringIdentifier.")
    return value


def _require_description(value: str | None, field_name: str) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise InvalidCalibrationError(f"{field_name} must be nonempty when provided.")
    if value != value.strip():
        raise InvalidCalibrationError(f"{field_name} must be trimmed.")


def _require_canonical_quantity(
    value: object,
    field_name: str,
) -> AutomotiveQuantityDefinition:
    if not isinstance(value, AutomotiveQuantityDefinition):
        raise InvalidCalibrationError(f"{field_name} must be an AutomotiveQuantityDefinition.")

    for definition in AUTOMOTIVE_QUANTITY_DEFINITIONS:
        if definition.quantity_id == value.quantity_id:
            if definition != value:
                raise InvalidCalibrationError(
                    f"{field_name} conflicts with its canonical automotive definition."
                )
            return definition

    raise InvalidCalibrationError(
        f"{field_name} is not present in the canonical automotive quantity catalog."
    )


@dataclass(frozen=True, slots=True)
class CalibrationDefinition:
    """Stable identity for an authoritative calibration product."""

    calibration_id: EngineeringIdentifier
    description: str | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.calibration_id, "calibration_id")
        _require_description(self.description, "description")


@dataclass(frozen=True, slots=True)
class CalibrationAxis:
    """Immutable engineering breakpoint axis."""

    axis_id: EngineeringIdentifier
    quantity: AutomotiveQuantityDefinition
    breakpoints: tuple[QuantityValue, ...]
    description: str | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.axis_id, "axis_id")
        object.__setattr__(
            self,
            "quantity",
            _require_canonical_quantity(self.quantity, "quantity"),
        )
        _require_description(self.description, "description")

        if not isinstance(self.breakpoints, tuple) or not self.breakpoints:
            raise InvalidCalibrationError("breakpoints must be a nonempty immutable tuple.")

        previous = None
        for breakpoint in self.breakpoints:
            if not isinstance(breakpoint, QuantityValue):
                raise InvalidCalibrationError("Every breakpoint must be a QuantityValue.")
            if breakpoint.dimension != self.quantity.dimension:
                raise InvalidCalibrationError(
                    "Axis breakpoint dimension must match its canonical quantity."
                )

            current = breakpoint.canonical_magnitude()
            if previous is not None and current <= previous:
                raise InvalidCalibrationError(
                    "Axis breakpoints must be strictly increasing in canonical units."
                )
            previous = current

    @property
    def quantity_id(self) -> EngineeringIdentifier:
        """Return the identity of the canonical automotive quantity."""

        return self.quantity.quantity_id

    @property
    def dimension(self) -> PhysicalDimension:
        """Return the dimension of the canonical automotive quantity."""

        return self.quantity.dimension

    def __len__(self) -> int:
        return len(self.breakpoints)


@dataclass(frozen=True, slots=True)
class CalibrationTableDefinition:
    """Engineering definition of a scalar, curve, or map."""

    table_id: EngineeringIdentifier
    value_quantity: AutomotiveQuantityDefinition
    axes: tuple[CalibrationAxis, ...] = ()
    description: str | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.table_id, "table_id")
        object.__setattr__(
            self,
            "value_quantity",
            _require_canonical_quantity(self.value_quantity, "value_quantity"),
        )
        _require_description(self.description, "description")

        if not isinstance(self.axes, tuple):
            raise InvalidCalibrationError("axes must be an immutable tuple.")
        if len(self.axes) > 2:
            raise InvalidCalibrationError("DOMAIN-0006 supports at most two table axes.")
        if any(not isinstance(axis, CalibrationAxis) for axis in self.axes):
            raise InvalidCalibrationError("Every axis must be a CalibrationAxis.")

        axis_ids = tuple(axis.axis_id for axis in self.axes)
        if len(set(axis_ids)) != len(axis_ids):
            raise InvalidCalibrationError("Table axis identities must be unique.")

    @property
    def value_quantity_id(self) -> EngineeringIdentifier:
        """Return the identity of the canonical table-value quantity."""

        return self.value_quantity.quantity_id

    @property
    def value_dimension(self) -> PhysicalDimension:
        """Return the dimension of the canonical table-value quantity."""

        return self.value_quantity.dimension

    @property
    def shape(self) -> tuple[int, ...]:
        """Return deterministic axis lengths."""

        return tuple(len(axis) for axis in self.axes)

    @property
    def cell_count(self) -> int:
        """Return the exact number of authoritative cells."""

        return prod(self.shape)


@dataclass(frozen=True, slots=True)
class CalibrationCellAddress:
    """Stable table identity plus integer coordinate."""

    table_id: EngineeringIdentifier
    coordinate: tuple[int, ...]

    def __post_init__(self) -> None:
        _require_identifier(self.table_id, "table_id")
        if not isinstance(self.coordinate, tuple):
            raise InvalidCalibrationError("coordinate must be an immutable tuple.")
        for index in self.coordinate:
            if isinstance(index, bool) or not isinstance(index, int) or index < 0:
                raise InvalidCalibrationError("Cell coordinates must be nonnegative integers.")


@dataclass(frozen=True, slots=True)
class CalibrationCell:
    """Resolved authoritative calibration cell."""

    address: CalibrationCellAddress
    axis_values: tuple[QuantityValue, ...]
    value: QuantityValue

    def __post_init__(self) -> None:
        if not isinstance(self.address, CalibrationCellAddress):
            raise InvalidCalibrationError("address must be a CalibrationCellAddress.")
        if not isinstance(self.axis_values, tuple):
            raise InvalidCalibrationError("axis_values must be an immutable tuple.")
        if any(not isinstance(value, QuantityValue) for value in self.axis_values):
            raise InvalidCalibrationError("Every axis value must be a QuantityValue.")
        if len(self.axis_values) != len(self.address.coordinate):
            raise InvalidCalibrationError(
                "Resolved cell axis values must match the address dimensionality."
            )
        if not isinstance(self.value, QuantityValue):
            raise InvalidCalibrationError("value must be a QuantityValue.")


@dataclass(frozen=True, slots=True)
class CalibrationTable:
    """Immutable row-major authoritative table values."""

    definition: CalibrationTableDefinition
    values: tuple[QuantityValue, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.definition, CalibrationTableDefinition):
            raise InvalidCalibrationError("definition must be a CalibrationTableDefinition.")
        if not isinstance(self.values, tuple):
            raise InvalidCalibrationError("values must be an immutable tuple.")
        if len(self.values) != self.definition.cell_count:
            raise InvalidCalibrationError(
                "Table value count does not match the authoritative shape."
            )
        for value in self.values:
            if not isinstance(value, QuantityValue):
                raise InvalidCalibrationError("Every table value must be a QuantityValue.")
            if value.dimension != self.definition.value_dimension:
                raise InvalidCalibrationError(
                    "Table value dimension does not match the definition."
                )

    def resolve(self, address: CalibrationCellAddress) -> CalibrationCell:
        """Resolve one exact cell without interpolation or implicit repair."""

        if not isinstance(address, CalibrationCellAddress):
            raise InvalidCalibrationError("address must be a CalibrationCellAddress.")
        if address.table_id != self.definition.table_id:
            raise InvalidCalibrationError("Cell address table identity does not match this table.")
        if len(address.coordinate) != len(self.definition.axes):
            raise InvalidCalibrationError(
                "Cell coordinate dimensionality does not match the table."
            )

        flat_index = 0
        for index, axis_length in zip(
            address.coordinate,
            self.definition.shape,
            strict=True,
        ):
            if index >= axis_length:
                raise InvalidCalibrationError("Cell coordinate is outside the table.")
            flat_index = (flat_index * axis_length) + index

        axis_values = tuple(
            axis.breakpoints[index]
            for axis, index in zip(
                self.definition.axes,
                address.coordinate,
                strict=True,
            )
        )

        return CalibrationCell(
            address=address,
            axis_values=axis_values,
            value=self.values[flat_index],
        )


@dataclass(frozen=True, slots=True)
class CalibrationRevision:
    """Immutable authoritative calibration revision."""

    revision_id: EngineeringIdentifier
    calibration_id: EngineeringIdentifier
    tables: tuple[CalibrationTable, ...]
    parent_revision_id: EngineeringIdentifier | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        _require_identifier(self.revision_id, "revision_id")
        _require_identifier(self.calibration_id, "calibration_id")
        _require_description(self.description, "description")

        if self.parent_revision_id is not None:
            _require_identifier(self.parent_revision_id, "parent_revision_id")
            if self.parent_revision_id == self.revision_id:
                raise InvalidCalibrationError("A calibration revision cannot be its own parent.")

        if not isinstance(self.tables, tuple):
            raise InvalidCalibrationError("tables must be an immutable tuple.")
        if any(not isinstance(table, CalibrationTable) for table in self.tables):
            raise InvalidCalibrationError("Every revision table must be a CalibrationTable.")

        table_ids = tuple(table.definition.table_id for table in self.tables)
        if len(set(table_ids)) != len(table_ids):
            raise InvalidCalibrationError("Calibration revision table identities must be unique.")

    def get_table(self, table_id: EngineeringIdentifier) -> CalibrationTable:
        """Retrieve a table by exact stable identity."""

        _require_identifier(table_id, "table_id")
        for table in self.tables:
            if table.definition.table_id == table_id:
                return table
        raise InvalidCalibrationError(f"Unknown calibration table: {table_id}")
'@

Write-Utf8NoBom "src\standailone\calibration\__init__.py" @'
"""Authoritative calibration engineering contracts."""

from standailone.calibration.errors import InvalidCalibrationError
from standailone.calibration.model import (
    CalibrationAxis,
    CalibrationCell,
    CalibrationCellAddress,
    CalibrationDefinition,
    CalibrationRevision,
    CalibrationTable,
    CalibrationTableDefinition,
)

__all__ = [
    "CalibrationAxis",
    "CalibrationCell",
    "CalibrationCellAddress",
    "CalibrationDefinition",
    "CalibrationRevision",
    "CalibrationTable",
    "CalibrationTableDefinition",
    "InvalidCalibrationError",
]
'@

Write-Utf8NoBom "tests\unit\calibration\test_authoritative_calibration.py" @'
from dataclasses import FrozenInstanceError, fields, replace
from decimal import Decimal

import pytest

from standailone.calibration import (
    CalibrationAxis,
    CalibrationCell,
    CalibrationCellAddress,
    CalibrationDefinition,
    CalibrationRevision,
    CalibrationTable,
    CalibrationTableDefinition,
    InvalidCalibrationError,
)
from standailone.domain.automotive_quantities import (
    COOLANT_TEMPERATURE,
    ENGINE_SPEED,
    IGNITION_ADVANCE,
    MANIFOLD_ABSOLUTE_PRESSURE,
    AutomotiveQuantityDefinition,
)
from standailone.domain.automotive_units import (
    BAR,
    DEGREE,
    DEGREE_CELSIUS,
    KELVIN,
    KILOPASCAL,
    PASCAL,
    REVOLUTION_PER_MINUTE,
)
from standailone.domain.errors import DomainError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.quantities import QuantitySpecification, QuantityValue


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def quantity(magnitude: str, unit) -> QuantityValue:
    return QuantityValue(magnitude=Decimal(magnitude), unit=unit)


def speed_axis(
    breakpoints: tuple[QuantityValue, ...] | None = None,
    *,
    axis_id: EngineeringIdentifier | None = None,
) -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=axis_id or identifier("axis", "engine_speed"),
        quantity=ENGINE_SPEED,
        breakpoints=breakpoints
        or (
            quantity("1000", REVOLUTION_PER_MINUTE),
            quantity("2000", REVOLUTION_PER_MINUTE),
            quantity("3000", REVOLUTION_PER_MINUTE),
        ),
    )


def pressure_axis(
    *,
    axis_id: EngineeringIdentifier | None = None,
) -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=axis_id or identifier("axis", "manifold_pressure"),
        quantity=MANIFOLD_ABSOLUTE_PRESSURE,
        breakpoints=(
            quantity("40", KILOPASCAL),
            quantity("80", KILOPASCAL),
        ),
    )


def table_definition(
    *axes: CalibrationAxis,
    table_id: EngineeringIdentifier | None = None,
    value_quantity: AutomotiveQuantityDefinition = IGNITION_ADVANCE,
) -> CalibrationTableDefinition:
    return CalibrationTableDefinition(
        table_id=table_id or identifier("table", "base_spark"),
        value_quantity=value_quantity,
        axes=axes,
    )


def spark_values(count: int) -> tuple[QuantityValue, ...]:
    return tuple(quantity(str(index), DEGREE) for index in range(count))


def test_calibration_definition_requires_and_preserves_stable_identity() -> None:
    calibration_id = identifier("calibration", "vehicle-a")
    definition = CalibrationDefinition(calibration_id=calibration_id)

    assert definition.calibration_id is calibration_id


def test_calibration_definition_is_immutable() -> None:
    definition = CalibrationDefinition(identifier("calibration", "vehicle-a"))

    with pytest.raises(FrozenInstanceError):
        definition.description = "changed"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("calibration_id", "vehicle-a"),
        ("calibration_id", None),
        ("description", ""),
        ("description", " "),
        ("description", " padded "),
    ],
)
def test_calibration_definition_rejects_invalid_fields(field: str, value: object) -> None:
    arguments = {"calibration_id": identifier("calibration", "vehicle-a")}
    arguments[field] = value

    with pytest.raises(InvalidCalibrationError):
        CalibrationDefinition(**arguments)


def test_axis_canonical_order_accepts_increasing_breakpoints_in_different_units() -> None:
    axis = CalibrationAxis(
        axis_id=identifier("axis", "pressure"),
        quantity=MANIFOLD_ABSOLUTE_PRESSURE,
        breakpoints=(
            quantity("100", KILOPASCAL),
            quantity("1.5", BAR),
            quantity("2", BAR),
        ),
    )

    assert len(axis) == 3
    assert axis.dimension == MANIFOLD_ABSOLUTE_PRESSURE.dimension
    assert axis.quantity_id == MANIFOLD_ABSOLUTE_PRESSURE.quantity_id
    assert axis.breakpoints[0].unit is KILOPASCAL
    assert axis.breakpoints[1].unit is BAR


def test_axis_compares_affine_temperature_units_canonically() -> None:
    axis_arguments = {
        "axis_id": identifier("axis", "coolant_temperature"),
        "quantity": COOLANT_TEMPERATURE,
    }

    CalibrationAxis(
        **axis_arguments,
        breakpoints=(quantity("0", DEGREE_CELSIUS), quantity("274", KELVIN)),
    )
    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            **axis_arguments,
            breakpoints=(quantity("0", DEGREE_CELSIUS), quantity("273", KELVIN)),
        )


@pytest.mark.parametrize(
    ("breakpoints", "quantity"),
    [
        (
            (
                quantity("2000", REVOLUTION_PER_MINUTE),
                quantity("1000", REVOLUTION_PER_MINUTE),
            ),
            ENGINE_SPEED,
        ),
        (
            (
                quantity("1000", REVOLUTION_PER_MINUTE),
                quantity("1000", REVOLUTION_PER_MINUTE),
            ),
            ENGINE_SPEED,
        ),
        (
            (quantity("100", KILOPASCAL), quantity("1", BAR)),
            MANIFOLD_ABSOLUTE_PRESSURE,
        ),
        (
            (quantity("2", BAR), quantity("150", KILOPASCAL)),
            MANIFOLD_ABSOLUTE_PRESSURE,
        ),
    ],
)
def test_axis_rejects_non_increasing_canonical_breakpoints(
    breakpoints: tuple[QuantityValue, ...],
    quantity: AutomotiveQuantityDefinition,
) -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "pressure"),
            quantity=quantity,
            breakpoints=breakpoints,
        )


def test_axis_rejects_mixed_dimensions() -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "mixed"),
            quantity=MANIFOLD_ABSOLUTE_PRESSURE,
            breakpoints=(quantity("100", KILOPASCAL), quantity("20", KELVIN)),
        )


def test_axis_rejects_empty_or_mutable_breakpoint_collections() -> None:
    for breakpoints in ((), [quantity("1000", REVOLUTION_PER_MINUTE)]):
        with pytest.raises(InvalidCalibrationError):
            CalibrationAxis(
                axis_id=identifier("axis", "engine_speed"),
                quantity=ENGINE_SPEED,
                breakpoints=breakpoints,
            )


def test_axis_rejects_non_quantity_breakpoints() -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "engine_speed"),
            quantity=ENGINE_SPEED,
            breakpoints=(quantity("1000", REVOLUTION_PER_MINUTE), "2000"),
        )


def test_axis_requires_valid_identities_and_trimmed_description() -> None:
    arguments = {
        "axis_id": identifier("axis", "engine_speed"),
        "quantity": ENGINE_SPEED,
        "breakpoints": (quantity("1000", REVOLUTION_PER_MINUTE),),
    }

    for field in ("axis_id", "quantity"):
        invalid = arguments | {field: "invalid"}
        with pytest.raises(InvalidCalibrationError):
            CalibrationAxis(**invalid)

    for description in ("", " ", " untrimmed"):
        with pytest.raises(InvalidCalibrationError):
            CalibrationAxis(**(arguments | {"description": description}))


def test_axis_and_breakpoints_are_immutable() -> None:
    axis = speed_axis()

    with pytest.raises(FrozenInstanceError):
        axis.axis_id = identifier("axis", "other")
    with pytest.raises(FrozenInstanceError):
        axis.breakpoints[0].magnitude = Decimal("99")


def test_table_definition_describes_scalar_curve_and_map_shapes() -> None:
    scalar = table_definition()
    curve = table_definition(speed_axis())
    map_definition = table_definition(speed_axis(), pressure_axis())

    assert scalar.shape == ()
    assert scalar.cell_count == 1
    assert curve.shape == (3,)
    assert curve.cell_count == 3
    assert map_definition.shape == (3, 2)
    assert map_definition.cell_count == 6
    assert map_definition.value_quantity is IGNITION_ADVANCE
    assert map_definition.value_quantity_id == IGNITION_ADVANCE.quantity_id
    assert map_definition.value_dimension == IGNITION_ADVANCE.dimension


def test_table_definition_requires_immutable_axes_and_unique_axis_ids() -> None:
    axis = speed_axis()

    with pytest.raises(InvalidCalibrationError):
        table_definition(axis, axis)
    with pytest.raises(InvalidCalibrationError):
        CalibrationTableDefinition(
            table_id=identifier("table", "invalid"),
            value_quantity=IGNITION_ADVANCE,
            axes=[axis],
        )


def test_domain_0006_rejects_more_than_two_axes() -> None:
    with pytest.raises(InvalidCalibrationError):
        table_definition(
            speed_axis(),
            pressure_axis(),
            speed_axis(axis_id=identifier("axis", "other_speed")),
        )


def test_table_definition_rejects_invalid_identity_quantity_and_description() -> None:
    valid = {
        "table_id": identifier("table", "base_spark"),
        "value_quantity": IGNITION_ADVANCE,
    }
    for field in ("table_id", "value_quantity"):
        with pytest.raises(InvalidCalibrationError):
            CalibrationTableDefinition(**(valid | {field: "invalid"}))

    for description in ("", " padded "):
        with pytest.raises(InvalidCalibrationError):
            CalibrationTableDefinition(**(valid | {"description": description}))


def test_axis_quantity_identity_cannot_conflict_with_breakpoint_dimension() -> None:
    pressure_breakpoints = (
        quantity("40", KILOPASCAL),
        quantity("80", KILOPASCAL),
    )

    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "engine_speed"),
            quantity=ENGINE_SPEED,
            breakpoints=pressure_breakpoints,
        )


def test_axis_rejects_noncanonical_definition_reusing_a_canonical_identity() -> None:
    contradictory_engine_speed = replace(
        ENGINE_SPEED,
        dimension=MANIFOLD_ABSOLUTE_PRESSURE.dimension,
        canonical_unit=PASCAL,
        preferred_display_unit=KILOPASCAL,
    )

    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "engine_speed"),
            quantity=contradictory_engine_speed,
            breakpoints=(quantity("40", KILOPASCAL),),
        )


def test_axis_requires_the_canonical_automotive_quantity_contract() -> None:
    generic_specification = QuantitySpecification(
        quantity_id=ENGINE_SPEED.quantity_id,
        dimension=MANIFOLD_ABSOLUTE_PRESSURE.dimension,
        canonical_unit=PASCAL,
    )

    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "engine_speed"),
            quantity=generic_specification,
            breakpoints=(quantity("40", KILOPASCAL),),
        )


def test_table_quantity_identity_cannot_conflict_with_cell_value_dimension() -> None:
    definition = table_definition()

    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(
            definition=definition,
            values=(quantity("100", KILOPASCAL),),
        )


def test_table_rejects_noncanonical_definition_reusing_value_quantity_identity() -> None:
    contradictory_ignition_advance = replace(
        IGNITION_ADVANCE,
        dimension=MANIFOLD_ABSOLUTE_PRESSURE.dimension,
        canonical_unit=PASCAL,
        preferred_display_unit=KILOPASCAL,
    )

    with pytest.raises(InvalidCalibrationError):
        table_definition(value_quantity=contradictory_ignition_advance)


def test_scalar_table_has_exactly_one_value_and_resolves_empty_coordinate() -> None:
    definition = table_definition()
    scalar_value = quantity("10", DEGREE)
    table = CalibrationTable(definition=definition, values=(scalar_value,))
    address = CalibrationCellAddress(table_id=definition.table_id, coordinate=())

    cell = table.resolve(address)

    assert cell.address is address
    assert cell.value is scalar_value
    assert cell.axis_values == ()


def test_scalar_coordinate_must_have_zero_dimensions() -> None:
    definition = table_definition()
    table = CalibrationTable(definition, (quantity("10", DEGREE),))

    with pytest.raises(InvalidCalibrationError):
        table.resolve(CalibrationCellAddress(definition.table_id, (0,)))


@pytest.mark.parametrize("values", [(), (quantity("1", DEGREE), quantity("2", DEGREE))])
def test_scalar_table_rejects_non_exact_value_count(
    values: tuple[QuantityValue, ...],
) -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(definition=table_definition(), values=values)


@pytest.mark.parametrize("count", [2, 4])
def test_curve_rejects_short_or_long_value_tuple(count: int) -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(
            definition=table_definition(speed_axis()),
            values=spark_values(count),
        )


def test_table_rejects_non_tuple_values_and_non_quantity_values() -> None:
    definition = table_definition()
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(definition=definition, values=[quantity("1", DEGREE)])
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(definition=definition, values=("1",))


def test_table_rejects_dimensionally_incompatible_cell_values() -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(
            definition=table_definition(),
            values=(quantity("100", KILOPASCAL),),
        )


def test_map_resolution_is_exact_row_major_for_every_coordinate() -> None:
    definition = table_definition(speed_axis(), pressure_axis())
    values = spark_values(definition.cell_count)
    table = CalibrationTable(definition=definition, values=values)

    for row in range(3):
        for column in range(2):
            cell = table.resolve(
                CalibrationCellAddress(
                    table_id=definition.table_id,
                    coordinate=(row, column),
                )
            )
            flat_index = (row * 2) + column
            assert cell.value is values[flat_index]
            assert cell.axis_values == (
                definition.axes[0].breakpoints[row],
                definition.axes[1].breakpoints[column],
            )


def test_curve_coordinate_must_have_one_dimension() -> None:
    definition = table_definition(speed_axis())
    table = CalibrationTable(definition, spark_values(3))

    for coordinate in ((), (0, 0)):
        with pytest.raises(InvalidCalibrationError):
            table.resolve(CalibrationCellAddress(definition.table_id, coordinate))


def test_map_coordinate_must_have_two_dimensions() -> None:
    definition = table_definition(speed_axis(), pressure_axis())
    table = CalibrationTable(definition, spark_values(6))

    for coordinate in ((), (0,), (0, 0, 0)):
        with pytest.raises(InvalidCalibrationError):
            table.resolve(CalibrationCellAddress(definition.table_id, coordinate))
    assert (
        table.resolve(CalibrationCellAddress(definition.table_id, (0, 0))).value is table.values[0]
    )


def test_resolution_rejects_wrong_table_and_coordinate_shape() -> None:
    table = CalibrationTable(
        definition=table_definition(speed_axis()),
        values=spark_values(3),
    )
    addresses = (
        CalibrationCellAddress(identifier("table", "other"), (0,)),
        CalibrationCellAddress(identifier("table", "base_spark"), ()),
        CalibrationCellAddress(identifier("table", "base_spark"), (0, 0)),
    )

    for address in addresses:
        with pytest.raises(InvalidCalibrationError):
            table.resolve(address)
    with pytest.raises(InvalidCalibrationError):
        table.resolve("address")


@pytest.mark.parametrize("coordinate", [(-1,), (True,), (1.5,), ("1",), (3,)])
def test_resolution_rejects_invalid_or_out_of_range_coordinates(
    coordinate: tuple[object, ...],
) -> None:
    table = CalibrationTable(
        definition=table_definition(speed_axis()),
        values=spark_values(3),
    )
    with pytest.raises(InvalidCalibrationError):
        table.resolve(CalibrationCellAddress(identifier("table", "base_spark"), coordinate))


def test_cell_address_requires_immutable_coordinate_and_table_identity() -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationCellAddress("table", (0,))
    with pytest.raises(InvalidCalibrationError):
        CalibrationCellAddress(identifier("table", "base_spark"), [0])


def test_contracts_reject_wrong_runtime_types() -> None:
    with pytest.raises(InvalidCalibrationError):
        CalibrationAxis(
            axis_id=identifier("axis", "engine_speed"),
            quantity=object(),
            breakpoints=(quantity("1000", REVOLUTION_PER_MINUTE),),
        )
    with pytest.raises(InvalidCalibrationError):
        CalibrationTableDefinition(
            table_id=identifier("table", "base_spark"),
            value_quantity=object(),
        )
    with pytest.raises(InvalidCalibrationError):
        CalibrationTable(definition=object(), values=())
    with pytest.raises(InvalidCalibrationError):
        CalibrationRevision(
            revision_id=identifier("revision", "r1"),
            calibration_id=identifier("calibration", "vehicle-a"),
            tables=(object(),),
        )


def test_calibration_cell_rejects_invalid_components() -> None:
    valid_address = CalibrationCellAddress(identifier("table", "base_spark"), ())
    value = quantity("1", DEGREE)

    with pytest.raises(InvalidCalibrationError):
        CalibrationCell("table", (), value)
    with pytest.raises(InvalidCalibrationError):
        CalibrationCell(valid_address, [value], value)
    with pytest.raises(InvalidCalibrationError):
        CalibrationCell(valid_address, (value,), value)
    with pytest.raises(InvalidCalibrationError):
        CalibrationCell(valid_address, (), "1")


def test_calibration_cell_is_immutable() -> None:
    value = quantity("1", DEGREE)
    cell = CalibrationCell(
        CalibrationCellAddress(identifier("table", "base_spark"), ()),
        (),
        value,
    )

    with pytest.raises(FrozenInstanceError):
        cell.value = quantity("2", DEGREE)


def test_revision_rejects_duplicate_table_identity_even_for_distinct_tables() -> None:
    first_definition = table_definition()
    second_definition = table_definition(table_id=first_definition.table_id)
    tables = (
        CalibrationTable(first_definition, (quantity("1", DEGREE),)),
        CalibrationTable(second_definition, (quantity("2", DEGREE),)),
    )

    with pytest.raises(InvalidCalibrationError):
        CalibrationRevision(
            revision_id=identifier("revision", "r1"),
            calibration_id=identifier("calibration", "vehicle-a"),
            tables=tables,
        )


def test_revision_accepts_root_and_identifier_linked_child() -> None:
    calibration_id = identifier("calibration", "vehicle-a")
    root = CalibrationRevision(
        revision_id=identifier("revision", "r1"),
        calibration_id=calibration_id,
        tables=(),
    )
    child = CalibrationRevision(
        revision_id=identifier("revision", "r2"),
        calibration_id=calibration_id,
        tables=(),
        parent_revision_id=root.revision_id,
    )

    assert root.parent_revision_id is None
    assert child.parent_revision_id == root.revision_id
    assert child.calibration_id == root.calibration_id


def test_revision_rejects_self_parent_and_mutable_tables() -> None:
    revision_id = identifier("revision", "r1")

    with pytest.raises(InvalidCalibrationError):
        CalibrationRevision(
            revision_id=revision_id,
            calibration_id=identifier("calibration", "vehicle-a"),
            tables=(),
            parent_revision_id=revision_id,
        )
    with pytest.raises(InvalidCalibrationError):
        CalibrationRevision(
            revision_id=revision_id,
            calibration_id=identifier("calibration", "vehicle-a"),
            tables=[],
        )


def test_revision_rejects_invalid_identities_and_table_members() -> None:
    common = {
        "revision_id": identifier("revision", "r1"),
        "calibration_id": identifier("calibration", "vehicle-a"),
        "tables": (),
    }
    for field in ("revision_id", "calibration_id", "parent_revision_id"):
        with pytest.raises(InvalidCalibrationError):
            CalibrationRevision(**(common | {field: "invalid"}))
    with pytest.raises(InvalidCalibrationError):
        CalibrationRevision(**(common | {"tables": ("table",)}))


def test_revision_table_lookup_is_by_exact_identity() -> None:
    definition = table_definition()
    table = CalibrationTable(definition, (quantity("10", DEGREE),))
    revision = CalibrationRevision(
        revision_id=identifier("revision", "r1"),
        calibration_id=identifier("calibration", "vehicle-a"),
        tables=(table,),
    )

    assert revision.get_table(definition.table_id) is table
    with pytest.raises(InvalidCalibrationError):
        revision.get_table(identifier("table", "missing"))
    with pytest.raises(InvalidCalibrationError):
        revision.get_table("base_spark")


def test_cell_address_is_table_local_not_revision_qualified() -> None:
    table_id = identifier("table", "base_spark")
    first_table = CalibrationTable(table_definition(table_id=table_id), (quantity("10", DEGREE),))
    second_table = CalibrationTable(table_definition(table_id=table_id), (quantity("12", DEGREE),))
    first_revision = CalibrationRevision(
        revision_id=identifier("revision", "r1"),
        calibration_id=identifier("calibration", "vehicle-a"),
        tables=(first_table,),
    )
    second_revision = CalibrationRevision(
        revision_id=identifier("revision", "r2"),
        calibration_id=identifier("calibration", "vehicle-a"),
        tables=(second_table,),
        parent_revision_id=first_revision.revision_id,
    )
    address = CalibrationCellAddress(table_id, ())

    assert address == CalibrationCellAddress(table_id, ())
    assert {field.name for field in fields(CalibrationCellAddress)} == {
        "table_id",
        "coordinate",
    }
    assert first_revision.get_table(table_id).resolve(address).value.magnitude == Decimal("10")
    assert second_revision.get_table(table_id).resolve(address).value.magnitude == Decimal("12")


def test_all_public_contracts_are_frozen_dataclasses_in_calibration_package() -> None:
    contracts = (
        CalibrationDefinition,
        CalibrationRevision,
        CalibrationAxis,
        CalibrationTableDefinition,
        CalibrationTable,
        CalibrationCellAddress,
        CalibrationCell,
    )

    axis = speed_axis()
    definition = table_definition()
    table = CalibrationTable(definition, (spark_values(1)[0],))
    revision = CalibrationRevision(
        revision_id=identifier("revision", "immutable"),
        calibration_id=identifier("calibration", "vehicle-a"),
        tables=(table,),
    )
    instances = (
        CalibrationDefinition(identifier("calibration", "vehicle-a")),
        revision,
        axis,
        definition,
        table,
        CalibrationCellAddress(definition.table_id, ()),
        CalibrationCell(CalibrationCellAddress(definition.table_id, ()), (), spark_values(1)[0]),
    )

    for contract, instance in zip(contracts, instances, strict=True):
        assert contract.__module__ == "standailone.calibration.model"
        assert "__dataclass_fields__" in contract.__dict__
        field_name = fields(instance)[0].name
        with pytest.raises(FrozenInstanceError):
            setattr(instance, field_name, getattr(instance, field_name))


def test_invalid_calibration_error_intentionally_extends_domain_error() -> None:
    assert issubclass(InvalidCalibrationError, DomainError)


def test_contract_fields_do_not_duplicate_transport_or_binary_representation() -> None:
    contracts = (
        CalibrationDefinition,
        CalibrationRevision,
        CalibrationAxis,
        CalibrationTableDefinition,
        CalibrationTable,
        CalibrationCellAddress,
        CalibrationCell,
    )
    forbidden = {
        "can_id",
        "pid",
        "did",
        "ecu_address",
        "binary_offset",
        "byte_order",
        "checksum",
        "interpolation",
        "flash",
        "vendor_format",
    }

    field_names = {field.name for contract in contracts for field in fields(contract)}
    assert field_names.isdisjoint(forbidden)


def test_public_package_exports_all_domain_0006_contracts() -> None:
    import standailone.calibration as calibration

    assert calibration.CalibrationDefinition is CalibrationDefinition
    assert calibration.CalibrationRevision is CalibrationRevision
    assert calibration.CalibrationAxis is CalibrationAxis
    assert calibration.CalibrationTableDefinition is CalibrationTableDefinition
    assert calibration.CalibrationTable is CalibrationTable
    assert calibration.CalibrationCellAddress is CalibrationCellAddress
    assert calibration.CalibrationCell is CalibrationCell
    assert calibration.InvalidCalibrationError is InvalidCalibrationError
'@

$Python = Join-Path (Join-Path $Repository ".venv") "Scripts\python.exe"
$Ruff = Join-Path (Join-Path $Repository ".venv") "Scripts\ruff.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Repository Python environment does not exist: $Python"
}
if (-not (Test-Path -LiteralPath $Ruff)) {
    throw "Repository Ruff executable does not exist: $Ruff"
}

Write-Host "`n===== FORMAT =====" -ForegroundColor Cyan
$PythonFiles = @(
    "src\standailone\calibration\errors.py",
    "src\standailone\calibration\model.py",
    "src\standailone\calibration\__init__.py",
    "tests\unit\calibration\test_authoritative_calibration.py"
)
& $Ruff format $PythonFiles
if ($LASTEXITCODE -ne 0) { throw "Ruff formatting failed." }

Write-Host "`n===== LINT =====" -ForegroundColor Cyan
& $Ruff check $PythonFiles
if ($LASTEXITCODE -ne 0) { throw "Ruff lint failed." }

Write-Host "`n===== FORMAT VERIFICATION =====" -ForegroundColor Cyan
& $Ruff format --check $PythonFiles
if ($LASTEXITCODE -ne 0) { throw "Ruff format verification failed." }

Write-Host "`n===== DOMAIN-0006 TESTS =====" -ForegroundColor Cyan
& $Python -m pytest "tests\unit\calibration\test_authoritative_calibration.py" -v
if ($LASTEXITCODE -ne 0) { throw "DOMAIN-0006 tests failed." }

Write-Host "`n===== FULL REGRESSION =====" -ForegroundColor Cyan
& $Python -m pytest
if ($LASTEXITCODE -ne 0) { throw "Full regression failed." }

Write-Host "`n===== GIT DIFF CHECK =====" -ForegroundColor Cyan
git diff --check
if ($LASTEXITCODE -ne 0) { throw "Git diff check failed." }

Write-Host "`n===== GENERATED FILE HYGIENE =====" -ForegroundColor Cyan
$ValidationPaths = @(
    "scripts\DOMAIN-0006-Setup.ps1",
    "docs\adr\ADR-0008-authoritative-calibration-data-model.md",
    "docs\build-book\DOMAIN-0006-authoritative-calibration-data-model.md"
) + $PythonFiles
foreach ($RelativePath in $ValidationPaths) {
    $FullPath = Join-Path $Repository $RelativePath
    foreach ($Line in [System.IO.File]::ReadAllLines($FullPath)) {
        if ($Line -match '[ \t]+$') {
            throw "Trailing whitespace found in $RelativePath."
        }
    }

    $Bytes = [System.IO.File]::ReadAllBytes($FullPath)
    if ($Bytes.Length -eq 0 -or $Bytes[$Bytes.Length - 1] -ne 10) {
        throw "Missing final newline in $RelativePath."
    }
}

Write-Host "`n===== DOMAIN-0006 FIRST INCREMENT COMPLETE =====" -ForegroundColor Green
git status --short --untracked-files=all
