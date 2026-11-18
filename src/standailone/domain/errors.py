"""Domain-specific exceptions for StandAIlone engineering contracts."""


class DomainError(Exception):
    """Base exception for violations of StandAIlone domain contracts."""


class InvalidIdentifierError(DomainError):
    """Raised when an engineering identifier violates its invariants."""


class InvalidDimensionError(DomainError):
    """Raised when a physical dimension is invalid."""


class DimensionMismatchError(DomainError):
    """Raised when operations use incompatible physical dimensions."""


class InvalidUnitError(DomainError):
    """Raised when a unit definition violates its invariants."""


class UnitConversionError(DomainError):
    """Raised when a requested unit conversion is not permitted."""


class AmbiguousUnitError(DomainError):
    """Raised when a unit alias cannot be resolved unambiguously."""


class InvalidQuantityError(DomainError):
    """Raised when a quantity value violates its invariants."""


class InvalidEvidenceError(DomainError):
    """Raised when evidence metadata violates its invariants."""


class InvalidConfidenceError(DomainError):
    """Raised when confidence metadata violates its invariants."""


class InvalidUncertaintyError(DomainError):
    """Raised when uncertainty metadata violates its invariants."""


class InvalidResultStateError(DomainError):
    """Raised when an engineering result contains an invalid state combination."""


class InvalidSignalError(DomainError):
    """Raised when a signal definition or registration violates invariants."""


class InvalidSignalObservationError(DomainError):
    """Raised when a signal-result association violates invariants."""


class InvalidObservationSequenceError(DomainError):
    """Raised when governed observation-series invariants are violated."""
