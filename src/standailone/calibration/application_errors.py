"""Errors raised by controlled calibration application contracts."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationApplicationError(InvalidCalibrationError):
    """Base error for controlled calibration-application failures."""


class InvalidCalibrationApplicationError(CalibrationApplicationError):
    """Raised when a calibration application contract is malformed."""


class CalibrationApplicationConflictError(CalibrationApplicationError):
    """Raised when governed artifacts cannot form the requested transition."""
