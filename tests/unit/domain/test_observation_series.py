from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from standailone.domain.errors import InvalidObservationSequenceError
from standailone.domain.observation_series import (
    ClockDomain,
    ObservationSequence,
    SequencedObservation,
    StalenessPolicy,
    evaluate_staleness,
)
from standailone.domain.primitives import (
    PRESSURE,
    EngineeringIdentifier,
    ProvenanceKind,
    ValidityState,
)
from standailone.domain.quantities import QuantityValue
from standailone.domain.results import EngineeringResult
from standailone.domain.signals import SignalDefinition, SignalObservation
from standailone.domain.units import UnitDefinition

PRESSURE_QUANTITY_ID = EngineeringIdentifier("quantity", "manifold_pressure")
SIGNAL_ID = EngineeringIdentifier("signal", "map_sensor")
OTHER_SIGNAL_ID = EngineeringIdentifier("signal", "baro_sensor")
SEQUENCE_ID = EngineeringIdentifier("sequence", "map_log")
CLOCK_ID = EngineeringIdentifier("clock", "acquisition_clock")

KPA = UnitDefinition(
    unit_id=EngineeringIdentifier("unit", "kPa"),
    symbol="kPa",
    dimension=PRESSURE,
    scale_to_canonical=Decimal("1000"),
)


def make_signal(
    signal_id: EngineeringIdentifier = SIGNAL_ID,
) -> SignalDefinition:
    return SignalDefinition(
        signal_id=signal_id,
        quantity_id=PRESSURE_QUANTITY_ID,
    )


def make_observation(
    *,
    signal: SignalDefinition | None = None,
    result_number: int = 1,
    observed_at: datetime | None = None,
) -> SignalObservation:
    selected_signal = signal or make_signal()

    result = EngineeringResult(
        result_id=EngineeringIdentifier("result", f"result-{result_number}"),
        quantity_id=selected_signal.quantity_id,
        provenance=ProvenanceKind.MEASURED,
        validity=ValidityState.VALID,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        observed_at=observed_at,
        value=QuantityValue(
            magnitude=Decimal("100"),
            unit=KPA,
        ),
    )

    return SignalObservation(
        signal=selected_signal,
        result=result,
    )


def make_clock() -> ClockDomain:
    return ClockDomain(clock_id=CLOCK_ID)


def test_clock_domain_is_immutable() -> None:
    clock = make_clock()

    with pytest.raises(FrozenInstanceError):
        clock.clock_id = EngineeringIdentifier("clock", "other")


def test_clock_domain_rejects_blank_description() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ClockDomain(clock_id=CLOCK_ID, description="   ")


def test_clock_domain_rejects_untrimmed_description() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ClockDomain(clock_id=CLOCK_ID, description=" acquisition ")


@pytest.mark.parametrize("index", [-1, True, 1.5, "1"])
def test_sequenced_observation_rejects_invalid_index(index: object) -> None:
    with pytest.raises(InvalidObservationSequenceError):
        SequencedObservation(
            sequence_index=index,  # type: ignore[arg-type]
            observation=make_observation(),
        )


def test_observation_sequence_allows_empty_sequence() -> None:
    sequence = ObservationSequence(
        sequence_id=SEQUENCE_ID,
        signal=make_signal(),
        clock_domain=make_clock(),
    )

    assert sequence.observations == ()
    assert len(sequence) == 0


def test_observation_sequence_is_immutable() -> None:
    sequence = ObservationSequence(
        sequence_id=SEQUENCE_ID,
        signal=make_signal(),
        clock_domain=make_clock(),
    )

    with pytest.raises(FrozenInstanceError):
        sequence.observations = ()


def test_sequence_preserves_supplied_observations() -> None:
    signal = make_signal()
    first = make_observation(
        signal=signal,
        result_number=1,
        observed_at=datetime(2026, 1, 1, 12, 0, 2, tzinfo=UTC),
    )
    second = make_observation(
        signal=signal,
        result_number=2,
        observed_at=datetime(2026, 1, 1, 12, 0, 1, tzinfo=UTC),
    )

    sequence = ObservationSequence(
        sequence_id=SEQUENCE_ID,
        signal=signal,
        clock_domain=make_clock(),
        observations=(
            SequencedObservation(10, first),
            SequencedObservation(20, second),
        ),
    )

    assert sequence.observations[0].observation is first
    assert sequence.observations[1].observation is second


def test_sequence_allows_equal_timestamps() -> None:
    signal = make_signal()
    timestamp = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    first = make_observation(
        signal=signal,
        result_number=1,
        observed_at=timestamp,
    )
    second = make_observation(
        signal=signal,
        result_number=2,
        observed_at=timestamp,
    )

    sequence = ObservationSequence(
        sequence_id=SEQUENCE_ID,
        signal=signal,
        clock_domain=make_clock(),
        observations=(
            SequencedObservation(0, first),
            SequencedObservation(1, second),
        ),
    )

    assert len(sequence) == 2
    assert sequence.observations[0].observation.result.observed_at == timestamp
    assert sequence.observations[1].observation.result.observed_at == timestamp


def test_sequence_rejects_duplicate_sequence_indices() -> None:
    signal = make_signal()

    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=signal,
            clock_domain=make_clock(),
            observations=(
                SequencedObservation(1, make_observation(signal=signal, result_number=1)),
                SequencedObservation(1, make_observation(signal=signal, result_number=2)),
            ),
        )


def test_sequence_rejects_decreasing_sequence_indices() -> None:
    signal = make_signal()

    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=signal,
            clock_domain=make_clock(),
            observations=(
                SequencedObservation(2, make_observation(signal=signal, result_number=1)),
                SequencedObservation(1, make_observation(signal=signal, result_number=2)),
            ),
        )


def test_sequence_rejects_different_signal_identity() -> None:
    declared_signal = make_signal()
    other_signal = make_signal(OTHER_SIGNAL_ID)

    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=declared_signal,
            clock_domain=make_clock(),
            observations=(
                SequencedObservation(
                    0,
                    make_observation(signal=other_signal),
                ),
            ),
        )


def test_timestamp_order_does_not_override_sequence_order() -> None:
    signal = make_signal()

    later_timestamp = make_observation(
        signal=signal,
        result_number=1,
        observed_at=datetime(2026, 1, 1, 12, 0, 10, tzinfo=UTC),
    )
    earlier_timestamp = make_observation(
        signal=signal,
        result_number=2,
        observed_at=datetime(2026, 1, 1, 12, 0, 5, tzinfo=UTC),
    )

    sequence = ObservationSequence(
        sequence_id=SEQUENCE_ID,
        signal=signal,
        clock_domain=make_clock(),
        observations=(
            SequencedObservation(0, later_timestamp),
            SequencedObservation(1, earlier_timestamp),
        ),
    )

    assert sequence.observations[0].observation is later_timestamp
    assert sequence.observations[1].observation is earlier_timestamp


def test_staleness_policy_rejects_negative_age() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        StalenessPolicy(maximum_age=timedelta(seconds=-1))


def test_staleness_policy_allows_zero_age() -> None:
    policy = StalenessPolicy(maximum_age=timedelta(0))

    assert policy.maximum_age == timedelta(0)


def test_staleness_returns_none_without_observation_timestamp() -> None:
    observation = make_observation(observed_at=None)
    policy = StalenessPolicy(maximum_age=timedelta(seconds=1))

    result = evaluate_staleness(
        observation,
        datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        policy,
    )

    assert result is None


def test_staleness_detects_observation_older_than_threshold() -> None:
    observation = make_observation(
        observed_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    policy = StalenessPolicy(maximum_age=timedelta(seconds=5))

    assert (
        evaluate_staleness(
            observation,
            datetime(2026, 1, 1, 12, 0, 6, tzinfo=UTC),
            policy,
        )
        is True
    )


def test_staleness_boundary_is_not_stale() -> None:
    observation = make_observation(
        observed_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    policy = StalenessPolicy(maximum_age=timedelta(seconds=5))

    assert (
        evaluate_staleness(
            observation,
            datetime(2026, 1, 1, 12, 0, 5, tzinfo=UTC),
            policy,
        )
        is False
    )


def test_staleness_rejects_naive_reference_time() -> None:
    observation = make_observation(
        observed_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    policy = StalenessPolicy(maximum_age=timedelta(seconds=5))

    with pytest.raises(InvalidObservationSequenceError):
        evaluate_staleness(
            observation,
            datetime(2026, 1, 1, 12, 0),
            policy,
        )


def test_staleness_does_not_mutate_result_validity() -> None:
    observation = make_observation(
        observed_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    policy = StalenessPolicy(maximum_age=timedelta(seconds=1))

    original_validity = observation.result.validity

    assert (
        evaluate_staleness(
            observation,
            datetime(2026, 1, 1, 12, 0, 10, tzinfo=UTC),
            policy,
        )
        is True
    )

    assert observation.result.validity is original_validity


def test_clock_domain_rejects_invalid_clock_identity_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ClockDomain(clock_id="clock-id")  # type: ignore[arg-type]


def test_sequenced_observation_rejects_invalid_observation_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        SequencedObservation(
            sequence_index=0,
            observation="observation",  # type: ignore[arg-type]
        )


def test_observation_sequence_requires_tuple_storage() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=make_signal(),
            clock_domain=make_clock(),
            observations=[],  # type: ignore[arg-type]
        )


def test_observation_sequence_rejects_invalid_sequence_identity() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id="sequence-id",  # type: ignore[arg-type]
            signal=make_signal(),
            clock_domain=make_clock(),
        )


def test_observation_sequence_rejects_invalid_signal_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal="signal",  # type: ignore[arg-type]
            clock_domain=make_clock(),
        )


def test_observation_sequence_rejects_invalid_clock_domain_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=make_signal(),
            clock_domain="clock",  # type: ignore[arg-type]
        )


def test_observation_sequence_rejects_invalid_member_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        ObservationSequence(
            sequence_id=SEQUENCE_ID,
            signal=make_signal(),
            clock_domain=make_clock(),
            observations=("observation",),  # type: ignore[arg-type]
        )


def test_evaluate_staleness_rejects_invalid_policy_type() -> None:
    with pytest.raises(InvalidObservationSequenceError):
        evaluate_staleness(
            make_observation(),
            datetime(2026, 1, 1, tzinfo=UTC),
            timedelta(seconds=1),  # type: ignore[arg-type]
        )


def test_future_observation_rejects_staleness_evaluation() -> None:
    observation = make_observation(
        observed_at=datetime(2026, 1, 1, 12, 0, 10, tzinfo=UTC),
    )
    policy = StalenessPolicy(maximum_age=timedelta(seconds=5))

    with pytest.raises(InvalidObservationSequenceError):
        evaluate_staleness(
            observation,
            datetime(2026, 1, 1, 12, 0, 5, tzinfo=UTC),
            policy,
        )


def test_domain_package_exposes_domain0005_public_contracts() -> None:
    from standailone.domain import (
        ClockDomain as PublicClockDomain,
    )
    from standailone.domain import (
        InvalidObservationSequenceError as PublicSequenceError,
    )
    from standailone.domain import (
        ObservationSequence as PublicObservationSequence,
    )
    from standailone.domain import (
        SequencedObservation as PublicSequencedObservation,
    )
    from standailone.domain import (
        StalenessPolicy as PublicStalenessPolicy,
    )
    from standailone.domain import (
        evaluate_staleness as public_evaluate_staleness,
    )

    assert PublicClockDomain is ClockDomain
    assert PublicSequenceError is InvalidObservationSequenceError
    assert PublicObservationSequence is ObservationSequence
    assert PublicSequencedObservation is SequencedObservation
    assert PublicStalenessPolicy is StalenessPolicy
    assert public_evaluate_staleness is evaluate_staleness
