"""
Shared polling argument validation and timeout decisions.
"""

from value_object_pattern.usables import BooleanValueObject, PositiveNumberValueObject, PositiveOrZeroNumberValueObject

from clock_pattern.deadlines import SystemDeadline
from clock_pattern.monotonic_clocks.models import MonotonicClock


class PollPolicy:
    """
    Validate polling arguments and decide, after each condition check, whether polling is done or timed out.

    Synchronous and asynchronous pollers, and their test doubles, share this class so validation and timeout rules
    are defined once. A condition result observed after a positive timeout raises; a zero timeout evaluates the
    condition once.

    Example:
    ```python
    from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
    from clock_pattern.pollers.poll_policy import PollPolicy

    policy = PollPolicy(title='Example', timeout_seconds=1, interval_seconds=0.25)
    policy.start(monotonic_clock=MockMonotonicClock())
    print(policy.is_satisfied(condition_result=False), policy.next_sleep_seconds())
    # >>> False 0.25
    ```
    """

    _title: str
    _timeout_seconds: float
    _interval_seconds: float
    _deadline: SystemDeadline

    def __init__(self, *, title: str, timeout_seconds: float, interval_seconds: float) -> None:
        """
        Validate polling arguments.

        Args:
            title (str): Name of the caller used in validation error messages.
            timeout_seconds (float): Finite, non-negative polling timeout.
            interval_seconds (float): Finite, positive delay between condition checks.

        Raises:
            TypeError: If `timeout_seconds` is not an integer or float.
            ValueError: If `timeout_seconds` is negative or non-finite.
            TypeError: If `interval_seconds` is not an integer or float.
            ValueError: If `interval_seconds` is not positive or non-finite.
        """
        PositiveOrZeroNumberValueObject(value=timeout_seconds, title=title, parameter='timeout_seconds')
        PositiveNumberValueObject(value=interval_seconds, title=title, parameter='interval_seconds')

        self._title = title
        self._timeout_seconds = timeout_seconds
        self._interval_seconds = interval_seconds

    def start(self, *, monotonic_clock: MonotonicClock) -> SystemDeadline:
        """
        Start the polling timeout.

        Args:
            monotonic_clock (MonotonicClock): Monotonic clock used to measure the timeout.

        Returns:
            SystemDeadline: Deadline tracking the polling timeout.
        """
        self._deadline = SystemDeadline(seconds=self._timeout_seconds, monotonic_clock=monotonic_clock)
        return self._deadline

    def is_satisfied(self, *, condition_result: bool) -> bool:
        """
        Validate a condition result and decide whether polling is done.

        Args:
            condition_result (bool): Value returned (or awaited) from the condition.

        Raises:
            TypeError: If `condition_result` is not a boolean.
            TimeoutExpiredError: If the result arrived after a positive timeout, or a falsy result arrived once the
            timeout expired.

        Returns:
            bool: `True` when the condition is satisfied within the timeout, `False` when polling should continue.
        """
        satisfied = BooleanValueObject(value=condition_result, title=self._title, parameter='condition').value
        if self._timeout_seconds > 0 and self._deadline.elapsed_seconds > self._timeout_seconds:
            self._deadline.raise_if_expired()

        if satisfied:
            return True

        self._deadline.raise_if_expired()
        return False

    def next_sleep_seconds(self) -> float:
        """
        Compute the sleep before the next condition check.

        Returns:
            float: The polling interval, capped to the remaining timeout.
        """
        return min(self._interval_seconds, self._deadline.remaining_seconds)
