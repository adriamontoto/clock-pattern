"""
System-backed asynchronous deadline implementation.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import Self, override  # pragma: no cover
else:
    from typing_extensions import Self, override  # pragma: no cover

from asyncio import Timeout, get_running_loop, timeout
from types import TracebackType

from value_object_pattern.usables import PositiveOrZeroNumberValueObject

from clock_pattern.deadlines.errors import TimeoutExpiredError
from clock_pattern.deadlines.models import DeadlineAsync
from clock_pattern.deadlines.system_deadline import SystemDeadline
from clock_pattern.monotonic_clocks import MonotonicClock


class SystemDeadlineAsync(DeadlineAsync):
    """
    Expose monotonic deadline state and cancel the managed `async with` block when the deadline expires.

    The managed block is cancelled with `asyncio.timeout()` semantics and the cancellation is reported as
    `TimeoutExpiredError`. Unlike `SystemDeadline`, it does not use signals, so it works on every platform, in any
    thread that runs an event loop, and can be nested freely.

    The countdown starts when the deadline is **created**, not when the `async with` block is entered. Call `restart()`
    to begin the countdown again.

    Example:
    ```python
    from clock_pattern import SystemDeadlineAsync, SystemMonotonicClock

    async with SystemDeadlineAsync(seconds=1, monotonic_clock=SystemMonotonicClock()) as deadline:
        print(deadline.expired)
    # >>> False
    ```
    """

    _countdown: SystemDeadline
    _entered: bool
    _active: bool
    _timeout: Timeout

    def __init__(self, *, seconds: float, monotonic_clock: MonotonicClock) -> None:
        """
        Create an asynchronous system deadline that starts immediately.

        Args:
            seconds (float): Duration before the deadline expires.
            monotonic_clock (MonotonicClock): Monotonic clock used to measure elapsed seconds.

        Raises:
            TypeError: If `seconds` is not an integer or float.
            ValueError: If `seconds` is negative or non-finite.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=MockMonotonicClock())
        print(deadline.remaining_seconds)
        # >>> 1.0
        ```
        """
        PositiveOrZeroNumberValueObject(value=seconds, title='SystemDeadlineAsync', parameter='seconds')

        self._countdown = SystemDeadline(seconds=seconds, monotonic_clock=monotonic_clock)
        self._entered = False
        self._active = False

    @property
    @override
    def elapsed_seconds(self) -> float:
        """
        Retrieve elapsed seconds since this deadline started.

        Returns:
            float: Elapsed seconds since creation or the last `restart()`.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.25)
        print(deadline.elapsed_seconds)
        # >>> 0.25
        ```
        """
        return self._countdown.elapsed_seconds

    @property
    @override
    def remaining_seconds(self) -> float:
        """
        Retrieve remaining seconds before expiry.

        Returns:
            float: Remaining seconds, never less than zero.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.25)
        print(deadline.remaining_seconds)
        # >>> 0.75
        ```
        """
        return self._countdown.remaining_seconds

    @property
    @override
    def expired(self) -> bool:
        """
        Check whether the deadline has expired.

        Returns:
            bool: `True` when elapsed seconds are greater than or equal to the configured duration.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=1)
        print(deadline.expired)
        # >>> True
        ```
        """
        return self._countdown.expired

    @override
    def raise_if_expired(self) -> None:
        """
        Raise if this deadline expired.

        Raises:
            TimeoutExpiredError: If the configured duration elapsed.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=1)

        try:
            deadline.raise_if_expired()
        except TimeoutError as error:
            print(error)
        # >>> Deadline expired after <<<1.0>>> seconds.
        ```
        """
        self._countdown.raise_if_expired()

    @override
    def restart(self) -> None:
        """
        Restart the countdown so the full configured duration is available again.

        When called inside an active `async with` block, the cancellation is rescheduled for the new expiry.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadlineAsync(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.75)
        deadline.restart()
        print(deadline.remaining_seconds)
        # >>> 1.0
        ```
        """
        self._countdown.restart()
        if self._active:
            self._timeout.reschedule(get_running_loop().time() + self._countdown.remaining_seconds)

    @override
    async def __aenter__(self) -> Self:
        """
        Schedule cancellation of the managed block for the remaining time and return this deadline.

        Raises:
            RuntimeError: If the context manager is entered more than once.
            TimeoutExpiredError: If the deadline already expired.

        Returns:
            Self: This deadline instance.

        Example:
        ```python
        from clock_pattern import SystemDeadlineAsync, SystemMonotonicClock

        async with SystemDeadlineAsync(seconds=1, monotonic_clock=SystemMonotonicClock()) as deadline:
            print(deadline.expired)
        # >>> False
        ```
        """
        if self._entered:
            raise RuntimeError('SystemDeadlineAsync context manager cannot be entered more than once.')

        self.raise_if_expired()

        timeout_context = timeout(self._countdown.remaining_seconds)
        await timeout_context.__aenter__()

        self._entered = True
        self._active = True
        self._timeout = timeout_context
        return self

    @override
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """
        Cancel the scheduled timeout and translate an expiry into `TimeoutExpiredError`.

        Args:
            exc_type (type[BaseException] | None): Exception type raised by the managed block, if any.
            exc_value (BaseException | None): Exception raised by the managed block, if any.
            traceback (TracebackType | None): Traceback raised by the managed block, if any.

        Raises:
            TimeoutExpiredError: If the managed block was cancelled by the deadline or completed after it expired.

        Returns:
            bool | None: `None`, so exceptions from the managed block are not suppressed.

        Example:
        ```python
        from asyncio import sleep

        from clock_pattern import SystemDeadlineAsync, SystemMonotonicClock

        try:
            async with SystemDeadlineAsync(seconds=0.01, monotonic_clock=SystemMonotonicClock()):
                await sleep(1)
        except TimeoutError:
            print('expired')
        # >>> expired
        ```
        """
        self._active = False
        try:
            await self._timeout.__aexit__(exc_type, exc_value, traceback)

        except TimeoutError as error:
            # asyncio.Timeout only raises TimeoutError from __aexit__ when it cancelled the block because it expired.
            raise TimeoutExpiredError(elapsed_seconds=self._countdown.elapsed_seconds) from error

        if exc_value is None:
            self.raise_if_expired()

        return None
