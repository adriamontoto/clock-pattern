"""
System-backed deadline implementation.
"""

from __future__ import annotations

from sys import version_info

if version_info >= (3, 12):
    from typing import Self, override  # pragma: no cover
else:
    from typing_extensions import Self, override  # pragma: no cover

import signal as signal_module
from threading import current_thread, main_thread
from types import FrameType, TracebackType
from typing import NoReturn

from value_object_pattern.usables import PositiveOrZeroNumberValueObject

from clock_pattern.deadlines.errors import TimeoutExpiredError
from clock_pattern.deadlines.models import Deadline
from clock_pattern.monotonic_clocks import MonotonicClock

_SIGNAL_TIMEOUT_SUPPORTED = all(
    hasattr(signal_module, name) for name in ('SIGALRM', 'ITIMER_REAL', 'getitimer', 'setitimer')
)


class SystemDeadline(Deadline):
    """
    Expose monotonic deadline state and enforce Unix main-thread context timeouts.

    The countdown starts when the deadline is **created**, not when the `with` block is entered. Call `restart()` to
    begin the countdown again, for example right before entering the context.

    The state API (`elapsed_seconds`, `remaining_seconds`, `expired`, `raise_if_expired()` and `restart()`) works on
    every platform and thread. The context manager interrupts the managed block with a `SIGALRM` timer, so it has
    these constraints:

    - It requires Unix `SIGALRM` support and the main thread of the main interpreter. Use `SystemDeadlineAsync` in
      asyncio code, which works on every platform.
    - `SystemDeadline` contexts can be nested; the timer always fires for whichever active deadline expires first.
    - It refuses to replace a `SIGALRM` handler or timer installed by other code (for example `pytest-timeout` in
      signal mode).
    - The `TimeoutExpiredError` is raised from a signal handler, so it can surface at any bytecode boundary of the
      managed block, including inside `finally` blocks or cleanup code. Keep the managed block free of cleanup that
      must not be interrupted.

    Example:
    ```python unix
    from clock_pattern import SystemDeadline, SystemMonotonicClock

    with SystemDeadline(seconds=1, monotonic_clock=SystemMonotonicClock()) as deadline:
        print(deadline.remaining_seconds)
    ```
    """

    _monotonic_clock: MonotonicClock
    _seconds: PositiveOrZeroNumberValueObject
    _started_at: float
    _entered: bool
    _active: bool
    _previous_signal_handler: signal_module.Handlers
    _previous_timer: tuple[float, float]
    _outer_deadline: SystemDeadline | None
    _inner_deadline: SystemDeadline | None
    _timer_owner: SystemDeadline

    def __init__(self, *, seconds: float, monotonic_clock: MonotonicClock) -> None:
        """
        Create a system deadline that starts immediately.

        Args:
            seconds (float): Duration before the deadline expires.
            monotonic_clock (MonotonicClock): Monotonic clock used to measure elapsed seconds.

        Raises:
            TypeError: If `seconds` is not an integer or float.
            ValueError: If `seconds` is negative or non-finite.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        print(deadline.remaining_seconds)
        # >>> 1.0
        ```
        """
        self._monotonic_clock = monotonic_clock
        self._seconds = PositiveOrZeroNumberValueObject(value=seconds, title='SystemDeadline', parameter='seconds')
        self._started_at = self._monotonic_clock.current_seconds()
        self._entered = False
        self._active = False
        self._previous_signal_handler = signal_module.SIG_DFL
        self._previous_timer = (0.0, 0.0)
        self._outer_deadline = None
        self._inner_deadline = None
        self._timer_owner = self

    @property
    @override
    def elapsed_seconds(self) -> float:
        """
        Retrieve elapsed seconds since this deadline started.

        Returns:
            float: Elapsed seconds since creation or the last `restart()`.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.25)
        print(deadline.elapsed_seconds)
        # >>> 0.25
        ```
        """
        return self._monotonic_clock.current_seconds() - self._started_at

    @property
    @override
    def remaining_seconds(self) -> float:
        """
        Retrieve remaining seconds before expiry.

        Returns:
            float: Remaining seconds, never less than zero.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.25)
        print(deadline.remaining_seconds)
        # >>> 0.75
        ```
        """
        return max(0.0, self._seconds.value - self.elapsed_seconds)

    @property
    @override
    def expired(self) -> bool:
        """
        Check whether the deadline has expired.

        Returns:
            bool: `True` when elapsed seconds are greater than or equal to the configured duration.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=1)
        print(deadline.expired)
        # >>> True
        ```
        """
        return self.elapsed_seconds >= self._seconds.value

    @override
    def raise_if_expired(self) -> None:
        """
        Raise if this deadline expired.

        Raises:
            TimeoutExpiredError: If the configured duration elapsed.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=1)

        try:
            deadline.raise_if_expired()
        except TimeoutError as error:
            print(error)
        # >>> Deadline expired after <<<1.0>>> seconds.
        ```
        """
        elapsed_seconds = self.elapsed_seconds
        if elapsed_seconds >= self._seconds.value:
            self._raise_timeout_expired_error(elapsed_seconds=elapsed_seconds)

    @override
    def restart(self) -> None:
        """
        Restart the countdown so the full configured duration is available again.

        When called inside an active context manager, the `SIGALRM` timer is re-armed for the new expiry.

        Raises:
            TimeoutExpiredError: If called inside an active context and an active deadline has no time left, for
            example when the configured duration is zero.

        Example:
        ```python
        from clock_pattern import SystemDeadline
        from clock_pattern.monotonic_clocks.testing import MockMonotonicClock

        monotonic_clock = MockMonotonicClock()
        deadline = SystemDeadline(seconds=1, monotonic_clock=monotonic_clock)
        monotonic_clock.advance(seconds=0.75)
        deadline.restart()
        print(deadline.remaining_seconds)
        # >>> 1.0
        ```
        """
        self._started_at = self._monotonic_clock.current_seconds()
        if not self._active:
            return

        innermost_deadline = self
        while innermost_deadline._inner_deadline is not None:
            innermost_deadline = innermost_deadline._inner_deadline

        timer_seconds, timer_owner, timer_owner_elapsed_seconds = innermost_deadline._next_expiry()
        if timer_seconds == 0.0:
            timer_owner._raise_timeout_expired_error(elapsed_seconds=timer_owner_elapsed_seconds)

        innermost_deadline._timer_owner = timer_owner
        signal_module.setitimer(signal_module.ITIMER_REAL, timer_seconds)

    @override
    def __enter__(self) -> Self:
        """
        Arm a Unix main-thread timeout and return this deadline.

        Raises:
            RuntimeError: If the context manager is entered more than once.
            RuntimeError: If the context manager is not entered from the main thread of the main interpreter.
            RuntimeError: If the context manager is used on a platform without Unix SIGALRM support.
            RuntimeError: If the context manager is used when a SIGALRM handler or timer that does not belong to an
            active `SystemDeadline` is already configured.
            TimeoutExpiredError: If this deadline, or an enclosing `SystemDeadline`, already expired.

        Returns:
            Self: This deadline instance.

        Example:
        ```python unix
        from clock_pattern import SystemDeadline, SystemMonotonicClock

        with SystemDeadline(seconds=1, monotonic_clock=SystemMonotonicClock()) as deadline:
            print(deadline.remaining_seconds)
        ```
        """
        if self._entered:
            raise RuntimeError('SystemDeadline context manager cannot be entered more than once.')

        if current_thread() is not main_thread():
            raise RuntimeError('SystemDeadline context manager requires the main thread of the main interpreter.')

        if not _SIGNAL_TIMEOUT_SUPPORTED:
            raise RuntimeError('SystemDeadline context manager requires Unix SIGALRM support.')

        self.raise_if_expired()

        previous_signal_handler = signal_module.getsignal(signal_module.SIGALRM)
        previous_timer = signal_module.getitimer(signal_module.ITIMER_REAL)
        outer_deadline = self._find_active_deadline(signal_handler=previous_signal_handler)
        if outer_deadline is None and (previous_signal_handler != signal_module.SIG_DFL or previous_timer != (0.0, 0.0)):  # noqa: E501  # fmt: skip
            raise RuntimeError('SystemDeadline context manager cannot replace an existing SIGALRM handler or timer.')

        self._previous_signal_handler = previous_signal_handler  # type: ignore[ty:invalid-assignment]
        self._previous_timer = previous_timer
        self._outer_deadline = outer_deadline
        try:
            signal_module.signal(signal_module.SIGALRM, self._handle_timeout)

        except ValueError as error:
            self._outer_deadline = None
            raise RuntimeError('SystemDeadline context manager requires the main thread of the main interpreter.') from error  # noqa: E501  # fmt: skip

        timer_seconds, timer_owner, timer_owner_elapsed_seconds = self._next_expiry()
        if timer_seconds == 0.0:
            self._outer_deadline = None
            signal_module.signal(signal_module.SIGALRM, self._previous_signal_handler)
            timer_owner._raise_timeout_expired_error(elapsed_seconds=timer_owner_elapsed_seconds)

        try:
            signal_module.setitimer(signal_module.ITIMER_REAL, timer_seconds)

        except BaseException:
            self._outer_deadline = None
            signal_module.signal(signal_module.SIGALRM, self._previous_signal_handler)
            raise

        self._timer_owner = timer_owner
        if outer_deadline is not None:
            outer_deadline._inner_deadline = self

        self._entered = True
        self._active = True
        return self

    @override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """
        Disarm the timeout, restore signal state, and propagate expiry or body errors.

        When this deadline is nested inside another active `SystemDeadline`, the enclosing deadline's timer is
        re-armed for its remaining time.

        Args:
            exc_type (type[BaseException] | None): Exception type raised by the managed block, if any.
            exc_value (BaseException | None): Exception raised by the managed block, if any.
            traceback (TracebackType | None): Traceback raised by the managed block, if any.

        Raises:
            TimeoutExpiredError: If the managed block completed after this deadline, or after an enclosing
            `SystemDeadline`, expired.

        Returns:
            bool | None: `None`, so exceptions from the managed block are not suppressed.

        Example:
        ```python unix
        from clock_pattern import SystemDeadline, SystemMonotonicClock

        with SystemDeadline(seconds=1, monotonic_clock=SystemMonotonicClock()) as deadline:
            print(deadline.remaining_seconds)
        ```
        """
        self._active = False
        outer_deadline = self._outer_deadline
        self._outer_deadline = None
        if outer_deadline is None:
            cleanup_error = self._restore_signal_state()
            expired_outer_deadline = None
            expired_outer_elapsed_seconds = 0.0

        else:
            outer_deadline._inner_deadline = None
            cleanup_error, expired_outer_deadline, expired_outer_elapsed_seconds = self._restore_outer_signal_state(
                outer_deadline=outer_deadline
            )

        if cleanup_error is not None:
            if exc_value is None:
                raise cleanup_error

            exc_value.add_note(f'SystemDeadline signal cleanup failed: {cleanup_error!r}')

        if exc_value is None:
            self.raise_if_expired()
            if expired_outer_deadline is not None:
                expired_outer_deadline._raise_timeout_expired_error(elapsed_seconds=expired_outer_elapsed_seconds)

        return None

    @staticmethod
    def _find_active_deadline(*, signal_handler: object) -> SystemDeadline | None:
        """
        Find the active `SystemDeadline` that owns `signal_handler`, if any.

        Args:
            signal_handler (object): Current SIGALRM handler.

        Returns:
            SystemDeadline | None: The active deadline whose timeout handler is installed, or `None`.
        """
        owner = getattr(signal_handler, '__self__', None)
        if not isinstance(owner, SystemDeadline) or not owner._active:
            return None

        if getattr(signal_handler, '__func__', None) is not SystemDeadline._handle_timeout:
            return None

        return owner

    def _next_expiry(self) -> tuple[float, SystemDeadline, float]:
        """
        Compute the soonest expiry across this deadline and its enclosing active deadlines.

        Returns:
            tuple[float, SystemDeadline, float]: Seconds until the soonest expiry, the deadline that expires, and that
            deadline's elapsed seconds.
        """
        elapsed_seconds = self.elapsed_seconds
        soonest = (max(0.0, self._seconds.value - elapsed_seconds), self, elapsed_seconds)
        if self._outer_deadline is not None:
            outer_soonest = self._outer_deadline._next_expiry()
            if outer_soonest[0] < soonest[0]:
                soonest = outer_soonest

        return soonest

    def _handle_timeout(self, _signal_number: int, _frame: FrameType | None) -> None:
        """
        Raise a `TimeoutExpiredError` for the deadline the timer was armed for when SIGALRM is received.

        Args:
            _signal_number (int): Signal number received.
            _frame (FrameType | None): Current stack frame (ignored).

        Raises:
            TimeoutExpiredError: Always raised when the signal is received.
        """
        timer_owner = self._timer_owner
        timer_owner._raise_timeout_expired_error(elapsed_seconds=timer_owner.elapsed_seconds)

    def _raise_timeout_expired_error(self, *, elapsed_seconds: float) -> NoReturn:
        """
        Raise a `TimeoutExpiredError` with the measured elapsed duration.

        Args:
            elapsed_seconds (float): Measured elapsed seconds when expiry was observed.

        Raises:
            TimeoutExpiredError: Always raised with the measured elapsed duration.
        """
        raise TimeoutExpiredError(elapsed_seconds=elapsed_seconds)

    def _restore_signal_state(self) -> BaseException | None:
        """
        Restore the previous SIGALRM signal handler and timer.

        Returns:
            BaseException | None: Any exception raised during cleanup, or `None` if cleanup succeeded.
        """
        try:
            signal_module.setitimer(signal_module.ITIMER_REAL, *self._previous_timer)

        except BaseException as error:
            return error

        try:
            signal_module.signal(signal_module.SIGALRM, self._previous_signal_handler)

        except BaseException as error:
            return error

        return None

    def _restore_outer_signal_state(
        self,
        *,
        outer_deadline: SystemDeadline,
    ) -> tuple[BaseException | None, SystemDeadline | None, float]:
        """
        Disarm this deadline's timer, reinstall the enclosing deadline handler, and re-arm its timer.

        Args:
            outer_deadline (SystemDeadline): Enclosing active deadline whose handler was replaced.

        Returns:
            tuple[BaseException | None, SystemDeadline | None, float]: Any cleanup exception, the enclosing deadline
            that already expired (if any), and its elapsed seconds.
        """
        try:
            signal_module.setitimer(signal_module.ITIMER_REAL, 0.0)
            signal_module.signal(signal_module.SIGALRM, self._previous_signal_handler)

            timer_seconds, timer_owner, timer_owner_elapsed_seconds = outer_deadline._next_expiry()
            if timer_seconds == 0.0:
                return None, timer_owner, timer_owner_elapsed_seconds

            outer_deadline._timer_owner = timer_owner
            signal_module.setitimer(signal_module.ITIMER_REAL, timer_seconds)

        except BaseException as error:
            return error, None, 0.0

        return None, None, 0.0
