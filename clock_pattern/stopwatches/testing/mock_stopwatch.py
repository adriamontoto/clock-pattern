"""
Controllable mock stopwatch for deterministic tests.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import Self, override  # pragma: no cover
else:
    from typing_extensions import Self, override  # pragma: no cover

from unittest.mock import Mock

from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.stopwatches.system_stopwatch import SystemStopwatch


class MockStopwatch(SystemStopwatch):
    """
    Test double for `Stopwatch` with explicitly controlled time and call assertions.

    It follows the same start/end rules as `SystemStopwatch`, measures time with its own `MockMonotonicClock`, and
    records `start()` and `end()` calls.

    Example:
    ```python
    from clock_pattern.stopwatches.testing import MockStopwatch

    stopwatch = MockStopwatch()
    with stopwatch:
        stopwatch.advance(seconds=1.5)

    print(stopwatch.elapsed_seconds)
    # >>> 1.5

    stopwatch.assert_start_method_was_called_once()
    stopwatch.assert_end_method_was_called_once()
    ```
    """

    _mock_monotonic_clock: MockMonotonicClock
    _start_mock: Mock
    _end_mock: Mock

    def __init__(self) -> None:
        """
        Create a mock stopwatch that has not started and has no recorded calls.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        print(MockStopwatch().elapsed_seconds)
        # >>> 0.0
        ```
        """
        self._mock_monotonic_clock = MockMonotonicClock()
        self._start_mock = Mock()
        self._end_mock = Mock()
        super().__init__(monotonic_clock=self._mock_monotonic_clock)

    @override
    def start(self) -> Self:
        """
        Record the call and start the stopwatch.

        Raises:
            RuntimeError: If the stopwatch is already running.

        Returns:
            Self: This stopwatch instance.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        stopwatch = MockStopwatch().start()
        print(stopwatch.is_running)
        # >>> True
        ```
        """
        self._start_mock()
        return super().start()

    @override
    def end(self) -> float:
        """
        Record the call, stop the stopwatch and return elapsed seconds.

        Raises:
            RuntimeError: If the stopwatch has not started or has already ended.

        Returns:
            float: Elapsed seconds between `start()` and `end()`.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        stopwatch = MockStopwatch().start()
        stopwatch.advance(seconds=2)
        print(stopwatch.end())
        # >>> 2.0
        ```
        """
        self._end_mock()
        return super().end()

    def advance(self, *, seconds: float) -> None:
        """
        Advance the stopwatch's mock monotonic clock by `seconds`.

        Args:
            seconds (float): Seconds to advance.

        Raises:
            TypeError: If `seconds` is not an integer or float.
            ValueError: If `seconds` is negative or non-finite.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        stopwatch = MockStopwatch().start()
        stopwatch.advance(seconds=0.5)
        print(stopwatch.elapsed_seconds)
        # >>> 0.5
        ```
        """
        self._mock_monotonic_clock.advance(seconds=seconds)

    def assert_start_method_was_called_once(self) -> None:
        """
        Assert that `start()` was called exactly once.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        stopwatch = MockStopwatch().start()
        stopwatch.assert_start_method_was_called_once()
        ```
        """
        self._start_mock.assert_called_once_with()

    def assert_start_method_was_not_called(self) -> None:
        """
        Assert that `start()` was not called.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        MockStopwatch().assert_start_method_was_not_called()
        ```
        """
        self._start_mock.assert_not_called()

    def assert_end_method_was_called_once(self) -> None:
        """
        Assert that `end()` was called exactly once.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        stopwatch = MockStopwatch().start()
        stopwatch.end()
        stopwatch.assert_end_method_was_called_once()
        ```
        """
        self._end_mock.assert_called_once_with()

    def assert_end_method_was_not_called(self) -> None:
        """
        Assert that `end()` was not called.

        Example:
        ```python
        from clock_pattern.stopwatches.testing import MockStopwatch

        MockStopwatch().start().assert_end_method_was_not_called()
        ```
        """
        self._end_mock.assert_not_called()
