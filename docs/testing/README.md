# Testing Guide

Clock Pattern is most useful when tests need stable time. Instead of freezing global modules or patching Python internals, pass a test clock into the code under test.

## Choose The Right Test Clock

| Test clock | Use when | Behavior |
| --- | --- | --- |
| `FixedClock` | The test needs one stable datetime and date. | Returns the configured instant and date until explicitly adjusted. |
| `MockClock` | The test also needs call assertions. | Requires prepared return values (or sequences) and records `now()` / `today()` calls. |
| `MockMonotonicClock` | The test needs deterministic elapsed time. | Advances only when the test tells it to. |
| `MockDeadline` / `MockDeadlineAsync` | The unit depends directly on a deadline. | Advances explicitly and records expiry checks and restarts. |
| `MockStopwatch` | The unit depends directly on a stopwatch. | Advances explicitly and records `start()` / `end()` calls. |
| `MockSleeper` / `MockSleeperAsync` | The test needs sleep assertions without real waiting. | Records sleep calls and advances a mock monotonic clock. |
| `MockPoller` / `MockPollerAsync` | The unit delegates polling. | Records the call and can raise a prepared exception. |
| `MockRetrier` / `MockRetrierAsync` | The unit delegates retrying. | Records the call and returns or raises a prepared result. |

## FixedClock

Use `FixedClock` for simple deterministic tests:

```python
from datetime import datetime

from clock_pattern.clocks.testing import FixedClock

clock = FixedClock(instant=datetime(year=2025, month=1, day=1, hour=10, minute=30))

assert clock.now().isoformat() == '2025-01-01T10:30:00+00:00'
assert clock.today().isoformat() == '2025-01-01'
```

If the provided datetime is naive, UTC is added. If it already has a timezone, that timezone is preserved.

Time stays fixed between explicit adjustments. Both `now()` and `today()` reflect each adjustment:

```python
from datetime import UTC, datetime, timedelta

from clock_pattern.clocks.testing import FixedClock

clock = FixedClock(instant=datetime(2025, 12, 31, 23, 59, tzinfo=UTC))
clock.advance(delta=timedelta(minutes=2))
assert clock.today().isoformat() == '2026-01-01'

clock.set(instant=datetime(2025, 1, 1, tzinfo=UTC))
assert clock.now().isoformat() == '2025-01-01T00:00:00+00:00'
```

`advance()` accepts non-negative timedeltas and uses elapsed-time arithmetic through UTC, preserving the original timezone across daylight-saving changes. A day means 24 elapsed hours. `set()` permits backward jumps and normalizes naive datetimes to UTC, just like construction. Invalid adjustments leave the clock unchanged.

See the [practical examples](../examples/README.md) for complete scenarios.

## MockClock

Use `MockClock` when behavior depends on whether the code requested a datetime or a date:

```python
from datetime import date

from clock_pattern.clocks.testing import MockClock

clock = MockClock()
clock.prepare_today_method_return_value(today=date(year=2025, month=1, day=7))

assert clock.today() == date(year=2025, month=1, day=7)
clock.assert_today_method_was_called_once()
clock.assert_now_method_was_not_called()
```

`MockClock.now()` must be prepared with `prepare_now_method_return_value()`. `MockClock.today()` must be prepared with `prepare_today_method_return_value()`. Calling either method before preparing it raises a validation error.

To return a different value on each call, use `prepare_now_method_return_values()` or `prepare_today_method_return_values()`. Values are returned in order and the last one is repeated afterwards. Naive datetimes are normalized to UTC; create the clock with `MockClock(strict=True)` to reject them instead, so tests catch code that relies on naive datetimes:

```python
from datetime import UTC, datetime

from clock_pattern.clocks.testing import MockClock

clock = MockClock(strict=True)
clock.prepare_now_method_return_values(
    values=[datetime(2025, 1, 7, 9, tzinfo=UTC), datetime(2025, 1, 7, 10, tzinfo=UTC)],
)

assert clock.now().hour == 9
assert clock.now().hour == 10
assert clock.now().hour == 10
```

## Elapsed-Time Test Doubles

Use `MockMonotonicClock` and mock sleepers when testing minimum durations, deadlines, pollers, or retriers.

```python
from clock_pattern.monotonic_clocks.testing import MockMonotonicClock
from clock_pattern.sleepers.testing import MockSleeper

monotonic_clock = MockMonotonicClock()
sleeper = MockSleeper(monotonic_clock=monotonic_clock)

with sleeper.minimum_duration(seconds=2):
    monotonic_clock.advance(seconds=1.5)

sleeper.assert_sleep_method_was_called_once_with(seconds=0.5)
```

Use `MockDeadline` when the code under test accepts the `Deadline` contract directly:

```python
from clock_pattern.deadlines.testing import MockDeadline

deadline = MockDeadline(seconds=2)
deadline.advance(seconds=1)

assert deadline.remaining_seconds == 1.0
deadline.raise_if_expired()
deadline.assert_raise_if_expired_method_was_called_once()
```

When used as a context manager, `MockDeadline` raises before an already-expired body starts and checks expiry after a successful body. Advance it inside the context to test timeout handling without real signals or waiting.

Poller and retrier test doubles implement their subsystem contracts and live under the corresponding testing packages:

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

## Service Example

```python
from datetime import date

from clock_pattern import Clock
from clock_pattern.clocks.testing import MockClock


class RenewalPolicy:
    def __init__(self, *, clock: Clock) -> None:
        self._clock = clock

    def should_renew(self) -> bool:
        return self._clock.today().day == 1


def test_should_renew_on_first_day_of_month() -> None:
    clock = MockClock()
    clock.prepare_today_method_return_value(today=date(year=2025, month=5, day=1))

    policy = RenewalPolicy(clock=clock)

    assert policy.should_renew() is True
    clock.assert_today_method_was_called_once()
    clock.assert_now_method_was_not_called()
```

## Testing Checklist

- Prefer explicit dates and datetimes over generated values when assertions depend on exact output.
- Use `FixedClock` for stable time values.
- Use `MockClock` for interaction assertions.
- Use `MockMonotonicClock` for elapsed-duration tests.
- Use `MockDeadline` when a unit accepts an injected deadline.
- Use mock sleepers, pollers, and retriers to avoid real waiting in unit tests.
- Prepare mock return values before calling `now()` or `today()`.
- Cover date-boundary behavior with fixed values near midnight when timezone rules matter.
- Avoid real `SystemClock` or `UtcClock` in unit tests for business logic.
