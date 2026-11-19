"""Errors raised by governed calibration rule contracts and evaluation."""

from standailone.domain.errors import DomainError


class CalibrationRuleError(DomainError):
    """Base error for calibration-rule contract and evaluation failures."""


class InvalidCalibrationRuleError(CalibrationRuleError):
    """Raised when a rule or rule set is malformed."""


class CalibrationRuleEvaluationError(CalibrationRuleError):
    """Raised when a rule evaluation request cannot be evaluated correctly."""
