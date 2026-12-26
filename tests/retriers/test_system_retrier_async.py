from asyncio import CancelledError
from math import inf, nan
from re import escape

from object_mother_pattern import BooleanMother, FloatMother, IntegerMother
from pytest import mark, raises as assert_raises

from clock_pattern.deadlines import SystemDeadlineAsync
from clock_pattern.deadlines.testing import MockDeadlineAsync
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.retriers import RetrierAsync, RetryAttempt, SystemRetrierAsync
from clock_pattern.sleepers.testing import MockSleeperAsync


class _FalseyMockSleeperAsync(MockSleeperAsync):
    def __bool__(self) -> bool:
        return False


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_happy_path_returns_falsey_value() -> None:
    async def operation() -> int:
        return 0

    retrier = SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock()))

    assert isinstance(retrier, RetrierAsync)
    assert await retrier.retry(operation=operation, attempts=1) == 0


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_retries_until_operation_succeeds() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    result = await SystemRetrierAsync(sleeper=sleeper).retry(
        operation=operation,
        attempts=2,
        delay_seconds=0.25,
        retry_on=ValueError,
    )

    assert result == 'done'
    assert operation_calls == 2
    assert sleeper.sleep_calls == (0.25,)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_raises_last_retryable_exception_when_attempts_are_exhausted() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError(f'failure {operation_calls}')

    with assert_raises(expected_exception=ValueError, match=escape('failure 3')):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=3,
            delay_seconds=0.25,
            retry_on=ValueError,
        )

    assert operation_calls == 3
    assert sleeper.sleep_calls == (0.25, 0.25)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_raises_non_retryable_exception_without_retrying() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise RuntimeError('not retryable')

    with assert_raises(expected_exception=RuntimeError, match=escape('not retryable')):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=3,
            delay_seconds=1,
            retry_on=ValueError,
        )

    assert operation_calls == 1
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_does_not_retry_cancellation() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise CancelledError

    with assert_raises(expected_exception=CancelledError):
        await SystemRetrierAsync(sleeper=sleeper).retry(operation=operation, attempts=3, delay_seconds=1)

    assert operation_calls == 1
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_does_not_sleep_when_delay_is_zero() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    result = await SystemRetrierAsync(sleeper=sleeper).retry(operation=operation, attempts=2, delay_seconds=0)

    assert result == 'done'
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_applies_backoff_between_attempts() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls < 3:
            raise ValueError('temporary failure')

        return 'done'

    result = await SystemRetrierAsync(sleeper=sleeper).retry(
        operation=operation,
        attempts=3,
        delay_seconds=0.25,
        backoff=2,
    )

    assert result == 'done'
    assert sleeper.sleep_calls == (0.25, 0.5)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_applies_full_jitter_with_current_delay_bounds() -> None:
    operation_calls = 0
    random_uniform_calls: list[tuple[float, float]] = []
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls < 3:
            raise ValueError('temporary failure')

        return 'done'

    def random_uniform(minimum: float, maximum: float) -> float:
        random_uniform_calls.append((minimum, maximum))
        return maximum / 2

    result = await SystemRetrierAsync(sleeper=sleeper, random_uniform=random_uniform).retry(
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
@mark.asyncio
async def test_system_retrier_async_preserves_falsey_injected_sleeper() -> None:
    operation_calls = 0
    sleeper = _FalseyMockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1

        if operation_calls == 1:
            raise ValueError('temporary failure')

        return 'done'

    result = await SystemRetrierAsync(sleeper=sleeper).retry(operation=operation, attempts=2, delay_seconds=0.25)

    assert result == 'done'
    assert sleeper.sleep_calls == (0.25,)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_attempts_invalid_type() -> None:
    attempts = IntegerMother.invalid_type()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'AsyncSystemRetrier attempts <<<{attempts}>>> must be an integer. Got <<<{type(attempts).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=attempts,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_attempts_negative_random_value() -> None:
    attempts = IntegerMother.negative()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier attempts <<<{attempts}>>> must be a positive integer.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=attempts,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_attempts_zero_value() -> None:
    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape('AsyncSystemRetrier attempts <<<0>>> must be a positive integer.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=0,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_attempts_positive_random_value() -> None:
    attempts = IntegerMother.positive()

    async def operation() -> str:
        return 'done'

    retrier = SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock()))

    assert await retrier.retry(operation=operation, attempts=attempts) == 'done'


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_delay_seconds_invalid_type() -> None:
    delay_seconds = FloatMother.invalid_type()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'AsyncSystemRetrier delay_seconds <<<{delay_seconds}>>> must be an integer or float. Got <<<{type(delay_seconds).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            delay_seconds=delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_delay_seconds_negative_random_value() -> None:
    delay_seconds = FloatMother.negative()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier delay_seconds <<<{delay_seconds}>>> must be greater than or equal to zero.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            delay_seconds=delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_delay_seconds_non_finite_value() -> None:
    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape('AsyncSystemRetrier delay_seconds <<<inf>>> must be finite and representable as a float.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            delay_seconds=inf,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_delay_seconds_positive_random_value() -> None:
    delay_seconds = FloatMother.positive()

    async def operation() -> str:
        return 'done'

    retrier = SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock()))

    assert await retrier.retry(operation=operation, attempts=1, delay_seconds=delay_seconds) == 'done'


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_backoff_invalid_type() -> None:
    backoff = FloatMother.invalid_type()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'AsyncSystemRetrier backoff <<<{backoff}>>> must be an integer or float. Got <<<{type(backoff).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            backoff=backoff,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_backoff_negative_random_value() -> None:
    backoff = FloatMother.negative()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier backoff <<<{backoff}>>> must be greater than zero.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            backoff=backoff,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_backoff_zero_value() -> None:
    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape('AsyncSystemRetrier backoff <<<0>>> must be greater than zero.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            backoff=0,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_backoff_non_finite_value() -> None:
    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=ValueError,
        match=escape('AsyncSystemRetrier backoff <<<nan>>> must be finite and representable as a float.'),
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            backoff=nan,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_backoff_positive_random_value() -> None:
    backoff = FloatMother.positive()

    async def operation() -> str:
        return 'done'

    retrier = SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock()))

    assert await retrier.retry(operation=operation, attempts=1, backoff=backoff) == 'done'


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_jitter_invalid_type() -> None:
    jitter = BooleanMother.invalid_type()

    async def operation() -> str:
        return 'done'

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'AsyncSystemRetrier jitter <<<{jitter}>>> must be a boolean. Got <<<{type(jitter).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            jitter=jitter,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_retry_on_tuple_value() -> None:
    async def operation() -> str:
        return 'done'

    result = await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
        operation=operation,
        attempts=1,
        retry_on=(ValueError, RuntimeError),
    )

    assert result == 'done'


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_caps_backoff_at_max_delay_seconds() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=3.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (1.0, 2.0, 3.0, 3.0)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_caps_initial_delay_at_max_delay_seconds() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=5.0,
            max_delay_seconds=2.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (2.0, 2.0, 2.0, 2.0)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_zero_value() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=0.0,
            backoff=2.0,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == ()


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_decreases_backoff_from_capped_delay() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=4.0,
            max_delay_seconds=2.0,
            backoff=0.5,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (2.0, 1.0, 0.5, 0.25)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_caps_overflowing_backoff() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1.0,
            max_delay_seconds=3.0,
            backoff=1e308,
            retry_on=ConnectionError,
        )

    assert sleeper.sleep_calls == (1.0, 3.0, 3.0, 3.0)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_caps_before_jitter() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())
    bounds: list[tuple[float, float]] = []

    def random_uniform(low: float, high: float) -> float:
        bounds.append((low, high))
        return high / 2

    async def operation() -> None:
        raise ConnectionError('offline')

    with assert_raises(
        expected_exception=ConnectionError,
        match='^offline$',
    ):
        await SystemRetrierAsync(sleeper=sleeper, random_uniform=random_uniform).retry(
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
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_invalid_type() -> None:
    max_delay_seconds = FloatMother.invalid_type()

    async def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'AsyncSystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be an integer or float. Got <<<{type(max_delay_seconds).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_negative_random_value() -> None:
    max_delay_seconds = FloatMother.negative()

    async def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be greater than or equal to zero.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_positive_infinity_value() -> None:
    max_delay_seconds = inf

    async def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_negative_infinity_value() -> None:
    max_delay_seconds = -inf

    async def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'),    # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_nan_value() -> None:
    max_delay_seconds = nan

    async def operation() -> None:
        raise AssertionError('operation must not run')

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'AsyncSystemRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be finite and representable as a float.'),  # noqa: E501
    ):  # fmt: skip
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_max_delay_seconds_positive_random_value() -> None:
    max_delay_seconds = FloatMother.positive()

    async def operation() -> str:
        return 'done'

    retrier = SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock()))

    assert await retrier.retry(operation=operation, attempts=1, max_delay_seconds=max_delay_seconds) == 'done'


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_on_retry_hook_receives_each_retry_attempt() -> None:
    errors = [ValueError('first failure'), ValueError('second failure')]
    attempts_seen: list[RetryAttempt] = []

    async def operation() -> str:
        if errors:
            raise errors.pop(0)

        return 'done'

    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())
    result = await SystemRetrierAsync(sleeper=sleeper).retry(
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


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_awaits_async_on_retry_hook() -> None:
    events: list[str] = []
    operation_calls = 0

    async def operation() -> str:
        nonlocal operation_calls
        operation_calls += 1
        if operation_calls == 1:
            raise ValueError('failure')

        return 'done'

    async def on_retry(attempt: RetryAttempt) -> None:
        events.append(f'retry {attempt.attempt_number}')

    result = await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
        operation=operation,
        attempts=2,
        on_retry=on_retry,
    )

    assert result == 'done'
    assert events == ['retry 1']


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_stops_retrying_once_deadline_expired() -> None:
    operation_calls = 0
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    async def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError('failure')

    with assert_raises(expected_exception=ValueError, match=r'failure'):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=1,
            deadline=MockDeadlineAsync(seconds=1, elapsed_seconds=1),
        )

    assert operation_calls == 1
    assert sleeper.sleep_calls == ()


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_caps_sleep_to_deadline_and_stops_after_it_expires() -> None:
    operation_calls = 0
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)
    deadline = SystemDeadlineAsync(seconds=1.5, monotonic_clock=monotonic_clock)

    async def operation() -> None:
        nonlocal operation_calls
        operation_calls += 1
        raise ValueError(f'failure {operation_calls}')

    with assert_raises(expected_exception=ValueError, match=r'failure 1'):
        await SystemRetrierAsync(sleeper=sleeper).retry(
            operation=operation,
            attempts=5,
            delay_seconds=5,
            deadline=deadline,
        )

    assert operation_calls == 1
    assert sleeper.sleep_calls == (1.5,)


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_retry_on_invalid_type() -> None:
    async def operation() -> None:
        return None

    with assert_raises(
        expected_exception=TypeError,
        match=r'AsyncSystemRetrier retry_on <<<ValueError>>> must be an exception type or a tuple of exception types.',
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            retry_on='ValueError',  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_on_retry_invalid_type() -> None:
    async def operation() -> None:
        return None

    with assert_raises(
        expected_exception=TypeError,
        match=r'AsyncSystemRetrier on_retry <<<1>>> must be callable or None. Got <<<int>>> type.',
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            on_retry=1,  # type: ignore[ty:invalid-argument-type]
        )


@mark.unit_testing
@mark.asyncio
async def test_system_retrier_async_deadline_invalid_type() -> None:
    async def operation() -> None:
        return None

    with assert_raises(
        expected_exception=TypeError,
        match=r'AsyncSystemRetrier deadline <<<1.5>>> must be a Deadline, a DeadlineAsync or None. Got <<<float>>> type.',  # noqa: E501
    ):
        await SystemRetrierAsync(sleeper=MockSleeperAsync(monotonic_clock=MockMonotonicClock())).retry(
            operation=operation,
            attempts=1,
            deadline=1.5,  # type: ignore[ty:invalid-argument-type]
        )
