"""Errors raised by governed calibration authority contracts."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationAuthorityError(InvalidCalibrationError):
    """Base error for governed calibration-authority contract violations."""


class InvalidCalibrationAuthorityError(CalibrationAuthorityError):
    """Raised when a calibration authority contract is malformed or semantically invalid."""


class CalibrationAuthorityConflictError(CalibrationAuthorityError):
    """Raised when valid authority data conflicts with its governed context."""
