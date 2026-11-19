"""Errors raised by governed calibration proposals."""

from standailone.calibration.errors import InvalidCalibrationError


class CalibrationProposalError(InvalidCalibrationError):
    """Base error for governed calibration-proposal contract violations."""


class InvalidCalibrationProposalError(CalibrationProposalError):
    """Raised when a calibration proposal is malformed or semantically invalid."""


class CalibrationProposalConflictError(CalibrationProposalError):
    """Raised when a valid proposal does not match its claimed base revision."""
