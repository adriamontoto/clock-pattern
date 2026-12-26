"""
Abstract stopwatch contract for injectable elapsed-time measurement.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import Self, override  # pragma: no cover
else:
    from typing_extensions import Self, override  # pragma: no cover

from abc import abstractmethod
from contextlib import AbstractContextManager
from types import TracebackType


class Stopwatch(AbstractContextManager['Stopwatch']):
    """
    Define the interface for objects that measure elapsed seconds.

    The context manager starts the stopwatch on entry and ends it on exit.

    Example:
    ```python
    from clock_pattern import Stopwatch, SystemMonotonicClock, SystemStopwatch


    class ReportBuilder:
        def __init__(self, *, stopwatch: Stopwatch) -> None:
            self._stopwatch = stopwatch

        def build(self) -> float:
            with self._stopwatch:
                pass

            return self._stopwatch.elapsed_seconds


    builder = ReportBuilder(stopwatch=SystemStopwatch(monotonic_clock=SystemMonotonicClock()))
    print(builder.build() >= 0)
    # >>> True
    ```
    """

    @abstractmethod
    def start(self) -> Self:
        """
        Start the stopwatch.

        Raises:
            RuntimeError: If the stopwatch is already running.

        Returns:
            Self: This stopwatch instance.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        stopwatch = SystemStopwatch(monotonic_clock=MockMonotonicClock()).start()
        print(stopwatch.is_running)
        # >>> True
        ```
        """

    @abstractmethod
    def end(self) -> float:
        """
        Stop the stopwatch and return elapsed seconds.

        Raises:
            RuntimeError: If the stopwatch has not started or has already ended.

        Returns:
            float: Elapsed seconds between `start()` and `end()`.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        stopwatch = SystemStopwatch(monotonic_clock=monotonic_clock).start()
        monotonic_clock.advance(seconds=1)
        print(stopwatch.end())
        # >>> 1.0
        ```
        """

    @property
    @abstractmethod
    def elapsed_seconds(self) -> float:
        """
        Retrieve elapsed seconds.

        Returns:
            float: Elapsed seconds, or zero when the stopwatch has not started.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        print(SystemStopwatch(monotonic_clock=MockMonotonicClock()).elapsed_seconds)
        # >>> 0.0
        ```
        """

    @property
    @abstractmethod
    def is_running(self) -> bool:
        """
        Check whether the stopwatch has started and not ended.

        Returns:
            bool: `True` when the stopwatch is currently running.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        print(SystemStopwatch(monotonic_clock=MockMonotonicClock()).is_running)
        # >>> False
        ```
        """

    @override
    def __enter__(self) -> Self:
        """
        Start the stopwatch when entering a context manager.

        Returns:
            Self: This stopwatch instance after `start()`.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        with SystemStopwatch(monotonic_clock=MockMonotonicClock()) as stopwatch:
            print(stopwatch.is_running)
        # >>> True
        ```
        """
        return self.start()

    @override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """
        End the stopwatch when leaving a context manager.

        Args:
            exc_type (type[BaseException] | None): Exception type raised by the managed block, if any.
            exc_value (BaseException | None): Exception raised by the managed block, if any.
            traceback (TracebackType | None): Traceback raised by the managed block, if any.

        Returns:
            bool | None: `None`, so exceptions from the managed block are not suppressed.

        Example:
        ```python
        from clock_pattern import SystemStopwatch
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        with SystemStopwatch(monotonic_clock=monotonic_clock) as stopwatch:
            monotonic_clock.advance(seconds=1)

        print(stopwatch.elapsed_seconds)
        # >>> 1.0
        ```
        """
        if self.is_running:
            self.end()

        return None
