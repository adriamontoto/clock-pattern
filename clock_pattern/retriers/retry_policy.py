"""
Shared retry argument validation and delay schedule.
"""

from collections.abc import Callable
from random import uniform

from value_object_pattern.usables import (
    BooleanValueObject,
    PositiveIntegerValueObject,
    PositiveNumberValueObject,
    PositiveOrZeroNumberValueObject,
)

from clock_pattern.deadlines.models import Deadline, DeadlineAsync


class RetryPolicy:
    """
    Validate retry arguments and compute the sleep before each retry.

    Synchronous and asynchronous retriers, and their test doubles, share this class so argument validation and the
    backoff schedule are defined once.

    Delays use *full jitter* when enabled: each sleep is drawn uniformly from `[0, current_delay]`, so a single sleep
    can be much shorter than the configured delay. When a deadline is given, each sleep is capped to the deadline's
    remaining seconds and no retry is attempted once it expired.

    Example:
    ```python
    from clock_pattern.retriers.retry_policy import RetryPolicy

    policy = RetryPolicy(
        title='Example',
        attempts=3,
        delay_seconds=1,
        max_delay_seconds=None,
        backoff=2,
        jitter=False,
        retry_on=ValueError,
        on_retry=None,
        deadline=None,
    )
    print(policy.next_sleep_seconds(), policy.next_sleep_seconds())
    # >>> 1 2
    ```
    """

    _attempts: int
    _retry_on: tuple[type[Exception], ...]
    _deadline: Deadline | DeadlineAsync | None
    _current_delay_seconds: float
    _delay_cap_seconds: float
    _backoff: float
    _jitter: bool
    _random_uniform: Callable[[float, float], float]

    def __init__(
        self,
        *,
        title: str,
        attempts: int,
        delay_seconds: float,
        max_delay_seconds: float | None,
        backoff: float,
        jitter: bool,
        retry_on: type[Exception] | tuple[type[Exception], ...],
        on_retry: object,
        deadline: Deadline | DeadlineAsync | None,
        random_uniform: Callable[[float, float], float] = uniform,
    ) -> None:
        """
        Validate retry arguments and prepare the delay schedule.

        Args:
            title (str): Name of the caller used in validation error messages.
            attempts (int): Maximum number of attempts, including the first call.
            delay_seconds (float): Finite, non-negative initial delay between failed attempts.
            max_delay_seconds (float | None): Finite, non-negative delay cap applied before jitter, or `None`.
            backoff (float): Finite, positive multiplier applied to the delay after each failed attempt.
            jitter (bool): Whether to randomize each delay with full jitter.
            retry_on (type[Exception] | tuple[type[Exception], ...]): Exception types that should be retried.
            on_retry (object): Hook called before each retry, or `None`. Only validated here.
            deadline (Deadline | DeadlineAsync | None): Deadline that bounds the total retry time, or `None`.
            random_uniform (Callable[[float, float], float], optional): Random function used when jitter is enabled.
            Defaults to `random.uniform`.

        Raises:
            TypeError: If the `attempts` is not an integer.
            ValueError: If the `attempts` is not a positive integer.
            TypeError: If the `delay_seconds` is not an integer or float.
            ValueError: If the `delay_seconds` is negative or non-finite.
            TypeError: If `max_delay_seconds` is neither a number nor `None`.
            ValueError: If `max_delay_seconds` is negative or non-finite.
            TypeError: If the `backoff` is not an integer or float.
            ValueError: If the `backoff` is not positive.
            TypeError: If the `jitter` is not a boolean.
            TypeError: If `retry_on` is not an exception type or a tuple of exception types.
            TypeError: If `on_retry` is neither callable nor `None`.
            TypeError: If `deadline` is not a `Deadline`, a `DeadlineAsync` or `None`.
        """
        PositiveIntegerValueObject(value=attempts, title=title, parameter='attempts')
        PositiveOrZeroNumberValueObject(value=delay_seconds, title=title, parameter='delay_seconds')
        if max_delay_seconds is not None:
            PositiveOrZeroNumberValueObject(value=max_delay_seconds, title=title, parameter='max_delay_seconds')

        PositiveNumberValueObject(value=backoff, title=title, parameter='backoff')
        BooleanValueObject(value=jitter, title=title, parameter='jitter')

        retry_on_types = retry_on if isinstance(retry_on, tuple) else (retry_on,)
        if not all(isinstance(exception_type, type) and issubclass(exception_type, Exception) for exception_type in retry_on_types):  # noqa: E501  # fmt: skip
            raise TypeError(f'{title} retry_on <<<{retry_on}>>> must be an exception type or a tuple of exception types.')  # noqa: E501  # fmt: skip

        if on_retry is not None and not callable(on_retry):
            raise TypeError(f'{title} on_retry <<<{on_retry}>>> must be callable or None. Got <<<{type(on_retry).__name__}>>> type.')  # noqa: E501  # fmt: skip

        if deadline is not None and not isinstance(deadline, Deadline | DeadlineAsync):
            raise TypeError(f'{title} deadline <<<{deadline}>>> must be a Deadline, a DeadlineAsync or None. Got <<<{type(deadline).__name__}>>> type.')  # noqa: E501  # fmt: skip

        self._attempts = attempts
        self._retry_on = retry_on_types
        self._deadline = deadline
        self._delay_cap_seconds = float('inf') if max_delay_seconds is None else max_delay_seconds
        self._current_delay_seconds = min(delay_seconds, self._delay_cap_seconds)
        self._backoff = backoff
        self._jitter = jitter
        self._random_uniform = random_uniform

    @property
    def retry_on(self) -> tuple[type[Exception], ...]:
        """
        Retrieve the exception types that should be retried.

        Returns:
            tuple[type[Exception], ...]: Retryable exception types, usable directly in an `except` clause.
        """
        return self._retry_on

    @property
    def deadline_expired(self) -> bool:
        """
        Check whether the configured deadline expired.

        Returns:
            bool: `True` when a deadline was given and it expired, `False` otherwise.
        """
        return self._deadline is not None and self._deadline.expired

    def should_retry(self, *, attempt_number: int) -> bool:
        """
        Decide whether a failed attempt should be retried.

        Args:
            attempt_number (int): Number of the attempt that failed, starting at 1.

        Returns:
            bool: `True` when attempts remain and the deadline, if any, has not expired.
        """
        return attempt_number < self._attempts and not self.deadline_expired

    def next_sleep_seconds(self) -> float:
        """
        Compute the sleep before the next retry and advance the backoff schedule.

        Returns:
            float: Seconds to sleep, after jitter and capped to the deadline's remaining seconds.
        """
        current_delay_seconds = self._current_delay_seconds
        sleep_seconds = self._random_uniform(0.0, current_delay_seconds) if self._jitter else current_delay_seconds
        self._current_delay_seconds = min(current_delay_seconds * self._backoff, self._delay_cap_seconds)

        if self._deadline is not None:
            sleep_seconds = min(sleep_seconds, self._deadline.remaining_seconds)

        return sleep_seconds
