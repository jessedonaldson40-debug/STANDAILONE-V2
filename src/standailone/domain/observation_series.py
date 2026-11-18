"""Governed temporal observation-series contracts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from standailone.domain.errors import InvalidObservationSequenceError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.signals import SignalDefinition, SignalObservation


def _require_timezone_aware(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise InvalidObservationSequenceError(f"{field_name} must be a datetime.")

    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidObservationSequenceError(f"{field_name} must be timezone-aware.")


@dataclass(frozen=True, slots=True)
class ClockDomain:
    """Immutable identity for a timing domain."""

    clock_id: EngineeringIdentifier
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.clock_id, EngineeringIdentifier):
            raise InvalidObservationSequenceError("clock_id must be an EngineeringIdentifier.")

        if self.description is not None:
            if not isinstance(self.description, str) or not self.description.strip():
                raise InvalidObservationSequenceError(
                    "Clock-domain description must be nonempty when provided."
                )

            if self.description != self.description.strip():
                raise InvalidObservationSequenceError("Clock-domain description must be trimmed.")


@dataclass(frozen=True, slots=True)
class SequencedObservation:
    """Immutable sequence position associated with one signal observation."""

    sequence_index: int
    observation: SignalObservation

    def __post_init__(self) -> None:
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int):
            raise InvalidObservationSequenceError("sequence_index must be a nonnegative integer.")

        if self.sequence_index < 0:
            raise InvalidObservationSequenceError("sequence_index must be a nonnegative integer.")

        if not isinstance(self.observation, SignalObservation):
            raise InvalidObservationSequenceError("observation must be a SignalObservation.")


@dataclass(frozen=True, slots=True)
class ObservationSequence:
    """Immutable homogeneous sequence of governed signal observations."""

    sequence_id: EngineeringIdentifier
    signal: SignalDefinition
    clock_domain: ClockDomain
    observations: tuple[SequencedObservation, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.sequence_id, EngineeringIdentifier):
            raise InvalidObservationSequenceError("sequence_id must be an EngineeringIdentifier.")

        if not isinstance(self.signal, SignalDefinition):
            raise InvalidObservationSequenceError("signal must be a SignalDefinition.")

        if not isinstance(self.clock_domain, ClockDomain):
            raise InvalidObservationSequenceError("clock_domain must be a ClockDomain.")

        if not isinstance(self.observations, tuple):
            raise InvalidObservationSequenceError(
                "observations must be provided as an immutable tuple."
            )

        previous_index: int | None = None

        for sequenced in self.observations:
            if not isinstance(sequenced, SequencedObservation):
                raise InvalidObservationSequenceError(
                    "Every sequence member must be a SequencedObservation."
                )

            if previous_index is not None and sequenced.sequence_index <= previous_index:
                raise InvalidObservationSequenceError(
                    "Sequence indices must be strictly increasing."
                )

            observation_signal = sequenced.observation.signal

            if observation_signal.signal_id != self.signal.signal_id:
                raise InvalidObservationSequenceError(
                    "All observations must reference the sequence signal identity."
                )

            if observation_signal.quantity_id != self.signal.quantity_id:
                raise InvalidObservationSequenceError(
                    "All observations must reference the sequence quantity identity."
                )

            previous_index = sequenced.sequence_index

    def __len__(self) -> int:
        return len(self.observations)


@dataclass(frozen=True, slots=True)
class StalenessPolicy:
    """Policy defining the maximum permitted observation age."""

    maximum_age: timedelta

    def __post_init__(self) -> None:
        if not isinstance(self.maximum_age, timedelta):
            raise InvalidObservationSequenceError("maximum_age must be a datetime.timedelta.")

        if self.maximum_age < timedelta(0):
            raise InvalidObservationSequenceError("maximum_age cannot be negative.")


def evaluate_staleness(
    observation: SignalObservation,
    reference_time: datetime,
    policy: StalenessPolicy,
) -> bool | None:
    """Evaluate timestamp staleness without modifying the source observation."""

    if not isinstance(observation, SignalObservation):
        raise InvalidObservationSequenceError("observation must be a SignalObservation.")

    if not isinstance(policy, StalenessPolicy):
        raise InvalidObservationSequenceError("policy must be a StalenessPolicy.")

    _require_timezone_aware(reference_time, "reference_time")

    observed_at = observation.result.observed_at

    if observed_at is None:
        return None

    if reference_time < observed_at:
        raise InvalidObservationSequenceError(
            "reference_time cannot precede the observation timestamp."
        )

    return reference_time - observed_at > policy.maximum_age
