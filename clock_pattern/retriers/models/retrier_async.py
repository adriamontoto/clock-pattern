"""
Abstract asynchronous retrier contract.
"""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from typing import TypeVar

from clock_pattern.deadlines.models import Deadline, DeadlineAsync
from clock_pattern.retriers.models.retry_attempt import RetryAttempt

T = TypeVar('T')


class RetrierAsync(ABC):
    """
    Define the interface for retrying asynchronous operations.

    Example:
    ```python
    from clock_pattern import SystemMonotonicClock, SystemRetrierAsync, SystemSleeperAsync
    from clock_pattern.retriers.models import RetrierAsync


    class MessageSender:
        def __init__(self, *, retrier: RetrierAsync) -> None:
            self._retrier = retrier

        async def send(self) -> str:
            async def operation() -> str:
                return 'sent'

            return await self._retrier.retry(operation=operation, attempts=3)


    monotonic_clock = SystemMonotonicClock()
    sleeper = SystemSleeperAsync(monotonic_clock=monotonic_clock)
    sender = MessageSender(retrier=SystemRetrierAsync(sleeper=sleeper))
    print(await sender.send())
    # >>> sent
    ```
    """

    @abstractmethod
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
        Retry an async operation until it succeeds or attempts are exhausted.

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

        Returns:
            T: Return value awaited from the operation.

        Example:
        ```python
        from clock_pattern import SystemMonotonicClock, SystemRetrierAsync, SystemSleeperAsync
        from clock_pattern.retriers.models import RetrierAsync


        class MessageSender:
            def __init__(self, *, retrier: RetrierAsync) -> None:
                self._retrier = retrier

            async def send(self) -> str:
                async def operation() -> str:
                    return 'sent'

                return await self._retrier.retry(operation=operation, attempts=3)


        monotonic_clock = SystemMonotonicClock()
        sleeper = SystemSleeperAsync(monotonic_clock=monotonic_clock)
        sender = MessageSender(retrier=SystemRetrierAsync(sleeper=sleeper))
        print(await sender.send())
        # >>> sent
        ```
        """
