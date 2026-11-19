from dataclasses import FrozenInstanceError, fields
from decimal import Decimal

import pytest

from standailone.calibration import (
    CalibrationAxis,
    CalibrationCellAddress,
    CalibrationCellChange,
    CalibrationProposal,
    CalibrationProposalConflictError,
    CalibrationProposalError,
    CalibrationRevision,
    CalibrationTable,
    CalibrationTableDefinition,
    InvalidCalibrationError,
    InvalidCalibrationProposalError,
    validate_calibration_proposal,
)
from standailone.domain.automotive_quantities import (
    COOLANT_TEMPERATURE,
    ENGINE_SPEED,
    IGNITION_ADVANCE,
    MANIFOLD_ABSOLUTE_PRESSURE,
)
from standailone.domain.automotive_units import (
    DEGREE,
    DEGREE_CELSIUS,
    KELVIN,
    KILOPASCAL,
    RADIAN,
    REVOLUTION_PER_MINUTE,
)
from standailone.domain.errors import DomainError
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue
from standailone.domain.units import UnitDefinition

TABLE_ID = EngineeringIdentifier("table", "base_spark")
CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
REVISION_ID = EngineeringIdentifier("revision", "r1")


def identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def quantity(magnitude: str | Decimal, unit: UnitDefinition) -> QuantityValue:
    return QuantityValue(Decimal(magnitude), unit)


def evidence(value: str, evidence_type: EvidenceType = EvidenceType.DOCUMENT) -> EvidenceReference:
    return EvidenceReference(
        evidence_id=identifier("evidence", value),
        evidence_type=evidence_type,
    )


def speed_axis() -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=identifier("axis", "engine_speed"),
        quantity=ENGINE_SPEED,
        breakpoints=(
            quantity("1000", REVOLUTION_PER_MINUTE),
            quantity("2000", REVOLUTION_PER_MINUTE),
        ),
    )


def pressure_axis() -> CalibrationAxis:
    return CalibrationAxis(
        axis_id=identifier("axis", "manifold_pressure"),
        quantity=MANIFOLD_ABSOLUTE_PRESSURE,
        breakpoints=(
            quantity("40", KILOPASCAL),
            quantity("80", KILOPASCAL),
        ),
    )


def make_revision(
    *,
    values: tuple[QuantityValue, ...] | None = None,
    axes: tuple[CalibrationAxis, ...] = (),
    value_quantity=IGNITION_ADVANCE,
    table_id: EngineeringIdentifier = TABLE_ID,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    revision_id: EngineeringIdentifier = REVISION_ID,
) -> CalibrationRevision:
    selected_values = values if values is not None else (quantity("10", DEGREE),)
    definition = CalibrationTableDefinition(
        table_id=table_id,
        value_quantity=value_quantity,
        axes=axes,
    )
    table = CalibrationTable(definition=definition, values=selected_values)
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(table,),
    )


def make_change(
    *,
    change_id: EngineeringIdentifier | None = None,
    address: CalibrationCellAddress | None = None,
    expected_current_value: QuantityValue | None = None,
    proposed_value: QuantityValue | None = None,
    provenance: ProvenanceKind = ProvenanceKind.UNKNOWN,
    evidence_items: tuple[EvidenceReference, ...] = (),
    source_result_ids: tuple[EngineeringIdentifier, ...] = (),
    assumptions: tuple[str, ...] = (),
    notes: tuple[str, ...] = (),
) -> CalibrationCellChange:
    return CalibrationCellChange(
        change_id=change_id or identifier("calibration-change", "change-1"),
        address=address or CalibrationCellAddress(TABLE_ID, ()),
        expected_current_value=expected_current_value or quantity("10", DEGREE),
        proposed_value=proposed_value or quantity("11", DEGREE),
        provenance=provenance,
        evidence=evidence_items,
        source_result_ids=source_result_ids,
        assumptions=assumptions,
        notes=notes,
    )


def make_proposal(
    *changes: CalibrationCellChange,
    proposal_id: EngineeringIdentifier | None = None,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    base_revision_id: EngineeringIdentifier = REVISION_ID,
) -> CalibrationProposal:
    return CalibrationProposal(
        proposal_id=proposal_id or identifier("calibration-proposal", "proposal-1"),
        calibration_id=calibration_id,
        base_revision_id=base_revision_id,
        changes=changes,
    )


def test_valid_scalar_change_validates_against_exact_base() -> None:
    revision = make_revision()
    original_values = revision.get_table(TABLE_ID).values
    change = make_change()
    proposal = make_proposal(change)

    assert validate_calibration_proposal(proposal, revision) is None
    assert revision.get_table(TABLE_ID).values is original_values
    assert proposal.changes == (change,)


def test_cell_address_is_table_local_and_not_revision_qualified() -> None:
    address = CalibrationCellAddress(TABLE_ID, ())

    assert tuple(field.name for field in fields(address)) == ("table_id", "coordinate")
    assert not hasattr(address, "calibration_id")
    assert not hasattr(address, "revision_id")


def test_valid_curve_change_resolves_exact_one_dimensional_address() -> None:
    revision = make_revision(
        axes=(speed_axis(),),
        values=(quantity("10", DEGREE), quantity("20", DEGREE)),
    )
    change = make_change(
        address=CalibrationCellAddress(TABLE_ID, (1,)),
        expected_current_value=quantity("20", DEGREE),
        proposed_value=quantity("21", DEGREE),
    )

    assert validate_calibration_proposal(make_proposal(change), revision) is None


def test_valid_map_change_resolves_exact_row_major_address() -> None:
    revision = make_revision(
        axes=(speed_axis(), pressure_axis()),
        values=tuple(quantity(value, DEGREE) for value in ("10", "11", "20", "21")),
    )
    change = make_change(
        address=CalibrationCellAddress(TABLE_ID, (1, 0)),
        expected_current_value=quantity("20", DEGREE),
        proposed_value=quantity("22", DEGREE),
    )

    assert validate_calibration_proposal(make_proposal(change), revision) is None


def test_proposal_requires_exact_calibration_and_revision_identity() -> None:
    proposal = make_proposal(make_change())
    with pytest.raises(CalibrationProposalConflictError) as calibration_error:
        validate_calibration_proposal(
            proposal,
            make_revision(calibration_id=identifier("calibration", "vehicle-b")),
        )
    assert type(calibration_error.value) is CalibrationProposalConflictError

    with pytest.raises(CalibrationProposalConflictError) as revision_error:
        validate_calibration_proposal(
            proposal,
            make_revision(revision_id=identifier("revision", "r2")),
        )
    assert type(revision_error.value) is CalibrationProposalConflictError


def test_expected_current_value_matches_canonically_across_compatible_units() -> None:
    stored_value = quantity("180", DEGREE)
    revision = make_revision(values=(stored_value,))
    expected_value = quantity(stored_value.canonical_magnitude(), RADIAN)
    change = make_change(
        expected_current_value=expected_value,
        proposed_value=quantity("181", DEGREE),
    )

    assert validate_calibration_proposal(make_proposal(change), revision) is None


def test_expected_current_value_matches_canonically_across_affine_units() -> None:
    stored_value = quantity("0", DEGREE_CELSIUS)
    revision = make_revision(
        values=(stored_value,),
        value_quantity=COOLANT_TEMPERATURE,
    )
    change = make_change(
        expected_current_value=quantity("273.15", KELVIN),
        proposed_value=quantity("1", DEGREE_CELSIUS),
    )

    assert validate_calibration_proposal(make_proposal(change), revision) is None


@pytest.mark.parametrize(
    ("expected", "proposed_unit"),
    [
        (quantity("180", DEGREE), RADIAN),
        (quantity("0", DEGREE_CELSIUS), KELVIN),
    ],
)
def test_physical_no_op_is_rejected_across_equivalent_units(
    expected: QuantityValue,
    proposed_unit: UnitDefinition,
) -> None:
    proposed = quantity(str(expected.canonical_magnitude()), proposed_unit)

    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            expected_current_value=expected,
            proposed_value=proposed,
        )


def test_expected_value_with_wrong_table_dimension_is_rejected() -> None:
    revision = make_revision()
    change = make_change(
        expected_current_value=quantity("100", KILOPASCAL),
        proposed_value=quantity("101", KILOPASCAL),
    )

    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(make_proposal(change), revision)


def test_proposed_value_with_wrong_table_dimension_is_rejected() -> None:
    revision = make_revision()
    change = make_change(proposed_value=quantity("100", KILOPASCAL))

    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(make_proposal(change), revision)


def test_stale_expected_value_is_a_proposal_conflict() -> None:
    revision = make_revision()
    change = make_change(
        expected_current_value=quantity("9", DEGREE),
        proposed_value=quantity("11", DEGREE),
    )

    with pytest.raises(CalibrationProposalConflictError) as error:
        validate_calibration_proposal(make_proposal(change), revision)
    assert type(error.value) is CalibrationProposalConflictError


def test_unknown_table_and_out_of_range_cell_are_invalid_proposals() -> None:
    revision = make_revision()
    unknown_table = make_change(
        address=CalibrationCellAddress(identifier("table", "missing"), ()),
    )
    curve_revision = make_revision(
        axes=(speed_axis(),),
        values=(quantity("10", DEGREE), quantity("20", DEGREE)),
    )
    out_of_range = make_change(
        address=CalibrationCellAddress(TABLE_ID, (2,)),
        expected_current_value=quantity("10", DEGREE),
        proposed_value=quantity("11", DEGREE),
    )

    with pytest.raises(InvalidCalibrationProposalError) as unknown_table_error:
        validate_calibration_proposal(make_proposal(unknown_table), revision)
    assert type(unknown_table_error.value) is InvalidCalibrationProposalError

    wrong_dimensions = make_change(address=CalibrationCellAddress(TABLE_ID, ()))
    with pytest.raises(InvalidCalibrationProposalError) as dimensions_error:
        validate_calibration_proposal(make_proposal(wrong_dimensions), curve_revision)
    assert type(dimensions_error.value) is InvalidCalibrationProposalError

    with pytest.raises(InvalidCalibrationProposalError) as range_error:
        validate_calibration_proposal(make_proposal(out_of_range), curve_revision)
    assert type(range_error.value) is InvalidCalibrationProposalError
    assert isinstance(unknown_table_error.value.__cause__, InvalidCalibrationError)
    assert isinstance(dimensions_error.value.__cause__, InvalidCalibrationError)
    assert isinstance(range_error.value.__cause__, InvalidCalibrationError)


def test_duplicate_change_ids_are_rejected() -> None:
    change_id = identifier("calibration-change", "same")
    first = make_change(change_id=change_id)
    second = make_change(
        change_id=change_id,
        address=CalibrationCellAddress(TABLE_ID, (1,)),
    )

    with pytest.raises(InvalidCalibrationProposalError):
        make_proposal(first, second)


def test_duplicate_target_addresses_are_rejected() -> None:
    address = CalibrationCellAddress(TABLE_ID, ())
    first = make_change(address=address)
    second = make_change(
        change_id=identifier("calibration-change", "change-2"),
        address=address,
    )

    with pytest.raises(InvalidCalibrationProposalError):
        make_proposal(first, second)


def test_empty_or_mutable_proposal_changes_are_rejected() -> None:
    arguments = {
        "proposal_id": identifier("calibration-proposal", "empty"),
        "calibration_id": CALIBRATION_ID,
        "base_revision_id": REVISION_ID,
    }

    for changes in ((), []):
        with pytest.raises(InvalidCalibrationProposalError):
            CalibrationProposal(**arguments, changes=changes)


def test_proposal_requires_identifier_fields_and_typed_changes() -> None:
    valid_change = make_change()
    arguments = {
        "proposal_id": identifier("calibration-proposal", "valid"),
        "calibration_id": CALIBRATION_ID,
        "base_revision_id": REVISION_ID,
        "changes": (valid_change,),
    }

    for field in ("proposal_id", "calibration_id", "base_revision_id"):
        with pytest.raises(InvalidCalibrationProposalError):
            CalibrationProposal(**(arguments | {field: "invalid"}))
    for field in ("proposal_id", "calibration_id", "base_revision_id"):
        with pytest.raises(InvalidCalibrationProposalError):
            CalibrationProposal(**(arguments | {field: None}))
    with pytest.raises(InvalidCalibrationProposalError):
        CalibrationProposal(**(arguments | {"changes": (object(),)}))


def test_expected_current_value_is_mandatory() -> None:
    with pytest.raises(TypeError):
        CalibrationCellChange(
            change_id=identifier("calibration-change", "missing-expected"),
            address=CalibrationCellAddress(TABLE_ID, ()),
            proposed_value=quantity("11", DEGREE),
            provenance=ProvenanceKind.UNKNOWN,
        )


def test_change_rejects_wrong_runtime_types() -> None:
    valid = {
        "change_id": identifier("calibration-change", "typed"),
        "address": CalibrationCellAddress(TABLE_ID, ()),
        "expected_current_value": quantity("10", DEGREE),
        "proposed_value": quantity("11", DEGREE),
        "provenance": ProvenanceKind.USER_PROVIDED,
    }
    for field, value in (
        ("change_id", "id"),
        ("address", object()),
        ("expected_current_value", object()),
        ("proposed_value", object()),
        ("provenance", "user_provided"),
        ("evidence", [evidence("mutable")]),
        (
            "evidence",
            (
                EvidenceReference(
                    evidence_id=identifier("evidence", "bad-type"),
                    evidence_type="document",
                ),
            ),
        ),
        (
            "evidence",
            (
                EvidenceReference(
                    evidence_id="invalid",
                    evidence_type=EvidenceType.DOCUMENT,
                ),
            ),
        ),
        ("source_result_ids", [identifier("result", "mutable")]),
        ("source_result_ids", (object(),)),
        ("assumptions", ["mutable"]),
        ("notes", ["mutable"]),
    ):
        with pytest.raises(InvalidCalibrationProposalError):
            CalibrationCellChange(**(valid | {field: value}))


def test_duplicate_evidence_and_source_result_ids_are_rejected() -> None:
    repeated_evidence = evidence("same")
    repeated_result = identifier("result", "same")

    with pytest.raises(InvalidCalibrationProposalError):
        make_change(evidence_items=(repeated_evidence, repeated_evidence))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(source_result_ids=(repeated_result, repeated_result))


@pytest.mark.parametrize("field", ["assumptions", "notes"])
@pytest.mark.parametrize("items", [["not-a-tuple"], ("",), (" padded ",)])
def test_assumptions_and_notes_must_be_trimmed_nonblank_tuples(
    field: str,
    items: object,
) -> None:
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(**{field: items})


@pytest.mark.parametrize(
    "provenance",
    [
        ProvenanceKind.VERIFIED,
        ProvenanceKind.MEASURED,
        ProvenanceKind.CALCULATED,
        ProvenanceKind.SIMULATED,
        ProvenanceKind.INFERRED,
        ProvenanceKind.AI_PROPOSED,
        ProvenanceKind.USER_PROVIDED,
        ProvenanceKind.MANUFACTURER_PROVIDED,
        ProvenanceKind.IMPORTED,
    ],
)
def test_traceability_required_provenance_rejects_untraceable_changes(
    provenance: ProvenanceKind,
) -> None:
    with pytest.raises(InvalidCalibrationProposalError) as error:
        make_change(provenance=provenance)
    assert type(error.value) is InvalidCalibrationProposalError


@pytest.mark.parametrize(
    ("provenance", "evidence_items", "source_result_ids"),
    [
        (ProvenanceKind.VERIFIED, (evidence("verified"),), ()),
        (
            ProvenanceKind.MEASURED,
            (evidence("measurement", EvidenceType.MEASUREMENT),),
            (),
        ),
        (
            ProvenanceKind.MEASURED,
            (),
            (identifier("result", "measurement"),),
        ),
        (ProvenanceKind.CALCULATED, (evidence("calculation"),), ()),
        (
            ProvenanceKind.CALCULATED,
            (),
            (identifier("result", "calculation"),),
        ),
        (
            ProvenanceKind.SIMULATED,
            (evidence("model-run", EvidenceType.MODEL_RUN),),
            (),
        ),
        (ProvenanceKind.INFERRED, (evidence("inference"),), ()),
        (ProvenanceKind.INFERRED, (), (identifier("result", "inference"),)),
        (ProvenanceKind.AI_PROPOSED, (evidence("ai-source"),), ()),
        (ProvenanceKind.AI_PROPOSED, (), (identifier("result", "ai-source"),)),
        (ProvenanceKind.USER_PROVIDED, (evidence("user-source"),), ()),
        (
            ProvenanceKind.MANUFACTURER_PROVIDED,
            (evidence("manufacturer-source"),),
            (),
        ),
        (ProvenanceKind.IMPORTED, (evidence("import-source"),), ()),
    ],
)
def test_traceability_required_provenance_accepts_minimum_trace(
    provenance: ProvenanceKind,
    evidence_items: tuple[EvidenceReference, ...],
    source_result_ids: tuple[EngineeringIdentifier, ...],
) -> None:
    change = make_change(
        provenance=provenance,
        evidence_items=evidence_items,
        source_result_ids=source_result_ids,
    )

    assert change.provenance is provenance


@pytest.mark.parametrize(
    ("provenance", "evidence_type", "source_result_ids"),
    [
        (ProvenanceKind.SIMULATED, EvidenceType.DOCUMENT, ()),
        (
            ProvenanceKind.SIMULATED,
            EvidenceType.DOCUMENT,
            (identifier("result", "simulated"),),
        ),
        (ProvenanceKind.MEASURED, EvidenceType.DOCUMENT, ()),
    ],
)
def test_provenance_specific_evidence_types_are_required(
    provenance: ProvenanceKind,
    evidence_type: EvidenceType,
    source_result_ids: tuple[EngineeringIdentifier, ...],
) -> None:
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            provenance=provenance,
            evidence_items=(evidence("wrong-type", evidence_type),),
            source_result_ids=source_result_ids,
        )


@pytest.mark.parametrize(
    "provenance",
    [
        ProvenanceKind.USER_PROVIDED,
        ProvenanceKind.MANUFACTURER_PROVIDED,
        ProvenanceKind.IMPORTED,
    ],
)
def test_source_artifact_provenance_requires_evidence_not_only_result_ids(
    provenance: ProvenanceKind,
) -> None:
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            provenance=provenance,
            source_result_ids=(identifier("result", provenance.value),),
        )


def test_unknown_provenance_remains_untraceable_and_unaccepted() -> None:
    unknown_change = make_change(provenance=ProvenanceKind.UNKNOWN)

    assert unknown_change.evidence == ()
    assert unknown_change.source_result_ids == ()
    assert unknown_change.provenance is ProvenanceKind.UNKNOWN
    fields_in_change = {field.name for field in fields(unknown_change)}
    assert fields_in_change.isdisjoint({"validity", "approval", "authority"})


def test_evidence_and_source_result_tuples_are_immutable_and_identity_unique() -> None:
    evidence_item = evidence("unique")
    result_id = identifier("result", "unique")
    change = make_change(
        provenance=ProvenanceKind.CALCULATED,
        evidence_items=(evidence_item,),
        source_result_ids=(result_id,),
    )

    assert type(change.evidence) is tuple
    assert type(change.source_result_ids) is tuple
    with pytest.raises(FrozenInstanceError):
        change.evidence += (evidence("another"),)
    with pytest.raises(FrozenInstanceError):
        change.source_result_ids += (identifier("result", "another"),)

    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            provenance=ProvenanceKind.USER_PROVIDED,
            evidence_items=(evidence_item, evidence_item),
        )
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            provenance=ProvenanceKind.CALCULATED,
            source_result_ids=(result_id, result_id),
        )


def test_validation_is_all_or_nothing_and_does_not_mutate_inputs() -> None:
    revision = make_revision(
        values=(quantity("10", DEGREE), quantity("20", DEGREE)),
        axes=(speed_axis(),),
    )
    table = revision.get_table(TABLE_ID)
    original_revision = revision
    original_values = table.values
    valid_change = make_change(
        address=CalibrationCellAddress(TABLE_ID, (0,)),
        expected_current_value=quantity("10", DEGREE),
        proposed_value=quantity("12", DEGREE),
    )
    stale_change = make_change(
        change_id=identifier("calibration-change", "stale"),
        address=CalibrationCellAddress(TABLE_ID, (1,)),
        expected_current_value=quantity("19", DEGREE),
        proposed_value=quantity("21", DEGREE),
    )
    proposal = make_proposal(valid_change, stale_change)
    original_proposal = proposal
    original_proposal_fields = tuple(getattr(proposal, field.name) for field in fields(proposal))
    original_change_fields = {
        change: tuple(getattr(change, field.name) for field in fields(change))
        for change in proposal.changes
    }
    original_revision_fields = tuple(getattr(revision, field.name) for field in fields(revision))
    original_table_fields = tuple(
        (table, tuple(getattr(table, field.name) for field in fields(table)))
        for table in revision.tables
    )

    with pytest.raises(CalibrationProposalConflictError):
        validate_calibration_proposal(proposal, revision)

    assert revision is original_revision
    assert table.values is original_values
    assert table.values == (quantity("10", DEGREE), quantity("20", DEGREE))
    assert proposal is original_proposal
    assert proposal.changes == (valid_change, stale_change)
    assert tuple(getattr(proposal, field.name) for field in fields(proposal)) == (
        original_proposal_fields
    )
    for change in proposal.changes:
        assert (
            tuple(getattr(change, field.name) for field in fields(change))
            == (original_change_fields[change])
        )
    assert tuple(getattr(revision, field.name) for field in fields(revision)) == (
        original_revision_fields
    )
    for table, original_fields in original_table_fields:
        assert tuple(getattr(table, field.name) for field in fields(table)) == original_fields
    assert all(
        current is original
        for current, original in zip(
            table.values,
            original_values,
            strict=True,
        )
    )


def test_validation_rejects_wrong_runtime_arguments() -> None:
    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(object(), make_revision())
    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(make_proposal(make_change()), object())


def test_contract_runtime_types_are_exact_not_subclass_compatible() -> None:
    class DerivedIdentifier(EngineeringIdentifier):
        pass

    class DerivedAddress(CalibrationCellAddress):
        pass

    class DerivedQuantityValue(QuantityValue):
        pass

    class DerivedEvidenceReference(EvidenceReference):
        pass

    class DerivedChange(CalibrationCellChange):
        pass

    class DerivedProposal(CalibrationProposal):
        pass

    class DerivedRevision(CalibrationRevision):
        pass

    class DerivedTuple(tuple):
        pass

    class DerivedText(str):
        pass

    with pytest.raises(InvalidCalibrationProposalError):
        make_change(change_id=DerivedIdentifier("change", "derived"))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(address=DerivedAddress(TABLE_ID, ()))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(expected_current_value=DerivedQuantityValue(Decimal("10"), DEGREE))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(proposed_value=DerivedQuantityValue(Decimal("11"), DEGREE))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(
            evidence_items=(
                DerivedEvidenceReference(
                    evidence_id=identifier("evidence", "derived"),
                    evidence_type=EvidenceType.DOCUMENT,
                ),
            )
        )
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(evidence_items=DerivedTuple((evidence("derived-tuple"),)))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(source_result_ids=DerivedTuple((identifier("result", "derived"),)))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(assumptions=DerivedTuple(("derived",)))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(assumptions=(DerivedText("derived"),))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(notes=DerivedTuple(("derived",)))
    with pytest.raises(InvalidCalibrationProposalError):
        make_change(notes=(DerivedText("derived"),))

    valid_change = make_change()
    with pytest.raises(InvalidCalibrationProposalError):
        CalibrationProposal(
            proposal_id=identifier("proposal", "derived-change"),
            calibration_id=CALIBRATION_ID,
            base_revision_id=REVISION_ID,
            changes=DerivedTuple((valid_change,)),
        )
    with pytest.raises(InvalidCalibrationProposalError):
        CalibrationProposal(
            proposal_id=identifier("proposal", "derived-member"),
            calibration_id=CALIBRATION_ID,
            base_revision_id=REVISION_ID,
            changes=(
                DerivedChange(
                    change_id=identifier("change", "derived"),
                    address=CalibrationCellAddress(TABLE_ID, ()),
                    expected_current_value=quantity("10", DEGREE),
                    proposed_value=quantity("11", DEGREE),
                    provenance=ProvenanceKind.USER_PROVIDED,
                ),
            ),
        )

    proposal = make_proposal(valid_change)
    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(
            DerivedProposal(
                proposal_id=proposal.proposal_id,
                calibration_id=proposal.calibration_id,
                base_revision_id=proposal.base_revision_id,
                changes=proposal.changes,
            ),
            make_revision(),
        )
    with pytest.raises(InvalidCalibrationProposalError):
        validate_calibration_proposal(
            proposal,
            DerivedRevision(
                revision_id=REVISION_ID,
                calibration_id=CALIBRATION_ID,
                tables=make_revision().tables,
            ),
        )


def test_provenance_origin_does_not_imply_acceptance_or_validity() -> None:
    traceability = (
        (ProvenanceKind.VERIFIED, (evidence("verified"),), ()),
        (
            ProvenanceKind.MEASURED,
            (evidence("measurement", EvidenceType.MEASUREMENT),),
            (),
        ),
        (ProvenanceKind.CALCULATED, (evidence("calculation"),), ()),
        (ProvenanceKind.SIMULATED, (evidence("model-run", EvidenceType.MODEL_RUN),), ()),
        (ProvenanceKind.INFERRED, (evidence("inference"),), ()),
        (ProvenanceKind.AI_PROPOSED, (evidence("ai-source"),), ()),
        (ProvenanceKind.UNKNOWN, (), ()),
        (ProvenanceKind.USER_PROVIDED, (evidence("user-source"),), ()),
        (
            ProvenanceKind.MANUFACTURER_PROVIDED,
            (evidence("manufacturer-source"),),
            (),
        ),
        (ProvenanceKind.IMPORTED, (evidence("import-source"),), ()),
    )
    for provenance, evidence_items, source_result_ids in traceability:
        change = make_change(
            provenance=provenance,
            evidence_items=evidence_items,
            source_result_ids=source_result_ids,
        )
        assert change.provenance is provenance
        change_fields = {field.name for field in fields(change)}
        assert change_fields.isdisjoint({"validity", "approval", "authority"})


def test_error_hierarchy_is_specific_and_remains_under_domain_error() -> None:
    assert issubclass(CalibrationProposalError, InvalidCalibrationError)
    assert issubclass(InvalidCalibrationProposalError, CalibrationProposalError)
    assert issubclass(CalibrationProposalConflictError, CalibrationProposalError)
    assert issubclass(CalibrationProposalError, DomainError)


def test_every_public_data_contract_is_frozen() -> None:
    change = make_change()
    proposal = make_proposal(change)
    instances = ((CalibrationCellChange, change), (CalibrationProposal, proposal))

    for contract, instance in instances:
        assert "__dataclass_fields__" in contract.__dict__
        field_name = fields(instance)[0].name
        with pytest.raises(FrozenInstanceError):
            setattr(instance, field_name, getattr(instance, field_name))


def test_proposal_preserves_change_order_without_sorting() -> None:
    first = make_change(
        change_id=identifier("calibration-change", "second-coordinate"),
        address=CalibrationCellAddress(TABLE_ID, (1,)),
    )
    second = make_change(
        change_id=identifier("calibration-change", "first-coordinate"),
        address=CalibrationCellAddress(TABLE_ID, (0,)),
    )
    proposal = make_proposal(first, second)

    assert proposal.changes == (first, second)


def test_contracts_contain_no_authority_transport_or_application_fields() -> None:
    forbidden = {
        "approved_by",
        "approval",
        "authority",
        "authorship",
        "candidate_revision",
        "confidence",
        "measurement_uncertainty",
        "apply",
        "can_id",
        "ecu_address",
        "binary_offset",
        "byte_order",
        "checksum",
        "vendor_format",
        "validity",
    }
    fields_in_contracts = {
        field.name
        for contract in (CalibrationCellChange, CalibrationProposal)
        for field in fields(contract)
    }

    assert fields_in_contracts.isdisjoint(forbidden)
    proposal = make_proposal(make_change())
    assert not hasattr(proposal, "apply")
    assert not hasattr(proposal, "create_candidate_revision")


def test_all_domain_0007_contracts_are_exported() -> None:
    import standailone.calibration as calibration

    assert calibration.CalibrationCellChange is CalibrationCellChange
    assert calibration.CalibrationProposal is CalibrationProposal
    assert calibration.CalibrationProposalError is CalibrationProposalError
    assert calibration.InvalidCalibrationProposalError is InvalidCalibrationProposalError
    assert calibration.CalibrationProposalConflictError is CalibrationProposalConflictError
    assert calibration.validate_calibration_proposal is validate_calibration_proposal
