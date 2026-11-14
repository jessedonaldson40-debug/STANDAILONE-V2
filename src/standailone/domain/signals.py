"""Canonical transport-independent signal definitions and observations."""

from __future__ import annotations

from dataclasses import dataclass

from standailone.domain.errors import (
    InvalidSignalError,
    InvalidSignalObservationError,
)
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.results import EngineeringResult


@dataclass(frozen=True, slots=True)
class SignalDefinition:
    """Immutable identity for a concrete engineering observation channel."""

    signal_id: EngineeringIdentifier
    quantity_id: EngineeringIdentifier
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.signal_id, EngineeringIdentifier):
            raise InvalidSignalError("signal_id must be an EngineeringIdentifier.")
        if not isinstance(self.quantity_id, EngineeringIdentifier):
            raise InvalidSignalError("quantity_id must be an EngineeringIdentifier.")
        if self.signal_id == self.quantity_id:
            raise InvalidSignalError(
                "Signal identity must be distinct from quantity identity."
            )

        if self.description is not None:
            if not isinstance(self.description, str) or not self.description.strip():
                raise InvalidSignalError("Signal description must be nonempty when provided.")
            if self.description != self.description.strip():
                raise InvalidSignalError("Signal description must be trimmed.")


@dataclass(frozen=True, slots=True)
class SignalObservation:
    """Validated association between a signal and an engineering result."""

    signal: SignalDefinition
    result: EngineeringResult

    def __post_init__(self) -> None:
        if not isinstance(self.signal, SignalDefinition):
            raise InvalidSignalObservationError("signal must be a SignalDefinition.")
        if not isinstance(self.result, EngineeringResult):
            raise InvalidSignalObservationError("result must be an EngineeringResult.")
        if self.signal.quantity_id != self.result.quantity_id:
            raise InvalidSignalObservationError(
                "Signal and result quantity identities must match exactly."
            )
