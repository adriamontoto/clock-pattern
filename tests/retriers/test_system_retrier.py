from math import inf, nan
from re import escape

from object_mother_pattern import BooleanMother, FloatMother, IntegerMother
from pytest import mark, raises as assert_raises

from clock_pattern.deadlines import SystemDeadline
from clock_pattern.deadlines.testing import MockDeadline
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.retriers import Retrier, RetryAttempt, SystemRetrier
from clock_pattern.sleepers.testing import MockSleeper


class _FalseyMockSleeper(MockSleeper):
    def __bool__(self) -> bool:
        return False


@mark.unit_testing
def test_system_retrier_happy_path_returns_falsey_value() -> None:
    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))

    assert isinstance(retrier, Retrier)
    assert retrier.retry(operation=lambda: 0, attempts=1) == 0


@mark.unit_testing
def test_system_retrier_retries_until_operation_succeeds() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    result = SystemRetrier(sleeper=sleeper).retry(
        operation=operation,
        attempts=2,
        delay_seconds=0.25,
        retry_on=ValueError,
    )

    assert result == 'done'
    assert operation_calls == 2
    assert sleeper.sleep_calls == (0.25,)


@mark.unit_testing
def test_system_retrier_raises_last_retryable_exception_when_attempts_are_exhausted() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError(f'failure {operation_calls}')

    with assert_raises(expected_exception=ValueError, match=escape('failure 3')):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=3,
            delay_seconds=0.25,
            retry_on=ValueError,
        )

    assert operation_calls == 3
    assert sleeper.sleep_calls == (0.25, 0.25)


@mark.unit_testing
def test_system_retrier_raises_non_retryable_exception_without_retrying() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise RuntimeError('not retryable')

    with assert_raises(expected_exception=RuntimeError, match=escape('not retryable')):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=3,
            delay_seconds=1,
            retry_on=ValueError,
        )

    assert operation_calls == 1
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
def test_system_retrier_does_not_retry_control_flow_exception() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise KeyboardInterrupt

    with assert_raises(expected_exception=KeyboardInterrupt):
        SystemRetrier(sleeper=sleeper).retry(operation=operation, attempts=3, delay_seconds=1)

    assert operation_calls == 1
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
def test_system_retrier_does_not_sleep_when_delay_is_zero() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    assert SystemRetrier(sleeper=sleeper).retry(operation=operation, attempts=2, delay_seconds=0) == 'done'
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
def test_system_retrier_applies_backoff_between_attempts() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls < 3:
            raise ValueError('temporary failure')

        return 'done'

    result = SystemRetrier(sleeper=sleeper).retry(
        operation=operation,
        attempts=3,
        delay_seconds=0.25,
        backoff=2,
    )

    assert result == 'done'
    assert sleeper.sleep_calls == (0.25, 0.5)


@mark.unit_testing
def test_system_retrier_applies_full_jitter_with_current_delay_bounds() -> None:
    operation_calls = 0
    random_uniform_calls: list[tuple[float, float]] = []
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls < 3:
            raise ValueError('temporary failure')

        return 'done'

    def random_uniform(minimum: float, maximum: float) -> float:
        random_uniform_calls.append((minimum, maximum))
        return maximum / 2

    result = SystemRetrier(sleeper=sleeper, random_uniform=random_uniform).retry(
        operation=operation,
        attempts=3,
        delay_seconds=1,
        backoff=2,
        jitter=True,
    )

    assert result == 'done'
    assert random_uniform_calls == [(0.0, 1.0), (0.0, 2.0)]
    assert sleeper.sleep_calls == (0.5, 1.0)


@mark.unit_testing
def test_system_retrier_preserves_falsey_injected_sleeper() -> None:
    operation_calls = 0
    sleeper = _FalseyMockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    assert SystemRetrier(sleeper=sleeper).retry(operation=operation, attempts=2, delay_seconds=0.25) == 'done'
    assert sleeper.sleep_calls == (0.25,)


@mark.unit_testing
def test_system_retrier_attempts_invalid_type() -> None:
    attempts = IntegerMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'SystemRetrier attempts <<<{attempts}>>> must be an integer. Got <<<{type(attempts).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=attempts,
        )


@mark.unit_testing
def test_system_retrier_attempts_negative_random_value() -> None:
    attempts = IntegerMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier attempts <<<{attempts}>>> must be a positive integer.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=attempts,
        )


@mark.unit_testing
def test_system_retrier_attempts_zero_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('SystemRetrier attempts <<<0>>> must be a positive integer.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=0,
        )


@mark.unit_testing
def test_system_retrier_attempts_positive_random_value() -> None:
    attempts = IntegerMother.positive()

    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))

    assert retrier.retry(operation=lambda: 'done', attempts=attempts) == 'done'


@mark.unit_testing
def test_system_retrier_delay_seconds_invalid_type() -> None:
    delay_seconds = FloatMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'SystemRetrier delay_seconds <<<{delay_seconds}>>> must be an integer or float. Got <<<{type(delay_seconds).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            delay_seconds=delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_delay_seconds_negative_random_value() -> None:
    delay_seconds = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier delay_seconds <<<{delay_seconds}>>> must be greater than or equal to zero.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            delay_seconds=delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_delay_seconds_non_finite_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('SystemRetrier delay_seconds <<<inf>>> must be finite and representable as a float.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            delay_seconds=inf,
        )


@mark.unit_testing
def test_system_retrier_delay_seconds_positive_random_value() -> None:
    delay_seconds = FloatMother.positive()

    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))

    assert retrier.retry(operation=lambda: 'done', attempts=1, delay_seconds=delay_seconds) == 'done'


@mark.unit_testing
def test_system_retrier_backoff_invalid_type() -> None:
    backoff = FloatMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'SystemRetrier backoff <<<{backoff}>>> must be an integer or float. Got <<<{type(backoff).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            backoff=backoff,
        )


@mark.unit_testing
def test_system_retrier_backoff_negative_random_value() -> None:
    backoff = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier backoff <<<{backoff}>>> must be greater than zero.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            backoff=backoff,
        )


@mark.unit_testing
def test_system_retrier_backoff_zero_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('SystemRetrier backoff <<<0>>> must be greater than zero.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            backoff=0,
        )


@mark.unit_testing
def test_system_retrier_backoff_non_finite_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('SystemRetrier backoff <<<nan>>> must be finite and representable as a float.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            backoff=nan,
        )


@mark.unit_testing
def test_system_retrier_backoff_positive_random_value() -> None:
    backoff = FloatMother.positive()

    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))

    assert retrier.retry(operation=lambda: 'done', attempts=1, backoff=backoff) == 'done'


@mark.unit_testing
def test_system_retrier_jitter_invalid_type() -> None:
    jitter = BooleanMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'SystemRetrier jitter <<<{jitter}>>> must be a boolean. Got <<<{type(jitter).__name__}>>> type.'),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: 'done',
            attempts=1,
            jitter=jitter,
        )


@mark.unit_testing
def test_system_retrier_retry_on_tuple_value() -> None:
    result = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
        operation=lambda: 'done',
        attempts=1,
        retry_on=(ValueError, RuntimeError),
    )

    assert result == 'done'


@mark.unit_testing
def test_system_retrier_caps_backoff_at_max_delay_seconds() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=3.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (1.0, 2.0, 3.0, 3.0)


@mark.unit_testing
def test_system_retrier_caps_initial_delay_at_max_delay_seconds() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=5.0,
            max_delay_seconds=2.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (2.0, 2.0, 2.0, 2.0)


@mark.unit_testing
def test_system_retrier_max_delay_seconds_zero_value() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=0.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == ()


@mark.unit_testing
def test_system_retrier_decreases_backoff_from_capped_delay() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=4.0,
            max_delay_seconds=2.0,
            backoff=0.5,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (2.0, 1.0, 0.5, 0.25)


@mark.unit_testing
def test_system_retrier_caps_overflowing_backoff() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=3.0,
            backoff=1e308,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (1.0, 3.0, 3.0, 3.0)


@mark.unit_testing
def test_system_retrier_caps_before_jitter() -> None:
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())
    bounds: list[tuple[float, float]] = []

    def random_uniform(low: float, high: float) -> float:
        bounds.append((low, high))
        return high / 2

    def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        SystemRetrier(sleeper=sleeper, random_uniform=random_uniform).retry(
            operation=operation,
            attempts=4,
            delay_seconds=2,
            max_delay_seconds=3,
            backoff=2,
            jitter=True,
        )
    assert bounds == [(0.0, 2), (0.0, 3), (0.0, 3)]
    assert sleeper.sleep_calls == (1.0, 1.5, 1.5)


@mark.unit_testing
def test_system_retrier_max_delay_seconds_invalid_type() -> None:
    max_delay_seconds = FloatMother.invalid_type()

    def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'SystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be an integer or float. Got <<<{type(max_delay_seconds).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_max_delay_seconds_negative_random_value() -> None:
    max_delay_seconds = FloatMother.negative()

    def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be greater than or equal to zero.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_max_delay_seconds_positive_infinity_value() -> None:
    max_delay_seconds = inf

    def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_max_delay_seconds_negative_infinity_value() -> None:
    max_delay_seconds = -inf

    def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(
            f'SystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'
        ),
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_max_delay_seconds_nan_value() -> None:
    max_delay_seconds = nan

    def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'SystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
def test_system_retrier_max_delay_seconds_positive_random_value() -> None:
    max_delay_seconds = FloatMother.positive()

    def operation() -> str:
        return 'done'

    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))

    assert retrier.retry(operation=operation, attempts=1, max_delay_seconds=max_delay_seconds) == 'done'


@mark.unit_testing
def test_system_retrier_on_retry_hook_receives_each_retry_attempt() -> None:
    errors = [ValueError('first failure'), ValueError('second failure')]
    attempts_seen: list[RetryAttempt] = []

    def operation() -> str:
        if errors:
            raise errors.pop(0)

        return 'done'

    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())
    result = SystemRetrier(sleeper=sleeper).retry(
        operation=operation,
        attempts=3,
        delay_seconds=1,
        backoff=2,
        on_retry=attempts_seen.append,
    )

    assert result == 'done'
    assert [attempt.attempt_number for attempt in attempts_seen] == [1, 2]
    assert [str(attempt.error) for attempt in attempts_seen] == ['first failure', 'second failure']
    assert [attempt.sleep_seconds for attempt in attempts_seen] == [1, 2]
    assert sleeper.sleep_calls == (1, 2)


@mark.unit_testing
def test_system_retrier_on_retry_hook_is_not_called_for_final_failure() -> None:
    attempts_seen: list[RetryAttempt] = []

    def operation() -> None:
        raise ValueError('failure')

    with assert_raises(expected_exception=ValueError, match=r'failure'):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=2,
            on_retry=attempts_seen.append,
        )

    assert len(attempts_seen) == 1


@mark.unit_testing
def test_system_retrier_stops_retrying_once_deadline_expired() -> None:
    operation_calls = 0
    sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError('failure')

    with assert_raises(expected_exception=ValueError, match=r'failure'):
        SystemRetrier(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1,
            deadline=MockDeadline(seconds=1, elapsed_seconds=1),
        )

    assert operation_calls == 1
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
def test_system_retrier_caps_sleep_to_deadline_and_stops_after_it_expires() -> None:
    operation_calls = 0
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeper(monotonic_clock=monotonic_clock)
    deadline = SystemDeadline(seconds=1.5, monotonic_clock=monotonic_clock)

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError(f'failure {operation_calls}')

    with assert_raises(expected_exception=ValueError, match=r'failure 1'):
        SystemRetrier(sleeper=sleeper).retry(operation=operation, attempts=5, delay_seconds=5, deadline=deadline)

    assert operation_calls == 1
    assert sleeper.sleep_calls == (1.5,)


@mark.unit_testing
def test_system_retrier_retries_while_deadline_has_time_left() -> None:
    operation_calls = 0
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeper(monotonic_clock=monotonic_clock)

    def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1
        if operation_calls < 3:
            raise ValueError('failure')

        return 'done'

    result = SystemRetrier(sleeper=sleeper).retry(
        operation=operation,
        attempts=5,
        delay_seconds=1,
        deadline=SystemDeadline(seconds=10, monotonic_clock=monotonic_clock),
    )

    assert result == 'done'
    assert sleeper.sleep_calls == (1, 1)


@mark.unit_testing
def test_system_retrier_empty_retry_on_tuple_does_not_retry() -> None:
    operation_calls = 0

    def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError('failure')

    with assert_raises(expected_exception=ValueError, match=r'failure'):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=3,
            retry_on=(),
        )

    assert operation_calls == 1


@mark.unit_testing
def test_system_retrier_retry_on_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'SystemRetrier retry_on <<<ValueError>>> must be an exception type or a tuple of exception types.',
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: None,
            attempts=1,
            retry_on='ValueError',  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
def test_system_retrier_retry_on_tuple_with_non_exception_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=escape("SystemRetrier retry_on <<<(<class 'ValueError'>, <class 'int'>)>>> must be an exception type or a tuple of exception types."),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: None,
            attempts=1,
            retry_on=(ValueError, int),  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
def test_system_retrier_retry_on_base_exception_subclass() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=escape("SystemRetrier retry_on <<<<class 'KeyboardInterrupt'>>>> must be an exception type or a tuple of exception types."),  # noqa: E501
    ):  # fmt: skip
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: None,
            attempts=1,
            retry_on=KeyboardInterrupt,  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
def test_system_retrier_on_retry_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'SystemRetrier on_retry <<<1>>> must be callable or None. Got <<<int>>> type.',
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: None,
            attempts=1,
            on_retry=1,  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
def test_system_retrier_deadline_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'SystemRetrier deadline <<<1.5>>> must be a Deadline, a DeadlineAsync or None. Got <<<float>>> type.',
    ):
        SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock())).retry(
            operation=lambda: None,
            attempts=1,
            deadline=1.5,  # type: ignore[ty:invalid-argument-type]
        )
