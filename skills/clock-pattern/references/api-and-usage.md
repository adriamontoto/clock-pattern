# API And Usage Reference

Use this file when choosing Clock Pattern imports or replacing direct time, sleep, timeout, poll, or retry code.

## Core Imports

```python
from clock_pattern import (
    Clock,
    Deadline,
    DeadlineAsync,
    MonotonicClock,
    Poller,
    PollerAsync,
    Retrier,
    RetrierAsync,
    RetryAttempt,
    Sleeper,
    SleeperAsync,
    Stopwatch,
    SystemClock,
    SystemDeadline,
    SystemDeadlineAsync,
    SystemMonotonicClock,
    SystemPoller,
    SystemPollerAsync,
    SystemRetrier,
    SystemRetrierAsync,
    SystemSleeper,
    SystemSleeperAsync,
    SystemStopwatch,
    TimeoutExpiredError,
    UtcClock,
)
```

## Version Differences

This skill follows the repository working tree. Its package metadata is still 0.13.0, but these APIs were added after that release and are missing when a project installs `clock-pattern==0.13.0`:

- `SystemStopwatch`, `MockStopwatch`, and `Stopwatch` as an abstract contract. In 0.13.0, `Stopwatch(monotonic_clock=...)` is the concrete class.
- `DeadlineAsync`, `SystemDeadlineAsync`, `MockDeadlineAsync`, `restart()` on deadlines, and nested `SystemDeadline` contexts.
- `RetryAttempt`, and the `on_retry` and `deadline` arguments of `retry()`.
- `MockClock(strict=True)`, `prepare_now_method_return_values()`, and `prepare_today_method_return_values()`.

When upgrading from 0.13.0, replace `Stopwatch(...)` calls with `SystemStopwatch(...)`, and add `restart()` to custom `Deadline` subclasses.

## Wall-Clock Time

- `Clock` is the abstract contract for `now() -> datetime` and `today() -> date`.
- `UtcClock()` is the default production choice for persistence, messages, logs, audit fields, and cross-service timestamps.
- `SystemClock(timezone='Area/City')` reads system time in a configured timezone.
- `SystemClock()` defaults to UTC.
- `SystemClock.timezone` exposes the configured `tzinfo`.

Inject clocks into services:

```python
from clock_pattern import Clock


class TrialPolicy:
    def __init__(self, *, clock: Clock) -> None:
        self._clock = clock

    def expires_today(self) -> bool:
        return self._clock.today().day == 1
```

## Custom Clocks

Subclass `Clock` when a project has logical time, event replay, simulation, or infrastructure-owned time.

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

## Sleepers

- `Sleeper.sleep(seconds=...)` replaces direct `time.sleep()`.
- `Sleeper.minimum_duration(seconds=...)` returns a sync context manager that sleeps for the remaining duration when the block completes too quickly.
- `SleeperAsync.sleep(seconds=...)` replaces direct `asyncio.sleep()`.
- `SleeperAsync.minimum_duration(seconds=...)` returns an async context manager.
- `SystemSleeper` and `SystemSleeperAsync` are production implementations.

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

## Monotonic Time

Use `MonotonicClock.current_seconds() -> float` and `SystemMonotonicClock()` for elapsed-duration behavior. Monotonic time is not affected by wall-clock changes, DST changes, or timezone boundaries.

## Stopwatch

Use `Stopwatch` as the injectable contract. `SystemStopwatch(monotonic_clock=...)` measures elapsed seconds in production.

- `.start()` starts the stopwatch and returns itself.
- `.end()` stops the stopwatch and returns elapsed seconds.
- `.start()` raises `RuntimeError` while running. `.end()` raises `RuntimeError` before start or after end.
- `.elapsed_seconds` is `0.0` before start, live while running, and fixed after end.
- `.is_running` reports whether it is currently running.
- It can be used as a context manager.

```python
from clock_pattern import SystemMonotonicClock, SystemStopwatch

with SystemStopwatch(monotonic_clock=SystemMonotonicClock()) as stopwatch:
    pass

print(stopwatch.elapsed_seconds)
```

## Deadlines

Use `Deadline` / `DeadlineAsync` as the injectable contracts. Create a production timeout with `SystemDeadline(seconds=..., monotonic_clock=...)` in sync code or `SystemDeadlineAsync(...)` in asyncio code.

- `.elapsed_seconds` and `.remaining_seconds` expose timing state.
- `.expired` reports whether the timeout has elapsed.
- `.raise_if_expired()` raises `TimeoutExpiredError` after expiry; `error.elapsed_seconds` contains the measured elapsed duration as a float.
- The countdown starts at construction, not on context entry. `.restart()` makes the full duration available again and re-arms an active context.
- `SystemDeadline` context managers interrupt Python code and interruptible system calls with a Unix main-thread `SIGALRM` timer.
- `SystemDeadline` contexts can be nested; the soonest active expiry fires. Context use cannot run on Windows or a worker thread, or replace a `SIGALRM` owner that is not a `SystemDeadline`.
- The signal-raised error can surface anywhere in the block, including `finally`; keep must-run cleanup outside it.
- Long-running C code may delay signal handling; properties and `raise_if_expired()` remain cooperative outside a context.
- `SystemDeadlineAsync` cancels an `async with` block via `asyncio.timeout()` semantics, raising `TimeoutExpiredError`; it works on any platform and nests freely.

```python unix
from clock_pattern import SystemDeadline, SystemMonotonicClock, TimeoutExpiredError

try:
    with SystemDeadline(seconds=5, monotonic_clock=SystemMonotonicClock()):
        pass
except TimeoutExpiredError as error:
    print(error.elapsed_seconds)
```

## Polling

Use `Poller` as the injectable contract. In production, construct a `SystemMonotonicClock`, inject it into a `SystemSleeper` and `SystemPoller`, then call `poller.poll_until(condition=..., timeout_seconds=..., interval_seconds=0.1)` when success is a predicate. It raises `TimeoutExpiredError` when the timeout expires.

Use `PollerAsync` as the async contract and `SystemPollerAsync` as its production implementation. Inject a `SystemSleeperAsync` and their shared monotonic clock. The async poller accepts sync or async conditions. Its timeout covers the entire poll and cancels overdue awaits, raising `TimeoutExpiredError`. Synchronous blocking code cannot be interrupted, and conditions must propagate cancellation. External cancellation and condition exceptions are preserved. Zero timeout permits immediate evaluation but cancels on suspension. Injected-clock checks still apply; the cancellation timer uses the event loop's clock, while error elapsed seconds come from the injected clock.

## Retrying

Use `Retrier` as the injectable contract and `SystemRetrier` as the production implementation for sync operations that should retry on configured exceptions.

```python
from clock_pattern import SystemMonotonicClock, SystemRetrier, SystemSleeper

monotonic_clock = SystemMonotonicClock()
sleeper = SystemSleeper(monotonic_clock=monotonic_clock)

result = SystemRetrier(sleeper=sleeper).retry(
    operation=lambda: 'done',
    attempts=3,
    delay_seconds=0.2,
    backoff=2,
    jitter=True,
    retry_on=ConnectionError,
)
```

- `attempts` must be a positive integer.
- `delay_seconds` defaults to `0.0`.
- `backoff` defaults to `1.0`; values above `1.0` increase the delay.
- `max_delay_seconds=None` leaves delays uncapped. A finite non-negative cap bounds the initial and subsequent delays before jitter; backoff grows from the capped delay. Zero disables sleeping. This is not a total execution timeout.
- `jitter=True` applies full jitter between zero and the current delay. Pass `random_uniform` to the `SystemRetrier` or `SystemRetrierAsync` constructor to make jitter deterministic in tests.
- `retry_on` defaults to `Exception` and may be an `Exception` subclass or a tuple of them; other values raise `TypeError`.
- `on_retry` receives a `RetryAttempt(attempt_number, error, sleep_seconds)` after each retryable failure and before sleeping; the async retrier also awaits async hooks.
- `deadline` (a `Deadline` or `DeadlineAsync`) bounds the total retry time: sleeps are capped to its remaining seconds and the last error is re-raised once it expired.
- Falsey successful return values are returned; only configured exceptions trigger retry.

Use `RetrierAsync` as the async contract and `SystemRetrierAsync` as its production implementation.
