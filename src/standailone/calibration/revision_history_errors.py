"""Errors raised by calibration revision-history contracts."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationRevisionHistoryError(InvalidCalibrationError):
    """Base error for calibration revision-history failures."""


class InvalidCalibrationRevisionHistoryError(CalibrationRevisionHistoryError):
    """Raised when a history operation or root contract is malformed."""


class CalibrationRevisionHistoryConflictError(CalibrationRevisionHistoryError):
    """Raised when a valid input conflicts with the established history."""


class DuplicateCalibrationRevisionIdentityError(CalibrationRevisionHistoryConflictError):
    """Raised when a revision identity is already present in the history."""


class UnknownCalibrationParentRevisionError(CalibrationRevisionHistoryConflictError):
    """Raised when application evidence names a base absent from the history."""


class UnknownCalibrationRevisionError(CalibrationRevisionHistoryConflictError):
    """Raised when a queried revision is absent from the history."""


class InconsistentCalibrationApplicationEvidenceError(CalibrationRevisionHistoryConflictError):
    """Raised when DOMAIN-0010 application evidence is internally inconsistent."""


class CalibrationRevisionLineageConflictError(CalibrationRevisionHistoryConflictError):
    """Raised when a successor cannot preserve valid revision lineage."""


class CalibrationRevisionCycleError(CalibrationRevisionLineageConflictError):
    """Raised when revision ancestry contains a cycle."""
