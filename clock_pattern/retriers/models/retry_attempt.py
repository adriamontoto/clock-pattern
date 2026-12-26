"""
Retry attempt details passed to retry hooks.
"""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class RetryAttempt:
    """
    Describe a failed attempt that is about to be retried.

    Retriers pass a `RetryAttempt` to their `on_retry` hook after a retryable failure and before sleeping.

    Attributes:
        attempt_number (int): Number of the attempt that failed, starting at 1.
        error (Exception): Retryable exception raised by the failed attempt.
        sleep_seconds (float): Seconds the retrier will sleep before the next attempt.

    Example:
    ```python
    from clock_pattern import RetryAttempt, SystemRetrier
    from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
    from clock_pattern.sleepers.testing import MockSleeper

    calls = 0


    def operation() -> str:
        global calls
        calls += 1
        if calls == 1:
            raise ValueError('temporary failure')

        return 'done'


    def log_retry(attempt: RetryAttempt) -> None:
        print(attempt.attempt_number, attempt.error, attempt.sleep_seconds)


    retrier = SystemRetrier(sleeper=MockSleeper(monotonic_clock=MockMonotonicClock()))
    retrier.retry(operation=operation, attempts=2, delay_seconds=0.5, on_retry=log_retry)
    # >>> 1 temporary failure 0.5
    ```
    """

    attempt_number: int
    error: Exception
    sleep_seconds: float
