from pytest import mark

from clock_pattern.deadlines.testing import MockDeadline
from clock_pattern.retriers.retry_policy import RetryPolicy


def _policy(**overrides: object) -> RetryPolicy:
    arguments: dict[str, object] = {
        'title': 'TestPolicy',
        'attempts': 3,
        'delay_seconds': 1.0,
        'max_delay_seconds': None,
        'backoff': 1.0,
        'jitter': False,
        'retry_on': Exception,
        'on_retry': None,
        'deadline': None,
    }
    arguments.update(overrides)
    return RetryPolicy(**arguments)  # type: ignore[ty:invalid-argument-type]


@mark.unit_testing
def test_retry_policy_normalizes_single_exception_type_to_tuple() -> None:
    assert _policy(retry_on=ValueError).retry_on == (ValueError,)
    assert _policy(retry_on=(ValueError, KeyError)).retry_on == (ValueError, KeyError)


@mark.unit_testing
def test_retry_policy_next_sleep_seconds_applies_backoff_and_cap() -> None:
    policy = _policy(delay_seconds=1.0, backoff=2.0, max_delay_seconds=3.0)

    assert [policy.next_sleep_seconds() for _ in range(4)] == [1.0, 2.0, 3.0, 3.0]


@mark.unit_testing
def test_retry_policy_next_sleep_seconds_uses_full_jitter() -> None:
    calls: list[tuple[float, float]] = []

    def random_uniform(low: float, high: float) -> float:
        calls.append((low, high))
        return high / 4

    policy = _policy(delay_seconds=2.0, backoff=2.0, jitter=True, random_uniform=random_uniform)

    assert [policy.next_sleep_seconds() for _ in range(2)] == [0.5, 1.0]
    assert calls == [(0.0, 2.0), (0.0, 4.0)]


@mark.unit_testing
def test_retry_policy_next_sleep_seconds_is_capped_to_deadline_remaining_seconds() -> None:
    policy = _policy(delay_seconds=5.0, deadline=MockDeadline(seconds=2, elapsed_seconds=0.5))

    assert policy.next_sleep_seconds() == 1.5


@mark.unit_testing
def test_retry_policy_should_retry_while_attempts_remain() -> None:
    policy = _policy(attempts=2)

    assert policy.should_retry(attempt_number=1) is True
    assert policy.should_retry(attempt_number=2) is False


@mark.unit_testing
def test_retry_policy_should_not_retry_after_deadline_expired() -> None:
    deadline = MockDeadline(seconds=1)
    policy = _policy(attempts=5, deadline=deadline)

    assert policy.deadline_expired is False
    assert policy.should_retry(attempt_number=1) is True

    deadline.advance(seconds=1)

    assert policy.deadline_expired is True
    assert policy.should_retry(attempt_number=1) is False
