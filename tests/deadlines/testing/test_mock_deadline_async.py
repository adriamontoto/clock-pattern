from pytest import mark, raises as assert_raises

from clock_pattern.deadlines import DeadlineAsync, TimeoutExpiredError
from clock_pattern.deadlines.testing import MockDeadlineAsync


@mark.unit_testing
@mark.asyncio
async def test_mock_deadline_async_happy_path() -> None:
    deadline = MockDeadlineAsync(seconds=2)

    async with deadline as active_deadline:
        deadline.advance(seconds=1)

    assert isinstance(deadline, DeadlineAsync)
    assert active_deadline is deadline
    assert deadline.remaining_seconds == 1.0


@mark.unit_testing
@mark.asyncio
async def test_mock_deadline_async_enter_method_raises_when_deadline_already_expired() -> None:
    with assert_raises(expected_exception=TimeoutExpiredError, match=r'Deadline expired after <<<1.0>>> seconds\.'):
        async with MockDeadlineAsync(seconds=1, elapsed_seconds=1):
            raise AssertionError('expired deadline body must not run')


@mark.unit_testing
@mark.asyncio
async def test_mock_deadline_async_exit_method_raises_if_successful_block_reaches_deadline() -> None:
    deadline = MockDeadlineAsync(seconds=1)

    with assert_raises(expected_exception=TimeoutExpiredError, match=r'Deadline expired after <<<2.0>>> seconds\.'):
        async with deadline:
            deadline.advance(seconds=2)


@mark.unit_testing
@mark.asyncio
async def test_mock_deadline_async_exit_method_preserves_block_exception_after_deadline() -> None:
    deadline = MockDeadlineAsync(seconds=1)

    with assert_raises(expected_exception=RuntimeError, match=r'block failed'):
        async with deadline:
            deadline.advance(seconds=2)
            raise RuntimeError('block failed')
