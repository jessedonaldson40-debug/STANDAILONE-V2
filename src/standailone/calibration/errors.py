"""Calibration-specific contract violations."""

from standailone.domain.errors import DomainError


class InvalidCalibrationError(DomainError):
    """Raised when authoritative calibration invariants are violated."""
