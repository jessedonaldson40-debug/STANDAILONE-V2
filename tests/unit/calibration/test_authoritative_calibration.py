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
