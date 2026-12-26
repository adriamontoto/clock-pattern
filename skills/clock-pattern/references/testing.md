# Testing Reference

Use this file when writing deterministic tests for code that depends on Clock Pattern.

## Test Imports

```python
from clock_pattern.clocks.testing import FixedClock, MockClock
from clock_pattern.deadlines.testing import MockDeadline, MockDeadlineAsync
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.pollers.testing import MockPoller, MockPollerAsync
from clock_pattern.retriers.testing import MockRetrier, MockRetrierAsync
from clock_pattern.sleepers.testing import MockSleeper, MockSleeperAsync
from clock_pattern.stopwatches.testing import MockStopwatch
```

## Choose The Right Test Double

| Test double | Use when |
| --- | --- |
| `FixedClock` | The test needs one stable datetime and date. |
| `MockClock` | The test needs prepared return values (or per-call sequences) and call assertions. Use `strict=True` to reject naive datetimes. |
| `MockMonotonicClock` | The test needs deterministic elapsed time. |
| `MockDeadline` / `MockDeadlineAsync` | A unit accepts an injected deadline. |
| `MockStopwatch` | A unit accepts an injected stopwatch. |
| `MockSleeper` / `MockSleeperAsync` | The test needs sleep assertions without real waiting. |
| `MockPoller` / `MockPollerAsync` | A service depends on polling but the unit test should not poll. |
| `MockRetrier` / `MockRetrierAsync` | A service depends on retrying but the unit test should not retry. |

## FixedClock

Use `FixedClock` for simple deterministic time. Naive datetimes are normalized to UTC; timezone-aware datetimes are preserved.

```python
from datetime import datetime

from clock_pattern.clocks.testing import FixedClock

clock = FixedClock(instant=datetime(year=2025, month=1, day=1, hour=10, minute=30))

assert clock.now().isoformat() == '2025-01-01T10:30:00+00:00'
assert clock.today().isoformat() == '2025-01-01'
```

`FixedClock.advance(delta=timedelta(...))` advances by a non-negative elapsed duration through UTC and preserves the timezone. `set(instant=...)` replaces the instant and permits backward jumps. Both update `now()` and `today()`. The clock stays fixed between explicit adjustments. See the [practical examples](https://github.com/adriamontoto/clock-pattern/blob/master/docs/examples/README.md) for complete recipes.

## MockClock

Use `MockClock` when the test needs to prove whether code requested `now()` or `today()`.

```python
from datetime import date

from clock_pattern.clocks.testing import MockClock

clock = MockClock()
clock.prepare_today_method_return_value(today=date(year=2025, month=5, day=1))

assert clock.today() == date(year=2025, month=5, day=1)
clock.assert_today_method_was_called_once()
clock.assert_now_method_was_not_called()
```

Prepare `now()` with `prepare_now_method_return_value(now=...)`. Prepare `today()` with `prepare_today_method_return_value(today=...)`. Calling an unprepared method raises a validation error.

## MockMonotonicClock, MockDeadline, And MockSleepers

Use `MockMonotonicClock` to advance elapsed time explicitly.

```python
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.sleepers.testing import MockSleeper

monotonic_clock = MockMonotonicClock()
sleeper = MockSleeper(monotonic_clock=monotonic_clock)

with sleeper.minimum_duration(seconds=2):
    monotonic_clock.advance(seconds=1.5)

sleeper.assert_sleep_method_was_called_once_with(seconds=0.5)
```

`MockSleeper.sleep(seconds=...)` records calls and advances its mock monotonic clock by the requested duration. `MockSleeperAsync` provides the same behavior for async code.

Use `MockDeadline` when a unit depends directly on the `Deadline` contract:

```python
from clock_pattern.deadlines.testing import MockDeadline

deadline = MockDeadline(seconds=2)
deadline.advance(seconds=1)
deadline.raise_if_expired()
deadline.assert_raise_if_expired_method_was_called_once()
```

As a context manager, `MockDeadline` rejects an already-expired entry and checks expiry after a successful body. Tests can call `advance()` inside the context to exercise timeout handling without real signals or waiting.

## Mock Pollers And Retriers

Use mock pollers and retriers when the unit under test should delegate polling or retrying to a dependency.

Mock pollers and retriers validate and record the arguments. They never evaluate the condition and never call the operation, `on_retry`, or `deadline`. Test the retry schedule itself with `SystemRetrier` and `MockSleeper`.

```python
from collections.abc import Callable

from clock_pattern import Retrier, TimeoutExpiredError
from clock_pattern.pollers.testing import MockPoller
from clock_pattern.retriers.testing import MockRetrier


class StatusService:
    def __init__(self, *, fetch: Callable[[], str], retrier: Retrier) -> None:
        self._fetch = fetch
        self._retrier = retrier

    def status(self) -> str:
        return self._retrier.retry(operation=self._fetch, attempts=3, delay_seconds=1)


def fetch() -> str:
    return 'not called'


retrier = MockRetrier()
retrier.prepare_retry_method_return_value(value='ready')

assert StatusService(fetch=fetch, retrier=retrier).status() == 'ready'
retrier.assert_retry_method_was_called_once_with(operation=fetch, attempts=3, delay_seconds=1)

poller = MockPoller()
poller.prepare_poll_until_method_exception(exception=TimeoutExpiredError(elapsed_seconds=5.0))

try:
    poller.poll_until(condition=lambda: True, timeout_seconds=5)
except TimeoutExpiredError as error:
    assert error.elapsed_seconds == 5.0
```

Without a prepared value, `retry()` returns `None`.

## Test Double Methods

| Test double | Prepare or control | Inspect or assert |
| --- | --- | --- |
| `FixedClock` | `set()`, `advance()` | None |
| `MockClock` | `prepare_now_method_return_value()`, `prepare_now_method_return_values()`, `prepare_today_method_return_value()`, `prepare_today_method_return_values()` | `assert_now_method_was_called_once()`, `assert_now_method_was_not_called()`, `assert_today_method_was_called_once()`, `assert_today_method_was_not_called()` |
| `MockMonotonicClock` | `advance()`, `set_current_seconds()` | `assert_current_seconds_method_was_called_once()`, `assert_current_seconds_method_was_not_called()` |
| `MockSleeper` / `MockSleeperAsync` | The injected `MockMonotonicClock` | `sleep_calls`, `assert_sleep_method_was_called_once_with()`, `assert_sleep_method_was_not_called()` |
| `MockStopwatch` | `advance()` | `assert_start_method_was_called_once()`, `assert_start_method_was_not_called()`, `assert_end_method_was_called_once()`, `assert_end_method_was_not_called()` |
| `MockDeadline` / `MockDeadlineAsync` | `advance()` | `assert_raise_if_expired_method_was_called_once()`, `assert_raise_if_expired_method_was_not_called()`, `assert_restart_method_was_called_once()`, `assert_restart_method_was_not_called()` |
| `MockPoller` / `MockPollerAsync` | `prepare_poll_until_method_exception()` | `assert_poll_until_method_was_called_once_with()`, `assert_poll_until_method_was_not_called()` |
| `MockRetrier` / `MockRetrierAsync` | `prepare_retry_method_return_value()`, `prepare_retry_method_exception()` | `assert_retry_method_was_called_once()`, `assert_retry_method_was_called_once_with()`, `assert_retry_method_was_not_called()` |

## Testing Checklist

- Prefer explicit dates and datetimes over generated values when assertions depend on exact output.
- Use fixed clocks for stable time values and date-boundary cases.
- Use mock clocks for interaction assertions.
- Use mock monotonic clocks for elapsed-duration tests.
- Use mock deadlines, sleepers, pollers, and retriers to avoid real waiting or repeated work in unit tests.
- Avoid real `SystemClock`, `UtcClock`, `SystemSleeper`, real polling, and real retrying in unit tests for business logic.
