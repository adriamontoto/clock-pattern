from pytest import mark, raises as assert_raises

from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.stopwatches import Stopwatch, SystemStopwatch


@mark.unit_testing
def test_system_stopwatch_happy_path() -> None:
    monotonic_clock = MockMonotonicClock()
    stopwatch = SystemStopwatch(monotonic_clock=monotonic_clock)

    stopwatch.start()
    monotonic_clock.advance(seconds=1)
    elapsed_seconds = stopwatch.end()

    assert isinstance(stopwatch, Stopwatch)
    assert elapsed_seconds == 1.0
    assert stopwatch.elapsed_seconds == 1.0
    assert stopwatch.is_running is False


@mark.unit_testing
def test_system_stopwatch_elapsed_seconds_property_returns_zero_when_not_started() -> None:
    assert SystemStopwatch(monotonic_clock=MockMonotonicClock()).elapsed_seconds == 0.0


@mark.unit_testing
def test_system_stopwatch_elapsed_seconds_property_uses_current_seconds_while_running() -> None:
    monotonic_clock = MockMonotonicClock()
    stopwatch = SystemStopwatch(monotonic_clock=monotonic_clock).start()

    monotonic_clock.advance(seconds=0.5)

    assert stopwatch.elapsed_seconds == 0.5


@mark.unit_testing
def test_system_stopwatch_elapsed_seconds_property_stays_fixed_after_end() -> None:
    monotonic_clock = MockMonotonicClock()
    stopwatch = SystemStopwatch(monotonic_clock=monotonic_clock).start()
    monotonic_clock.advance(seconds=0.5)
    stopwatch.end()

    monotonic_clock.advance(seconds=1)

    assert stopwatch.elapsed_seconds == 0.5


@mark.unit_testing
def test_system_stopwatch_is_running_property_returns_true_when_started_and_not_ended() -> None:
    stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock()).start()

    assert stopwatch.is_running is True


@mark.unit_testing
def test_system_stopwatch_start_method_returns_self() -> None:
    stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock())

    assert stopwatch.start() is stopwatch


@mark.unit_testing
def test_system_stopwatch_start_method_raises_runtime_error_when_already_running() -> None:
    stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock()).start()

    with assert_raises(expected_exception=RuntimeError, match=r'Stopwatch is already running.'):
        stopwatch.start()


@mark.unit_testing
def test_system_stopwatch_start_method_restarts_after_end() -> None:
    monotonic_clock = MockMonotonicClock()
    stopwatch = SystemStopwatch(monotonic_clock=monotonic_clock).start()
    monotonic_clock.advance(seconds=1)
    stopwatch.end()

    stopwatch.start()
    monotonic_clock.advance(seconds=2)

    assert stopwatch.end() == 2.0


@mark.unit_testing
def test_system_stopwatch_end_method_raises_runtime_error_when_not_started() -> None:
    with assert_raises(expected_exception=RuntimeError, match=r'Stopwatch has not been started.'):
        SystemStopwatch(monotonic_clock=MockMonotonicClock()).end()


@mark.unit_testing
def test_system_stopwatch_end_method_raises_runtime_error_when_already_ended() -> None:
    stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock()).start()
    stopwatch.end()

    with assert_raises(expected_exception=RuntimeError, match=r'Stopwatch has already ended.'):
        stopwatch.end()


@mark.unit_testing
def test_system_stopwatch_context_manager_happy_path() -> None:
    monotonic_clock = MockMonotonicClock()

    with SystemStopwatch(monotonic_clock=monotonic_clock) as stopwatch:
        monotonic_clock.advance(seconds=1)

    assert stopwatch.elapsed_seconds == 1.0
    assert stopwatch.is_running is False


@mark.unit_testing
def test_system_stopwatch_exit_method_does_not_end_when_not_running() -> None:
    stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock())

    assert stopwatch.__exit__(None, None, None) is None
    assert stopwatch.elapsed_seconds == 0.0
