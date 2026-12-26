from pytest import mark, raises as assert_raises

from clock_pattern.stopwatches import Stopwatch
from clock_pattern.stopwatches.testing import MockStopwatch


@mark.unit_testing
def test_mock_stopwatch_happy_path() -> None:
    stopwatch = MockStopwatch()

    with stopwatch as active_stopwatch:
        stopwatch.advance(seconds=1.5)

    assert isinstance(stopwatch, Stopwatch)
    assert active_stopwatch is stopwatch
    assert stopwatch.elapsed_seconds == 1.5
    assert stopwatch.is_running is False
    stopwatch.assert_start_method_was_called_once()
    stopwatch.assert_end_method_was_called_once()


@mark.unit_testing
def test_mock_stopwatch_records_no_calls_before_use() -> None:
    stopwatch = MockStopwatch()

    assert stopwatch.elapsed_seconds == 0.0
    stopwatch.assert_start_method_was_not_called()
    stopwatch.assert_end_method_was_not_called()


@mark.unit_testing
def test_mock_stopwatch_end_method_returns_elapsed_seconds() -> None:
    stopwatch = MockStopwatch().start()
    stopwatch.advance(seconds=2)

    assert stopwatch.end() == 2.0


@mark.unit_testing
def test_mock_stopwatch_start_method_raises_when_already_running() -> None:
    stopwatch = MockStopwatch().start()

    with assert_raises(expected_exception=RuntimeError, match=r'Stopwatch is already running.'):
        stopwatch.start()


@mark.unit_testing
def test_mock_stopwatch_end_method_raises_when_not_started() -> None:
    with assert_raises(expected_exception=RuntimeError, match=r'Stopwatch has not been started.'):
        MockStopwatch().end()


@mark.unit_testing
def test_mock_stopwatch_assert_start_method_was_called_once_fails_after_two_calls() -> None:
    stopwatch = MockStopwatch()
    stopwatch.start()
    stopwatch.end()
    stopwatch.start()

    with assert_raises(expected_exception=AssertionError, match=r"Expected 'mock' to be called once. Called 2 times."):
        stopwatch.assert_start_method_was_called_once()


@mark.unit_testing
def test_mock_stopwatch_advance_method_negative_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockMonotonicClock seconds <<<-1.0>>> must be greater than or equal to zero.',
    ):
        MockStopwatch().advance(seconds=-1.0)
