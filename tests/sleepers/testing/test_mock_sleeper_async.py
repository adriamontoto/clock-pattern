from asyncio import CancelledError, Event, create_task

from object_mother_pattern import FloatMother
from pytest import mark, raises as assert_raises

from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.sleepers.testing import MockSleeperAsync


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_happy_path() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    await sleeper.sleep(seconds=1)

    assert sleeper.sleep_calls == (1,)
    assert monotonic_clock.current_seconds() == 1.0
    sleeper.assert_sleep_method_was_called_once_with(seconds=1)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_records_sleep_calls_in_order() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    await sleeper.sleep(seconds=1)
    await sleeper.sleep(seconds=2)

    assert type(sleeper.sleep_calls) is tuple
    assert sleeper.sleep_calls == (1, 2)
    assert monotonic_clock.current_seconds() == 3.0


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_sleep_method_seconds_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockSleeperAsync seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',
    ):
        await MockSleeperAsync(monotonic_clock=MockMonotonicClock()).sleep(seconds=FloatMother.invalid_type())


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_sleep_method_seconds_negative_random_value() -> None:
    seconds = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=rf'MockSleeperAsync seconds <<<{seconds}>>> must be greater than or equal to zero.',
    ):
        await MockSleeperAsync(monotonic_clock=MockMonotonicClock()).sleep(seconds=seconds)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_sleep_method_seconds_negative_limit_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockSleeperAsync seconds <<<-1.0>>> must be greater than or equal to zero.',
    ):
        await MockSleeperAsync(monotonic_clock=MockMonotonicClock()).sleep(seconds=-1.0)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_sleep_method_seconds_zero_value() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    await sleeper.sleep(seconds=0)

    assert sleeper.sleep_calls == (0,)
    assert monotonic_clock.current_seconds() == 0.0
    sleeper.assert_sleep_method_was_called_once_with(seconds=0)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_sleep_method_seconds_positive_random_value() -> None:
    seconds = FloatMother.positive()
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    await sleeper.sleep(seconds=seconds)

    assert sleeper.sleep_calls == (seconds,)
    assert monotonic_clock.current_seconds() == seconds
    sleeper.assert_sleep_method_was_called_once_with(seconds=seconds)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_does_not_pad_cancellation() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)
    entered = Event()

    async def work() -> None:
        async with sleeper.minimum_duration(seconds=60):
            entered.set()
            await Event().wait()

    task = create_task(work())
    await entered.wait()
    task.cancel('operation cancelled')

    with assert_raises(expected_exception=CancelledError, match='operation cancelled'):
        await task

    sleeper.assert_sleep_method_was_not_called()
    assert monotonic_clock.current_seconds() == 0.0


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_sleeps_remaining_seconds() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    async with sleeper.minimum_duration(seconds=2):
        monotonic_clock.advance(seconds=0.5)

    assert sleeper.sleep_calls == (1.5,)
    assert monotonic_clock.current_seconds() == 2.0
    sleeper.assert_sleep_method_was_called_once_with(seconds=1.5)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_does_not_sleep_if_elapsed_time_is_enough() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    async with sleeper.minimum_duration(seconds=2):
        monotonic_clock.advance(seconds=2)

    assert sleeper.sleep_calls == ()
    assert monotonic_clock.current_seconds() == 2.0
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_does_not_sleep_if_elapsed_time_is_more_than_enough() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    async with sleeper.minimum_duration(seconds=2):
        monotonic_clock.advance(seconds=3)

    assert sleeper.sleep_calls == ()
    assert monotonic_clock.current_seconds() == 3.0
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_seconds_invalid_type() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    with assert_raises(
        expected_exception=TypeError,
        match=r'MockSleeperAsync seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',
    ):
        async with sleeper.minimum_duration(seconds=FloatMother.invalid_type()):
            pass


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_seconds_negative_random_value() -> None:
    seconds = FloatMother.negative()
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    with assert_raises(
        expected_exception=ValueError,
        match=rf'MockSleeperAsync seconds <<<{seconds}>>> must be greater than or equal to zero.',
    ):
        async with sleeper.minimum_duration(seconds=seconds):
            pass


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_seconds_negative_limit_value() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    with assert_raises(
        expected_exception=ValueError,
        match=r'MockSleeperAsync seconds <<<-1.0>>> must be greater than or equal to zero.',
    ):
        async with sleeper.minimum_duration(seconds=-1.0):
            pass


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_seconds_zero_value() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    async with sleeper.minimum_duration(seconds=0):
        pass

    assert sleeper.sleep_calls == ()
    assert monotonic_clock.current_seconds() == 0.0
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_seconds_positive_random_value() -> None:
    seconds = FloatMother.positive()
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    async with sleeper.minimum_duration(seconds=seconds):
        pass

    assert sleeper.sleep_calls == (seconds,)
    assert monotonic_clock.current_seconds() == seconds
    sleeper.assert_sleep_method_was_called_once_with(seconds=seconds)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_minimum_duration_method_sleeps_if_context_body_raises() -> None:
    monotonic_clock = MockMonotonicClock()
    sleeper = MockSleeperAsync(monotonic_clock=monotonic_clock)

    with assert_raises(expected_exception=RuntimeError, match='work failed'):
        async with sleeper.minimum_duration(seconds=2):
            monotonic_clock.advance(seconds=0.5)
            raise RuntimeError('work failed')

    assert sleeper.sleep_calls == (1.5,)
    assert monotonic_clock.current_seconds() == 2.0


@mark.unit_testing
def test_mock_sleeper_async_assert_sleep_method_was_not_called() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())

    assert sleeper.sleep_calls == ()
    sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_assert_sleep_method_was_not_called_after_call() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())
    await sleeper.sleep(seconds=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=r'^Expected mock to not have been awaited\. Awaited 1 times\.$',
    ):
        sleeper.assert_sleep_method_was_not_called()


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_assert_sleep_method_was_called_once_with_different_seconds() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())
    await sleeper.sleep(seconds=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=r'^expected await not found\.\nExpected: mock\(seconds=2\)\n  Actual: mock\(seconds=1\)$',
    ):
        sleeper.assert_sleep_method_was_called_once_with(seconds=2)


@mark.unit_testing
@mark.asyncio
async def test_mock_sleeper_async_assert_sleep_method_was_called_once_with_after_multiple_calls() -> None:
    sleeper = MockSleeperAsync(monotonic_clock=MockMonotonicClock())
    await sleeper.sleep(seconds=1)
    await sleeper.sleep(seconds=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=r'^Expected mock to have been awaited once\. Awaited 2 times\.$',
    ):
        sleeper.assert_sleep_method_was_called_once_with(seconds=1)


@mark.unit_testing
def test_mock_sleeper_async_assert_sleep_method_seconds_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockSleeperAsync seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',
    ):
        MockSleeperAsync(monotonic_clock=MockMonotonicClock()).assert_sleep_method_was_called_once_with(
            seconds=FloatMother.invalid_type(),
        )


@mark.unit_testing
def test_mock_sleeper_async_assert_sleep_method_seconds_negative_limit_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockSleeperAsync seconds <<<-1.0>>> must be greater than or equal to zero.',
    ):
        MockSleeperAsync(monotonic_clock=MockMonotonicClock()).assert_sleep_method_was_called_once_with(seconds=-1.0)
