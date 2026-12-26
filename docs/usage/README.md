# Usage Guide

Clock Pattern is intentionally small. It gives application code a stable contract for asking "what time is it?" without coupling that code to the operating system clock.

## Depend On `Clock`

Inject `Clock` into classes that make time-sensitive decisions:

```python
from datetime import timedelta

from clock_pattern import Clock


class TrialPolicy:
    def __init__(self, *, clock: Clock) -> None:
        self._clock = clock

    def trial_expires_at(self) -> str:
        expires_at = self._clock.now() + timedelta(days=14)
        return expires_at.isoformat()
```

This keeps the policy independent from any concrete time source.

The primitive contracts live in each feature's `models` package and are also re-exported from `clock_pattern`:

```python
from clock_pattern.clocks.models import Clock
from clock_pattern.monotonic_clocks.models import MonotonicClock
from clock_pattern.sleepers.models import Sleeper, SleeperAsync
```

## Wire A Production Clock

Use `UtcClock` when the application standardizes on UTC:

```python
from clock_pattern import UtcClock

clock = UtcClock()
```

Use `SystemClock` when the application needs a specific timezone:

```python
from clock_pattern import SystemClock

clock = SystemClock(timezone='Europe/Madrid')
```

Both production clocks return timezone-aware datetimes.

## Choose `now()` Or `today()`

Use `now()` when time-of-day matters:

```python
from clock_pattern import UtcClock

clock = UtcClock()
expires_at = clock.now()
```

Use `today()` when the rule is calendar-based:

```python
from clock_pattern import UtcClock

clock = UtcClock()
is_first_day = clock.today().day == 1
```

Avoid deriving a date in service code from a different timezone than the clock used by the application. `today()` already uses the configured clock timezone.

## Custom Clocks

Create a custom clock by subclassing `Clock` and implementing `now()` and `today()`:

```python
from datetime import date, datetime

from clock_pattern import Clock


class LogicalClock(Clock):
    def __init__(self, *, instant: datetime) -> None:
        self._instant = instant

    def now(self) -> datetime:
        return self._instant

    def today(self) -> date:
        return self._instant.date()
```

Custom clocks are useful for simulations, event replay, deterministic workflows, or infrastructure that owns a logical time source.

## Choose An Elapsed-Time Helper

Depend on the contract, build the production class at the application boundary, and pass the test double in tests:

| Need | Contract | Production | Test double |
| --- | --- | --- | --- |
| Read elapsed time | `MonotonicClock` | `SystemMonotonicClock()` | `MockMonotonicClock` |
| Wait | `Sleeper` / `SleeperAsync` | `SystemSleeper(monotonic_clock=...)` / `SystemSleeperAsync(monotonic_clock=...)` | `MockSleeper` / `MockSleeperAsync` |
| Measure a duration | `Stopwatch` | `SystemStopwatch(monotonic_clock=...)` | `MockStopwatch` |
| Limit a duration | `Deadline` / `DeadlineAsync` | `SystemDeadline(seconds=..., monotonic_clock=...)` / `SystemDeadlineAsync(seconds=..., monotonic_clock=...)` | `MockDeadline` / `MockDeadlineAsync` |
| Wait for a condition | `Poller` / `PollerAsync` | `SystemPoller(sleeper=..., monotonic_clock=...)` / `SystemPollerAsync(sleeper=..., monotonic_clock=...)` | `MockPoller` / `MockPollerAsync` |
| Repeat after an error | `Retrier` / `RetrierAsync` | `SystemRetrier(sleeper=...)` / `SystemRetrierAsync(sleeper=...)` | `MockRetrier` / `MockRetrierAsync` |

Share one `SystemMonotonicClock` between the helpers that work together.

## Use Sleepers And Minimum Duration

Inject `Sleeper` when a use case needs to wait. Production code can use `SystemSleeper`; tests can use `MockSleeper`.

```python
from clock_pattern import Sleeper, SystemMonotonicClock, SystemSleeper


class UseCase:
    def __init__(self, *, sleeper: Sleeper) -> None:
        self._sleeper = sleeper

    def execute(self) -> None:
        with self._sleeper.minimum_duration(seconds=2):
            pass


use_case = UseCase(sleeper=SystemSleeper(monotonic_clock=SystemMonotonicClock()))
```

Async code can depend on `SleeperAsync` and use `SystemSleeperAsync`. Its `minimum_duration()` context pads successful work and ordinary errors, but propagates `asyncio.CancelledError` without waiting out the remaining duration. `MockSleeperAsync` follows the same rule without advancing its clock on cancellation.

## Measure Elapsed Time And Deadlines

Use `Stopwatch` as the injectable elapsed-time contract and `SystemStopwatch` in production. Use `Deadline` / `DeadlineAsync` as the injectable timeout contracts, `SystemDeadline` for a production monotonic deadline in synchronous code, and `SystemDeadlineAsync` in asyncio code.

```python
from clock_pattern import SystemMonotonicClock, SystemStopwatch

monotonic_clock = SystemMonotonicClock()

with SystemStopwatch(monotonic_clock=monotonic_clock) as stopwatch:
    pass

print(stopwatch.elapsed_seconds)
```

`SystemStopwatch.start()` raises `RuntimeError` while the stopwatch is running. `end()` raises `RuntimeError` when it has not started or has already ended.

```python unix
from clock_pattern import SystemDeadline, SystemMonotonicClock

monotonic_clock = SystemMonotonicClock()
with SystemDeadline(seconds=5, monotonic_clock=monotonic_clock):
    pass
```

A deadline starts counting when it is **created**, not when its context is entered. Call `restart()` to make the full duration available again, for example right before entering the context; inside an active context it also re-arms the timeout.

`SystemDeadline` context managers use `SIGALRM` to interrupt Python code and interruptible system calls. They require a Unix main thread and may be delayed by C code that does not return control to the Python interpreter. `SystemDeadline` contexts can be nested: the timer fires for whichever active deadline expires first, and the enclosing deadline's timer is re-armed when an inner context exits. They refuse to replace a `SIGALRM` handler or timer installed by other code, such as `pytest-timeout` in signal mode. Because the `TimeoutExpiredError` is raised from a signal handler, it can surface anywhere in the managed block, including inside `finally` blocks, so keep cleanup that must not be interrupted outside the block. Reading deadline properties or calling `raise_if_expired()` outside a context remains cooperative and works without signal interruption. When expiry is observed, `TimeoutExpiredError.elapsed_seconds` contains the measured elapsed duration as a float.

`SystemDeadlineAsync` cancels the managed `async with` block with `asyncio.timeout()` semantics and reports it as `TimeoutExpiredError`. It does not use signals, so it works on every platform, in any thread running an event loop, and nests freely:

```python
from clock_pattern import SystemDeadlineAsync, SystemMonotonicClock

async with SystemDeadlineAsync(seconds=5, monotonic_clock=SystemMonotonicClock()):
    pass
```

## Poll And Retry

Use `Poller` as the injectable contract and `SystemPoller` when the success condition is a predicate in production. It raises `TimeoutExpiredError` when the timeout expires.

```python
from clock_pattern import SystemMonotonicClock, SystemPoller, SystemSleeper

monotonic_clock = SystemMonotonicClock()
sleeper = SystemSleeper(monotonic_clock=monotonic_clock)
poller = SystemPoller(sleeper=sleeper, monotonic_clock=monotonic_clock)

poller.poll_until(
    condition=lambda: True,
    timeout_seconds=5,
    interval_seconds=0.1,
)
```

`SystemPoller` checks time cooperatively after each condition evaluation. Success exactly at the timeout boundary is accepted; success after a positive timeout raises `TimeoutExpiredError`. A zero timeout performs one evaluation. Synchronous conditions cannot be interrupted.

`SystemPollerAsync` also uses an asyncio timeout covering the entire poll, including awaited conditions and sleeps. An overdue await is cancelled and raises `TimeoutExpiredError`; no outer timeout wrapper is needed. A zero timeout allows one immediate evaluation but cancels it if it suspends. Blocking synchronous code and coroutines that suppress cancellation cannot be forcibly interrupted. Caller cancellation and exceptions raised by the condition propagate unchanged, including a condition's own `TimeoutError`.

The injected monotonic clock still drives cooperative checks and `TimeoutExpiredError.elapsed_seconds`. The asyncio cancellation timer uses the event loop's clock. With a frozen mock clock, that reported elapsed duration can remain zero when the real event-loop timeout fires. At an exact boundary, immediate success can win only before cancellation is delivered.

Use `Retrier` as the injectable contract and `SystemRetrier` when an operation should be retried after configured exceptions. Successful falsey values are returned as-is; only exceptions trigger retries by default.

```python
from clock_pattern import SystemMonotonicClock, SystemRetrier, SystemSleeper

monotonic_clock = SystemMonotonicClock()
sleeper = SystemSleeper(monotonic_clock=monotonic_clock)

result = SystemRetrier(sleeper=sleeper).retry(
    operation=lambda: 'done',
    attempts=3,
    delay_seconds=0.2,
    max_delay_seconds=2,
    backoff=2,
    jitter=True,
)
```

Both retriers accept `max_delay_seconds=None` by default, preserving uncapped delays. A finite non-negative cap limits the initial delay and every subsequent backoff delay before full jitter is applied. Backoff grows from the capped delay, not the jittered sample. Zero disables sleeping. This limits each sleep, not the total retry duration or the execution time of an operation.

`jitter=True` applies *full jitter*: each sleep is drawn uniformly from `[0, delay]`, so an individual sleep can be much shorter than the configured delay. `SystemRetrier` and `SystemRetrierAsync` accept `random_uniform`, a function with the signature of `random.uniform`, so a test can make jitter deterministic:

```python
from unittest.mock import Mock

from clock_pattern import SystemRetrier
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.sleepers.testing import MockSleeper

sleeper = MockSleeper(monotonic_clock=MockMonotonicClock())
retrier = SystemRetrier(sleeper=sleeper, random_uniform=lambda low, high: high / 2)
operation = Mock(side_effect=[ConnectionError('offline'), 'done'])

assert retrier.retry(operation=operation, attempts=2, delay_seconds=4, jitter=True) == 'done'
assert sleeper.sleep_calls == (2.0,)
```

To observe retries, pass `on_retry`. It receives a `RetryAttempt` with the failed `attempt_number`, the `error`, and the `sleep_seconds` about to be slept. `SystemRetrierAsync` also awaits async hooks. To bound the total retry time, pass a `deadline`: each sleep is capped to its remaining seconds and the last error is re-raised once it expired. The deadline does not interrupt a running operation.

```python
from clock_pattern import RetryAttempt, SystemDeadline, SystemMonotonicClock, SystemRetrier, SystemSleeper

monotonic_clock = SystemMonotonicClock()


def log_retry(attempt: RetryAttempt) -> None:
    print(f'attempt {attempt.attempt_number} failed: {attempt.error!r}, retrying in {attempt.sleep_seconds}s')


result = SystemRetrier(sleeper=SystemSleeper(monotonic_clock=monotonic_clock)).retry(
    operation=lambda: 'done',
    attempts=5,
    delay_seconds=0.2,
    backoff=2,
    on_retry=log_retry,
    deadline=SystemDeadline(seconds=10, monotonic_clock=monotonic_clock),
)
```

`retry_on` must be an `Exception` subclass or a tuple of them; other values raise `TypeError` before the operation runs.

See [practical examples](../examples/README.md) for complete scenarios using real helpers with fake time.

Async contracts are available as `PollerAsync` and `RetrierAsync`; their production implementations are `SystemPollerAsync` and `SystemRetrierAsync`.

## Upgrade From 0.13.0

The code after release 0.13.0 has two breaking changes:

- `Stopwatch` is now an abstract contract. Replace `Stopwatch(monotonic_clock=...)` with `SystemStopwatch(monotonic_clock=...)`, and keep `Stopwatch` for type annotations.
- `Deadline` has a new abstract method, `restart()`. Add it to every custom `Deadline` subclass.

## Usage Checklist

- Inject `Clock` instead of calling `datetime.now()` directly in domain code.
- Inject `Sleeper` / `SleeperAsync` instead of calling `time.sleep()` or `asyncio.sleep()` directly in domain code.
- Prefer `UtcClock` for persistence, messages, and audit timestamps unless a business rule requires another timezone.
- Use `SystemClock(timezone='Area/City')` for calendar rules tied to a local jurisdiction.
- Use monotonic-time helpers for elapsed durations, deadlines, polling, and retries.
- Keep test clocks in tests so production code does not depend on testing utilities.
- Prefer explicit constructor injection over hidden module globals.
