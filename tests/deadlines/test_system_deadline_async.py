from asyncio import sleep
from time import monotonic

from object_mother_pattern import FloatMother
from pytest import mark, raises as assert_raises

from clock_pattern.deadlines import DeadlineAsync, SystemDeadlineAsync, TimeoutExpiredError
from clock_pattern.monotonic_clocks import SystemMonotonicClock
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock


@mark.unit_testing
def test_system_deadline_async_happy_path() -> None:
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock())

    assert isinstance(deadline, DeadlineAsync)
    assert type(deadline.elapsed_seconds) is float
    assert deadline.elapsed_seconds == 0.0
    assert type(deadline.remaining_seconds) is float
    assert deadline.remaining_seconds == 1.0
    assert deadline.expired is False


@mark.unit_testing
def test_system_deadline_async_state_follows_monotonic_clock() -> None:
    monotonic_clock = MockMonotonicClock()
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)

    monotonic_clock.advance(seconds=1.5)

    assert deadline.elapsed_seconds == 1.5
    assert deadline.remaining_seconds == 0.0
    assert deadline.expired is True


@mark.unit_testing
def test_system_deadline_async_raise_if_expired_method_does_not_raise_before_deadline() -> None:
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock())

    assert deadline.raise_if_expired() is None


@mark.unit_testing
def test_system_deadline_async_raise_if_expired_method_reports_measured_elapsed_seconds() -> None:
    monotonic_clock = MockMonotonicClock()
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
    monotonic_clock.advance(seconds=2)

    with assert_raises(
        expected_exception=TimeoutExpiredError,
        match=r'Deadline expired after <<<2.0>>> seconds\.',
    ) as exception_info:
        deadline.raise_if_expired()

    assert exception_info.value.elapsed_seconds == 2.0


@mark.unit_testing
def test_system_deadline_async_restart_method_resets_elapsed_seconds() -> None:
    monotonic_clock = MockMonotonicClock()
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
    monotonic_clock.advance(seconds=5)

    deadline.restart()

    assert deadline.elapsed_seconds == 0.0
    assert deadline.expired is False


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_enter_method_returns_deadline() -> None:
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock())

    async with deadline as active_deadline:
        assert active_deadline is deadline


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_context_cancels_blocking_await() -> None:
    started_at = monotonic()

    with assert_raises(
        expected_exception=TimeoutExpiredError,
        match=r'Deadline expired after <<<0\.\d+>>> seconds\.',
    ) as exception_info:
        async with SystemDeadlineAsync(seconds=0.05, monotonic_clock=SystemMonotonicClock()):
            await sleep(2)

    assert type(exception_info.value.__cause__) is TimeoutError
    assert exception_info.value.elapsed_seconds >= 0.04
    assert monotonic() - started_at < 1.0


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_enter_method_raises_before_body_when_deadline_already_expired() -> None:
    monotonic_clock = MockMonotonicClock()
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
    monotonic_clock.advance(seconds=1)

    with assert_raises(expected_exception=TimeoutExpiredError, match=r'Deadline expired after <<<1.0>>> seconds\.'):
        async with deadline:
            raise AssertionError('expired deadline body must not run')


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_enter_method_rejects_repeated_entry() -> None:
    deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock())

    async with deadline:
        pass

    with assert_raises(
        expected_exception=RuntimeError,
        match=r'SystemDeadlineAsync context manager cannot be entered more than once.',
    ):
        async with deadline:
            pass


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_exit_method_raises_if_successful_block_reaches_deadline() -> None:
    monotonic_clock = MockMonotonicClock()

    with assert_raises(expected_exception=TimeoutExpiredError, match=r'Deadline expired after <<<2.0>>> seconds\.'):
        async with SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock):
            monotonic_clock.advance(seconds=2)


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_exit_method_preserves_block_exception() -> None:
    with assert_raises(expected_exception=TimeoutError, match=r'foreign timeout') as exception_info:
        async with SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock()):
            raise TimeoutError('foreign timeout')

    assert type(exception_info.value) is TimeoutError


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_restart_method_reschedules_active_timeout() -> None:
    deadline = SystemDeadlineAsync(seconds=0.3, monotonic_clock=SystemMonotonicClock())

    async with deadline:
        await sleep(0.2)
        deadline.restart()
        await sleep(0.2)

    assert deadline.expired is False


@mark.unit_testing
@mark.asyncio
async def test_system_deadline_async_nested_contexts_raise_for_inner_deadline() -> None:
    async with SystemDeadlineAsync(seconds=5, monotonic_clock=SystemMonotonicClock()) as outer_deadline:
        with assert_raises(expected_exception=TimeoutExpiredError):
            async with SystemDeadlineAsync(seconds=0.05, monotonic_clock=SystemMonotonicClock()):
                await sleep(2)

        assert outer_deadline.expired is False


@mark.unit_testing
def test_system_deadline_async_seconds_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'SystemDeadlineAsync seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',
    ):
        SystemDeadlineAsync(seconds=FloatMother.invalid_type(), monotonic_clock=MockMonotonicClock())


@mark.unit_testing
def test_system_deadline_async_seconds_negative_limit_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'SystemDeadlineAsync seconds <<<-1.0>>> must be greater than or equal to zero.',
    ):
        SystemDeadlineAsync(seconds=-1.0, monotonic_clock=MockMonotonicClock())
