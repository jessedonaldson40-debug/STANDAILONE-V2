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
