"""Traceable engineering-result boundary objects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from standailone.domain.errors import InvalidResultStateError
from standailone.domain.evidence import (
    Confidence,
    EvidenceReference,
    EvidenceType,
    MeasurementUncertainty,
)
from standailone.domain.primitives import (
    EngineeringIdentifier,
    ProvenanceKind,
    ValidityState,
)
from standailone.domain.quantities import QuantityValue


def _require_timezone_aware(
    value: datetime | None,
    field_name: str,
) -> None:
    if value is None:
        return

    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidResultStateError(f"{field_name} must be timezone-aware.")


@dataclass(frozen=True, slots=True)
class EngineeringResult:
    """Immutable engineering claim with traceability and state."""

    result_id: EngineeringIdentifier
    quantity_id: EngineeringIdentifier
    provenance: ProvenanceKind
    validity: ValidityState
    created_at: datetime
    value: QuantityValue | None = None
    observed_at: datetime | None = None
    evidence: tuple[EvidenceReference, ...] = ()
    parent_result_ids: tuple[EngineeringIdentifier, ...] = ()
    confidence: Confidence | None = None
    uncertainty: MeasurementUncertainty | None = None
    assumptions: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_timezone_aware(self.created_at, "created_at")
        _require_timezone_aware(self.observed_at, "observed_at")

        if self.result_id in self.parent_result_ids:
            raise InvalidResultStateError("A result cannot reference itself as a parent.")

        if self.validity is ValidityState.UNAVAILABLE and self.value is not None:
            raise InvalidResultStateError("Unavailable results cannot carry a normal value.")

        value_required_states = {
            ValidityState.VALID,
            ValidityState.OUTSIDE_ENVELOPE,
            ValidityState.STALE,
        }

        if self.validity in value_required_states and self.value is None:
            raise InvalidResultStateError(f"{self.validity.value} results require a value.")

        if self.provenance is ProvenanceKind.VERIFIED and not self.evidence:
            raise InvalidResultStateError("Verified provenance requires evidence.")

        if (
            self.provenance is ProvenanceKind.CALCULATED
            and not self.parent_result_ids
            and not self.evidence
        ):
            raise InvalidResultStateError(
                "Calculated provenance requires parent results or evidence."
            )

        if self.provenance is ProvenanceKind.SIMULATED:
            has_model_run = any(
                item.evidence_type is EvidenceType.MODEL_RUN for item in self.evidence
            )

            if not has_model_run:
                raise InvalidResultStateError("Simulated provenance requires model-run evidence.")

        if self.provenance is ProvenanceKind.AI_PROPOSED and self.validity is ValidityState.VALID:
            raise InvalidResultStateError("AI-proposed results cannot be created as valid.")

        if self.uncertainty is not None:
            if self.value is None:
                raise InvalidResultStateError("Uncertainty cannot exist without a quantity value.")

            if self.uncertainty.standard_uncertainty.dimension != self.value.dimension:
                raise InvalidResultStateError("Uncertainty dimension must match result dimension.")
