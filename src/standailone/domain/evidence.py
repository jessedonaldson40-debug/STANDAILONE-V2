"""Evidence, confidence, and measurement-uncertainty contracts."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from standailone.domain.errors import (
    InvalidConfidenceError,
    InvalidEvidenceError,
    InvalidUncertaintyError,
)
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.quantities import QuantityValue
from standailone.domain.units import to_decimal


class EvidenceType(StrEnum):
    """Type of supporting or conflicting engineering evidence."""

    MEASUREMENT = "measurement"
    DATASET = "dataset"
    DOCUMENT = "document"
    CALIBRATION = "calibration"
    MODEL_RUN = "model_run"
    TEST_RESULT = "test_result"
    USER_ASSERTION = "user_assertion"
    EXTERNAL_REFERENCE = "external_reference"
    SOFTWARE_ARTIFACT = "software_artifact"


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    """Immutable reference to an engineering-evidence artifact."""

    evidence_id: EngineeringIdentifier
    evidence_type: EvidenceType
    content_hash: str | None = None
    locator: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        if self.content_hash is not None:
            if not self.content_hash.strip():
                raise InvalidEvidenceError("Evidence content hash cannot be blank.")

            if self.content_hash != self.content_hash.strip():
                raise InvalidEvidenceError("Evidence content hash must be trimmed.")

        if self.locator is not None and not self.locator.strip():
            raise InvalidEvidenceError("Evidence locator cannot be blank.")


@dataclass(frozen=True, slots=True)
class Confidence:
    """Method-qualified confidence score between zero and one."""

    score: Decimal
    method: str

    def __post_init__(self) -> None:
        try:
            score = to_decimal(self.score)
        except Exception as error:
            raise InvalidConfidenceError("Invalid confidence score.") from error

        if score < 0 or score > 1:
            raise InvalidConfidenceError("Confidence score must be between zero and one.")

        if not isinstance(self.method, str) or not self.method.strip():
            raise InvalidConfidenceError("Confidence method must be nonempty.")

        object.__setattr__(self, "score", score)


@dataclass(frozen=True, slots=True)
class MeasurementUncertainty:
    """Initial scalar measurement-uncertainty representation."""

    standard_uncertainty: QuantityValue
    method: str
    coverage_factor: Decimal | None = None
    confidence_level: Decimal | None = None

    def __post_init__(self) -> None:
        if self.standard_uncertainty.magnitude < 0:
            raise InvalidUncertaintyError("Standard uncertainty cannot be negative.")

        if not isinstance(self.method, str) or not self.method.strip():
            raise InvalidUncertaintyError("Uncertainty method must be nonempty.")

        if self.coverage_factor is not None:
            coverage_factor = to_decimal(self.coverage_factor)

            if coverage_factor <= 0:
                raise InvalidUncertaintyError("Coverage factor must be positive.")

            object.__setattr__(
                self,
                "coverage_factor",
                coverage_factor,
            )

        if self.confidence_level is not None:
            confidence_level = to_decimal(self.confidence_level)

            if confidence_level < 0 or confidence_level > 1:
                raise InvalidUncertaintyError("Confidence level must be between zero and one.")

            object.__setattr__(
                self,
                "confidence_level",
                confidence_level,
            )
