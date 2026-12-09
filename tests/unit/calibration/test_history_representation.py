from dataclasses import FrozenInstanceError, replace
from decimal import Decimal

import pytest

from standailone.calibration import (
    REPRESENTATION_TYPE,
    REPRESENTATION_VERSION,
    BoundedCalibrationRule,
    CalibrationApplicationResult,
    CalibrationAuthorityDecision,
    CalibrationAxis,
    CalibrationCellAddress,
    CalibrationCellAddressRepresentation,
    CalibrationCellChange,
    CalibrationDecisionDisposition,
    CalibrationHistoryCatalogCompatibilityError,
    CalibrationHistoryCompatibilityReport,
    CalibrationHistoryDomainConstructionError,
    CalibrationHistoryReconstructionError,
    CalibrationHistoryRepresentation,
    CalibrationHistorySemanticDefinitionConflictError,
    CalibrationHistorySnapshot,
    CalibrationProposal,
    CalibrationRevision,
    CalibrationRuleSet,
    CalibrationTable,
    CalibrationTableDefinition,
    CalibrationTableRepresentation,
    CompatibilityIssueKind,
    EngineeringIdentifierRepresentation,
    ExactCalibrationRule,
    InvalidCalibrationHistoryRepresentationError,
    MaximumCalibrationRule,
    MinimumCalibrationRule,
    QuantityValueRepresentation,
    RuleSeverity,
    UnsupportedCalibrationHistoryRepresentationTypeError,
    UnsupportedCalibrationHistoryRepresentationVersionError,
    assess_calibration_history_compatibility,
    calibration_history_from_representation,
    calibration_history_to_representation,
    reconstruct_calibration_revision_history,
)
from standailone.calibration.application import apply_calibration_authority_decision
from standailone.calibration.rules import (
    evaluate_calibration_proposal,
)
from standailone.domain.automotive_quantities import (
    COOLANT_TEMPERATURE,
    ENGINE_SPEED,
    FUEL_RAIL_PRESSURE,
    MANIFOLD_ABSOLUTE_PRESSURE,
)
from standailone.domain.automotive_units import REVOLUTION_PER_MINUTE
from standailone.domain.evidence import EvidenceReference, EvidenceType
from standailone.domain.primitives import EngineeringIdentifier, ProvenanceKind
from standailone.domain.quantities import QuantityValue
from standailone.domain.units import UnitDefinition

CALIBRATION_ID = EngineeringIdentifier("calibration", "vehicle-a")
TABLE_ID = EngineeringIdentifier("table", "engine-speed")
AXIS_ID = EngineeringIdentifier("axis", "engine-speed")


def _identifier(namespace: str, value: str) -> EngineeringIdentifier:
    return EngineeringIdentifier(namespace, value)


def _speed(value: str) -> QuantityValue:
    return QuantityValue(Decimal(value), REVOLUTION_PER_MINUTE)


def _revision(
    revision_id: EngineeringIdentifier,
    *,
    calibration_id: EngineeringIdentifier = CALIBRATION_ID,
    parent_revision_id: EngineeringIdentifier | None = None,
    values: tuple[str, str] = ("3000.00", "3200"),
) -> CalibrationRevision:
    axis = CalibrationAxis(
        axis_id=AXIS_ID,
        quantity=ENGINE_SPEED,
        breakpoints=(_speed("1000"), _speed("2000")),
        description="Engine-speed breakpoints",
    )
    definition = CalibrationTableDefinition(
        table_id=TABLE_ID,
        value_quantity=ENGINE_SPEED,
        axes=(axis,),
        description="Engine-speed calibration curve",
    )
    return CalibrationRevision(
        revision_id=revision_id,
        calibration_id=calibration_id,
        tables=(
            CalibrationTable(
                definition=definition,
                values=tuple(_speed(value) for value in values),
            ),
        ),
        parent_revision_id=parent_revision_id,
        description=f"Revision {revision_id.value}",
    )


def _application_result(
    base: CalibrationRevision,
    successor_name: str,
    proposed_value: str,
) -> CalibrationApplicationResult:
    proposal_id = _identifier("proposal", successor_name)
    change = CalibrationCellChange(
        change_id=_identifier("change", successor_name),
        address=CalibrationCellAddress(TABLE_ID, (0,)),
        expected_current_value=base.tables[0].values[0],
        proposed_value=_speed(proposed_value),
        provenance=ProvenanceKind.USER_PROVIDED,
        evidence=(
            EvidenceReference(
                evidence_id=_identifier("evidence", f"change-{successor_name}"),
                evidence_type=EvidenceType.DOCUMENT,
                locator=f"calibration-record:{successor_name}",
                description="Source record for proposed calibration value.",
            ),
        ),
        assumptions=("Existing table geometry remains applicable.",),
        notes=("Reviewed in the controlled test fixture.",),
    )
    proposal = CalibrationProposal(
        proposal_id=proposal_id,
        calibration_id=base.calibration_id,
        base_revision_id=base.revision_id,
        changes=(change,),
    )
    rule_evidence = EvidenceReference(
        evidence_id=_identifier("evidence", f"rule-{successor_name}"),
        evidence_type=EvidenceType.TEST_RESULT,
        locator=f"rule-check:{successor_name}",
    )
    rules = CalibrationRuleSet(
        rule_set_id=_identifier("rule-set", successor_name),
        rules=(
            MinimumCalibrationRule(
                rule_id=_identifier("rule", f"minimum-{successor_name}"),
                name="Minimum engine speed",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.WARNING,
                rationale="Validate the lower calibration boundary.",
                minimum=_speed("500"),
                evidence=(rule_evidence,),
            ),
            MaximumCalibrationRule(
                rule_id=_identifier("rule", f"maximum-{successor_name}"),
                name="Maximum engine speed",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.CRITICAL,
                rationale="Validate the upper calibration boundary.",
                maximum=_speed("9000"),
            ),
            BoundedCalibrationRule(
                rule_id=_identifier("rule", f"bounded-{successor_name}"),
                name="Engine speed interval",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.ERROR,
                rationale="Validate the complete interval.",
                minimum=_speed("500"),
                maximum=_speed("9000"),
            ),
            ExactCalibrationRule(
                rule_id=_identifier("rule", f"exact-{successor_name}"),
                name="Exact engine speed",
                quantity=ENGINE_SPEED,
                severity=RuleSeverity.ADVISORY,
                rationale="Retain an exact-value evaluation example.",
                exact_value=_speed("3500"),
            ),
        ),
        description="Rule snapshot retained with the application evidence.",
    )
    evaluation = evaluate_calibration_proposal(
        rules,
        proposal,
        base,
        _identifier("evaluation", successor_name),
    )
    decision = CalibrationAuthorityDecision(
        decision_id=_identifier("decision", successor_name),
        authority_id=_identifier("authority", "test-authority"),
        proposal=proposal,
        evaluation=evaluation,
        disposition=CalibrationDecisionDisposition.APPROVED,
        rationale="Approved for controlled application in the test fixture.",
        evidence=(
            EvidenceReference(
                evidence_id=_identifier("evidence", f"decision-{successor_name}"),
                evidence_type=EvidenceType.DOCUMENT,
                description="Authority rationale attachment.",
            ),
        ),
    )
    return apply_calibration_authority_decision(
        application_id=_identifier("application", successor_name),
        decision=decision,
        base_revision=base,
        successor_revision_id=_identifier("revision", successor_name),
    )


def _branched_snapshot() -> CalibrationHistorySnapshot:
    root = _revision(_identifier("revision", "root"))
    left = _application_result(root, "left", "3400")
    right = _application_result(root, "right", "3600")
    left_revision = left.successor_revision
    grandchild = _application_result(left_revision, "grandchild", "3800")
    return CalibrationHistorySnapshot(
        calibration_id=CALIBRATION_ID,
        root_revision=root,
        application_results=(grandchild, right, left),
    )


def _with_root_table(
    representation: CalibrationHistoryRepresentation,
    table: CalibrationTableRepresentation,
) -> CalibrationHistoryRepresentation:
    root = replace(representation.root_revision, tables=(table,))
    return replace(representation, root_revision=root)


def test_round_trip_reconstructs_branched_history_through_public_operations() -> None:
    snapshot = _branched_snapshot()

    representation = calibration_history_to_representation(snapshot)
    restored = calibration_history_from_representation(representation)
    history = reconstruct_calibration_revision_history(restored)

    assert restored == snapshot
    assert restored.root_revision is not snapshot.root_revision
    assert tuple(item.revision_id.value for item in history.revisions) == (
        "grandchild",
        "left",
        "right",
        "root",
    )
    assert history.root_revision == snapshot.root_revision


def test_root_only_history_and_finite_decimal_values_round_trip_without_float() -> None:
    root = _revision(_identifier("revision", "root"))
    snapshot = CalibrationHistorySnapshot(CALIBRATION_ID, root, ())

    representation = calibration_history_to_representation(snapshot)
    restored = calibration_history_from_representation(representation)

    magnitude = representation.root_revision.tables[0].values[0].magnitude
    assert type(magnitude) is Decimal
    assert magnitude == Decimal("3000.00")
    assert restored.root_revision.tables[0].values[0].magnitude == Decimal("3000.00")
    assert restored.application_results == ()


def test_automotive_quantity_semantics_use_explicit_typed_tokens() -> None:
    quantities = (
        MANIFOLD_ABSOLUTE_PRESSURE,
        COOLANT_TEMPERATURE,
        FUEL_RAIL_PRESSURE,
    )
    root = CalibrationRevision(
        revision_id=_identifier("revision", "semantic-root"),
        calibration_id=CALIBRATION_ID,
        tables=tuple(
            CalibrationTable(
                definition=CalibrationTableDefinition(
                    table_id=_identifier("table", quantity.quantity_id.value),
                    value_quantity=quantity,
                ),
                values=(
                    QuantityValue(
                        Decimal("1"),
                        quantity.canonical_unit,
                    ),
                ),
            )
            for quantity in quantities
        ),
    )

    representation = calibration_history_to_representation(
        CalibrationHistorySnapshot(CALIBRATION_ID, root, ())
    )
    represented = {
        table.definition.value_quantity.quantity_id.value: table.definition.value_quantity
        for table in representation.root_revision.tables
    }

    assert represented["manifold_absolute_pressure"].pressure_reference_token == (
        "pressure-reference.absolute"
    )
    assert represented["coolant_temperature"].temperature_semantic_token == (
        "temperature-semantic.absolute"
    )
    assert represented["fuel_rail_pressure"].semantic_status_token == (
        "quantity-semantic-status.requires-reference"
    )


def test_unknown_self_describing_unit_is_preserved_when_domain_allows_it() -> None:
    custom_unit = UnitDefinition(
        unit_id=_identifier("unit", "custom-rpm"),
        symbol="custom-rpm",
        dimension=REVOLUTION_PER_MINUTE.dimension,
        scale_to_canonical=REVOLUTION_PER_MINUTE.scale_to_canonical,
        offset_to_canonical=REVOLUTION_PER_MINUTE.offset_to_canonical,
    )
    root = CalibrationRevision(
        revision_id=_identifier("revision", "custom-unit-root"),
        calibration_id=CALIBRATION_ID,
        tables=(
            CalibrationTable(
                definition=CalibrationTableDefinition(
                    table_id=TABLE_ID,
                    value_quantity=ENGINE_SPEED,
                ),
                values=(QuantityValue(Decimal("3000"), custom_unit),),
            ),
        ),
    )
    snapshot = CalibrationHistorySnapshot(CALIBRATION_ID, root, ())
    representation = calibration_history_to_representation(snapshot)

    assert assess_calibration_history_compatibility(representation).is_compatible
    restored = calibration_history_from_representation(representation)
    assert restored.root_revision.tables[0].values[0].unit == custom_unit


def test_representation_tokens_and_nested_decision_evidence_are_explicit() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    result = representation.application_results[0]
    decision = result.record.decision
    change = decision.proposal.changes[0]
    rule = decision.evaluation.rule_set.rules[0]

    assert representation.representation_type == REPRESENTATION_TYPE
    assert representation.representation_version == REPRESENTATION_VERSION
    assert change.provenance_token == "provenance.user-provided"
    assert change.evidence[0].evidence_type_token == "evidence-type.document"
    assert decision.disposition_token == "decision-disposition.approved"
    assert decision.evidence[0].evidence_type_token == "evidence-type.document"
    finding = decision.evaluation.findings[0]
    assert finding.value_role_token == "rule-value-role.proposed"
    assert any(
        item.disposition_token == "rule-disposition.violation"
        for item in decision.evaluation.findings
    )
    assert rule.rule_type_token == "calibration-rule.minimum"
    assert rule.severity_token == "rule-severity.warning"
    assert rule.evidence[0].evidence_type_token == "evidence-type.test-result"


def test_snapshot_normalizes_nonsemantic_application_result_order() -> None:
    snapshot = _branched_snapshot()

    keys = tuple(
        (result.record.successor_revision_id.namespace, result.record.successor_revision_id.value)
        for result in snapshot.application_results
    )

    assert keys == tuple(sorted(keys))
    representation = calibration_history_to_representation(snapshot)
    represented_keys = tuple(
        (
            result.record.successor_revision_id.namespace,
            result.record.successor_revision_id.value,
        )
        for result in representation.application_results
    )
    assert represented_keys == tuple(sorted(represented_keys))


def test_representation_values_are_immutable_and_reject_mutable_collections() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())

    with pytest.raises(FrozenInstanceError):
        representation.representation_version = 2
    with pytest.raises(InvalidCalibrationHistoryRepresentationError):
        CalibrationCellAddressRepresentation(
            table_id=EngineeringIdentifierRepresentation("table", "bad"),
            coordinate=[0],
        )
    with pytest.raises(InvalidCalibrationHistoryRepresentationError):
        QuantityValueRepresentation(
            magnitude=Decimal("NaN"),
            unit=representation.root_revision.tables[0].values[0].unit,
        )


def test_unsupported_representation_type_and_version_fail_closed() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())

    with pytest.raises(UnsupportedCalibrationHistoryRepresentationTypeError):
        calibration_history_from_representation(
            replace(representation, representation_type="future.calibration-history")
        )
    with pytest.raises(UnsupportedCalibrationHistoryRepresentationVersionError):
        calibration_history_from_representation(replace(representation, representation_version=2))


def test_unknown_enum_token_is_a_representation_failure() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    result = representation.application_results[0]
    decision = result.record.decision
    change = replace(
        decision.proposal.changes[0],
        provenance_token="provenance.future-kind",
    )
    proposal = replace(decision.proposal, changes=(change,))
    changed_decision = replace(decision, proposal=proposal)
    record = replace(result.record, decision=changed_decision)
    changed_result = replace(result, record=record)
    malformed = replace(
        representation,
        application_results=(changed_result, *representation.application_results[1:]),
    )

    with pytest.raises(InvalidCalibrationHistoryRepresentationError):
        calibration_history_from_representation(malformed)


def test_current_catalog_match_is_reported_without_replacing_embedded_values() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())

    report = assess_calibration_history_compatibility(representation)
    restored = calibration_history_from_representation(representation)

    assert isinstance(report, CalibrationHistoryCompatibilityReport)
    assert report.is_compatible
    assert restored.root_revision.tables[0].definition.value_quantity == ENGINE_SPEED


def test_changed_canonical_quantity_definition_is_incompatible(monkeypatch) -> None:
    from standailone.calibration import history_representation as representation_module

    representation = calibration_history_to_representation(_branched_snapshot())
    changed_current_quantity = replace(ENGINE_SPEED, description="Changed current definition.")
    monkeypatch.setattr(
        representation_module,
        "AUTOMOTIVE_QUANTITY_DEFINITIONS",
        tuple(
            changed_current_quantity if item.quantity_id == ENGINE_SPEED.quantity_id else item
            for item in representation_module.AUTOMOTIVE_QUANTITY_DEFINITIONS
        ),
    )

    report = assess_calibration_history_compatibility(representation)

    assert any(
        issue.kind is CompatibilityIssueKind.CHANGED_CANONICAL_QUANTITY for issue in report.issues
    )
    with pytest.raises(CalibrationHistoryCatalogCompatibilityError):
        calibration_history_from_representation(representation)


def test_missing_canonical_quantity_is_reported_and_not_reconstructed() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    table = representation.root_revision.tables[0]
    missing_quantity = replace(
        table.definition.value_quantity,
        quantity_id=EngineeringIdentifierRepresentation("quantity", "not-in-catalog"),
    )
    changed = _with_root_table(
        representation,
        replace(table, definition=replace(table.definition, value_quantity=missing_quantity)),
    )

    report = assess_calibration_history_compatibility(changed)

    assert any(
        issue.kind is CompatibilityIssueKind.MISSING_CANONICAL_QUANTITY for issue in report.issues
    )
    with pytest.raises(CalibrationHistoryCatalogCompatibilityError):
        calibration_history_from_representation(changed)


def test_conflicting_embedded_definition_with_same_identity_is_distinguished() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    table = representation.root_revision.tables[0]
    changed_quantity = replace(
        table.definition.value_quantity,
        description="Conflicting definition.",
    )
    changed = _with_root_table(
        representation,
        replace(table, definition=replace(table.definition, value_quantity=changed_quantity)),
    )

    report = assess_calibration_history_compatibility(changed)

    assert any(
        issue.kind is CompatibilityIssueKind.EMBEDDED_QUANTITY_CONFLICT for issue in report.issues
    )
    assert (
        sum(
            issue.kind is CompatibilityIssueKind.EMBEDDED_QUANTITY_CONFLICT
            for issue in report.issues
        )
        == 1
    )
    with pytest.raises(CalibrationHistorySemanticDefinitionConflictError):
        calibration_history_from_representation(changed)


def test_embedded_unit_identifier_conflict_is_reported() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    table = representation.root_revision.tables[0]
    altered_unit = replace(
        table.values[0].unit,
        scale_to_canonical=table.values[0].unit.scale_to_canonical * Decimal("2"),
    )
    altered_value = replace(table.values[0], unit=altered_unit)
    changed = _with_root_table(
        representation,
        replace(table, values=(altered_value, *table.values[1:])),
    )

    report = assess_calibration_history_compatibility(changed)

    assert any(
        issue.kind is CompatibilityIssueKind.EMBEDDED_UNIT_CONFLICT for issue in report.issues
    )
    with pytest.raises(CalibrationHistorySemanticDefinitionConflictError):
        calibration_history_from_representation(changed)


def test_current_unit_catalog_drift_is_reported(monkeypatch) -> None:
    from standailone.calibration import history_representation as representation_module
    from standailone.domain.automotive_units import AUTOMOTIVE_UNITS

    representation = calibration_history_to_representation(_branched_snapshot())
    current_unit = REVOLUTION_PER_MINUTE
    changed_unit = replace(
        current_unit,
        scale_to_canonical=current_unit.scale_to_canonical * Decimal("2"),
    )

    class ChangedUnitRegistry:
        def units(self):
            return tuple(
                changed_unit if unit.unit_id == current_unit.unit_id else unit
                for unit in AUTOMOTIVE_UNITS.units()
            )

    monkeypatch.setattr(representation_module, "AUTOMOTIVE_UNITS", ChangedUnitRegistry())
    report = assess_calibration_history_compatibility(representation)

    assert any(
        issue.kind is CompatibilityIssueKind.CURRENT_UNIT_CONFLICT for issue in report.issues
    )
    with pytest.raises(CalibrationHistoryCatalogCompatibilityError):
        calibration_history_from_representation(representation)


def test_valid_representation_with_invalid_domain_table_fails_construction() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    table = representation.root_revision.tables[0]
    changed = _with_root_table(representation, replace(table, values=()))

    with pytest.raises(CalibrationHistoryDomainConstructionError):
        calibration_history_from_representation(changed)


def test_envelope_calibration_identity_mismatch_fails_domain_construction() -> None:
    representation = calibration_history_to_representation(_branched_snapshot())
    changed = replace(
        representation,
        calibration_id=EngineeringIdentifierRepresentation("calibration", "other"),
    )

    with pytest.raises(CalibrationHistoryDomainConstructionError):
        calibration_history_from_representation(changed)


def test_decoded_application_graph_with_unreachable_base_fails_history_reconstruction() -> None:
    root = _revision(_identifier("revision", "root"))
    external_root = _revision(
        _identifier("revision", "external-root"),
        calibration_id=_identifier("calibration", "other"),
    )
    external_result = _application_result(external_root, "external-child", "3400")
    external_representation = calibration_history_to_representation(
        CalibrationHistorySnapshot(external_root.calibration_id, external_root, (external_result,))
    )
    malformed = replace(
        external_representation,
        calibration_id=EngineeringIdentifierRepresentation(
            CALIBRATION_ID.namespace,
            CALIBRATION_ID.value,
        ),
        root_revision=calibration_history_to_representation(
            CalibrationHistorySnapshot(CALIBRATION_ID, root, ())
        ).root_revision,
    )

    with pytest.raises(CalibrationHistoryReconstructionError):
        calibration_history_from_representation(malformed)


def test_two_representations_reconstruct_equal_domain_values_without_identity_assumptions() -> None:
    snapshot = _branched_snapshot()
    first = calibration_history_to_representation(snapshot)
    second = calibration_history_to_representation(snapshot)
    restored_first = calibration_history_from_representation(first)
    restored_second = calibration_history_from_representation(second)

    assert first == second
    assert restored_first == restored_second
    assert restored_first.root_revision is not restored_second.root_revision
    assert (
        reconstruct_calibration_revision_history(restored_first).revisions
        == reconstruct_calibration_revision_history(restored_second).revisions
    )
