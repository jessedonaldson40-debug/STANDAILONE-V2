"""Errors raised by calibration revision-history repository contracts."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationRevisionHistoryRepositoryError(InvalidCalibrationError):
    """Base error for calibration revision-history repository failures."""


class InvalidCalibrationRevisionHistoryRepositoryError(CalibrationRevisionHistoryRepositoryError):
    """Raised when a repository operation receives a malformed input."""


class CalibrationRevisionHistoryNotFoundError(CalibrationRevisionHistoryRepositoryError):
    """Raised when an operation requires a history that is absent."""


class DuplicateCalibrationRevisionHistoryError(CalibrationRevisionHistoryRepositoryError):
    """Raised when a history already exists for a calibration in this repository."""


class StaleCalibrationRevisionHistoryVersionError(CalibrationRevisionHistoryRepositoryError):
    """Raised when a conditional update uses an obsolete repository version."""


class CalibrationRevisionHistoryReconstructionError(CalibrationRevisionHistoryRepositoryError):
    """Raised when retained facts cannot reconstruct a valid DOMAIN-0011 history."""


class UnsupportedCalibrationRevisionHistoryEvidenceError(
    CalibrationRevisionHistoryReconstructionError
):
    """Raised when retained evidence cannot be interpreted by supported contracts."""


class CalibrationRevisionHistoryPersistenceUnavailableError(
    CalibrationRevisionHistoryRepositoryError
):
    """Reserved for repository adapters whose persistence is unavailable."""


class IndeterminateCalibrationRevisionHistoryCommitError(CalibrationRevisionHistoryRepositoryError):
    """Reserved for adapters unable to determine whether a commit succeeded."""
