"""Errors raised by versioned calibration-history representations."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationHistoryRepresentationError(InvalidCalibrationError):
    """Base error for calibration-history representation failures."""


class InvalidCalibrationHistoryRepresentationError(CalibrationHistoryRepresentationError):
    """Raised when a logical representation value is malformed."""


class UnsupportedCalibrationHistoryRepresentationTypeError(CalibrationHistoryRepresentationError):
    """Raised when a representation discriminator is unsupported."""


class UnsupportedCalibrationHistoryRepresentationVersionError(
    CalibrationHistoryRepresentationError
):
    """Raised when a representation version is unsupported."""


class CalibrationHistorySemanticDefinitionConflictError(CalibrationHistoryRepresentationError):
    """Raised when one snapshot assigns conflicting meanings to a semantic identifier."""


class CalibrationHistoryCatalogCompatibilityError(CalibrationHistoryRepresentationError):
    """Raised when embedded semantics cannot be reconstructed against current catalogs."""


class CalibrationHistoryDomainConstructionError(CalibrationHistoryRepresentationError):
    """Raised when valid representation values cannot construct domain objects."""


class CalibrationHistoryReconstructionError(CalibrationHistoryRepresentationError):
    """Raised when valid domain objects cannot reconstruct a complete history."""
