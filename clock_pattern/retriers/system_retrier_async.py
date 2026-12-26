"""
System-backed asynchronous retry helper.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import override  # pragma: no cover
else:
    from typing_extensions import override  # pragma: no cover

from collections.abc import Awaitable, Callable
from inspect import isawaitable
from random import uniform
from typing import TypeVar

from clock_pattern.deadlines.models import Deadline, DeadlineAsync
from clock_pattern.retriers.models import RetrierAsync, RetryAttempt
from clock_pattern.retriers.retry_policy import RetryPolicy
from clock_pattern.sleepers.models import SleeperAsync

T = TypeVar('T')


class SystemRetrierAsync(RetrierAsync):
    """
    Retry asynchronous operations that raise configured exception types.

    Example:
    ```python
    from clock_pattern import SystemMonotonicClock, SystemRetrierAsync, SystemSleeperAsync


    async def get_value() -> str:
        return 'done'


    retrier = SystemRetrierAsync(sleeper=SystemSleeperAsync(monotonic_clock=SystemMonotonicClock()))
    result = await retrier.retry(operation=get_value, attempts=3)
    print(result)
    # >>> done
    ```
    """

    _sleeper: SleeperAsync
    _random_uniform: Callable[[float, float], float]

    def __init__(self, *, sleeper: SleeperAsync, random_uniform: Callable[[float, float], float] = uniform) -> None:
        """
        Create an asynchronous retrier.

        Args:
            sleeper (Sleeper): Sleeper used between retry attempts.
            random_uniform (Callable[[float, float], float], optional): Random function used when jitter is enabled.
            Defaults to `random.uniform`.

        Example:
        ```python
        from clock_pattern import SystemMonotonicClock, SystemRetrierAsync, SystemSleeperAsync


        async def get_value() -> str:
            return 'done'


        retrier = SystemRetrierAsync(sleeper=SystemSleeperAsync(monotonic_clock=SystemMonotonicClock()))
        result = await retrier.retry(operation=get_value, attempts=3)
        print(result)
        # >>> done
        ```
        """
        self._sleeper = sleeper
        self._random_uniform = random_uniform

    @override
    async def retry(
        self,
        *,
        operation: Callable[[], Awaitable[T]],
        attempts: int,
        delay_seconds: float = 0.0,
        max_delay_seconds: float | None = None,
        backoff: float = 1.0,
        jitter: bool = False,
        retry_on: type[Exception] | tuple[type[Exception], ...] = Exception,
        on_retry: Callable[[RetryAttempt], Awaitable[None] | None] | None = None,
        deadline: Deadline | DeadlineAsync | None = None,
    ) -> T:
        """
        Retry `operation` until it returns or attempts are exhausted.

        Args:
            operation (Callable[[], T]): Operation to execute.
            attempts (int): Maximum number of attempts, including the first call.
            delay_seconds (float, optional): Finite, non-negative initial delay between failed attempts. Defaults
            to 0.0 seconds.
            max_delay_seconds (float | None, optional): Finite, non-negative delay cap applied before jitter. Defaults
            to `None` (uncapped). Zero disables sleeping. Backoff grows from the capped delay.
            backoff (float, optional): Finite, positive multiplier applied to the delay after each failed attempt.
            Defaults to 1.0 (no backoff).
            jitter (bool, optional): Whether to randomize each delay with full jitter, drawing each sleep uniformly
            from `[0, delay]`. Defaults to `False`.
            retry_on (type[Exception] | tuple[type[Exception], ...], optional): Exception types that should be retried.
            Defaults to `Exception` (retry on any exception).
            on_retry (Callable[[RetryAttempt], Awaitable[None] | None] | None, optional): Hook called with a
            `RetryAttempt` after each retryable failure and before sleeping. Awaitable results are awaited. Defaults
            to `None`.
            deadline (Deadline | DeadlineAsync | None, optional): Deadline bounding the total retry time. Sleeps are
            capped to its remaining seconds and the last error is re-raised once it expired. Defaults to `None`.

        Raises:
            TypeError: If the `attempts` is not an integer.
            ValueError: If the `attempts` is not a positive integer.
            TypeError: If the `delay_seconds` is not an integer or float.
            ValueError: If the `delay_seconds` is negative.
            ValueError: If `max_delay_seconds` is negative or non-finite.
            TypeError: If `max_delay_seconds` is neither a number nor `None`.
            TypeError: If the `backoff` is not an integer or float.
            ValueError: If the `backoff` is not positive.
            TypeError: If the `jitter` is not a boolean.
            TypeError: If `retry_on` is not an exception type or a tuple of exception types.
            TypeError: If `on_retry` is neither callable nor `None`.
            TypeError: If `deadline` is not a `Deadline`, a `DeadlineAsync` or `None`.

        Returns:
            T: Return value awaited from `operation`.

        Example:
        ```python
        from clock_pattern import SystemMonotonicClock, SystemRetrierAsync, SystemSleeperAsync


        async def get_value() -> str:
            return 'done'


        result = await SystemRetrierAsync(sleeper=SystemSleeperAsync(monotonic_clock=SystemMonotonicClock())).retry(
            operation=get_value,
            attempts=3,
            delay_seconds=0.1,
        )
        print(result)
        # >>> done
        ```
        """
        policy = RetryPolicy(
            title='AsyncSystemRetrier',
            attempts=attempts,
            delay_seconds=delay_seconds,
            max_delay_seconds=max_delay_seconds,
            backoff=backoff,
            jitter=jitter,
            retry_on=retry_on,
            on_retry=on_retry,
            deadline=deadline,
            random_uniform=self._random_uniform,
        )

        attempt_number = 0
        while True:
            attempt_number += 1
            try:
                return await operation()

            except policy.retry_on as error:
                if not policy.should_retry(attempt_number=attempt_number):
                    raise

                sleep_seconds = policy.next_sleep_seconds()
                if on_retry is not None:
                    on_retry_result = on_retry(RetryAttempt(attempt_number=attempt_number, error=error, sleep_seconds=sleep_seconds))  # noqa: E501  # fmt: skip
                    if isawaitable(on_retry_result):
                        await on_retry_result

                if sleep_seconds > 0:
                    await self._sleeper.sleep(seconds=sleep_seconds)

                if policy.deadline_expired:
                    raise
