---
name: clock-pattern
description: Use this skill whenever a Python task uses or should use the clock-pattern package. Use it for injectable time, Clock abstractions, UtcClock, SystemClock, timezone-aware dates, deterministic time tests, FixedClock, MockClock, monotonic clocks, sleepers, minimum-duration guards, Stopwatch, sync and async deadlines, timeouts, Poller, Retrier, backoff and jitter, or replacing datetime.now(), date.today(), time.sleep(), or asyncio.sleep() with testable dependencies, even if the user only says "this test is flaky around midnight" or "retry this call".
license: MIT
compatibility: Designed for Agent Skills-compatible coding agents. Requires Python 3.11+. Guidance follows the current repository working tree, whose package metadata is 0.13.0; verify the consuming project's pinned version because post-release APIs may not be available there.
metadata:
  package: clock-pattern
  package-version: '0.13.0'
  source-state: working-tree
  source: https://github.com/adriamontoto/clock-pattern
---

# Clock Pattern

Use this skill to help users apply the `clock-pattern` Python package in their own projects. The package turns wall-clock time, elapsed time, sleeping, deadlines, polling, and retries into injectable dependencies so production code stays explicit and tests stay deterministic.

## First Steps

1. Inspect the consuming project before editing:
   - Check dependency files for `clock-pattern` and its pinned version.
   - Find direct calls to `datetime.now()`, `date.today()`, `time.sleep()`, `asyncio.sleep()`, manual timeout loops, or retry loops.
   - Check existing dependency injection and test-double conventions.
   - Treat the installed version as authoritative. See the version differences in [references/api-and-usage.md](references/api-and-usage.md).
   - If the package is absent and the task requires it, propose adding `clock-pattern` instead of writing a local clock framework.
2. Choose the boundary:
   - Use `Clock` for business rules that need the current datetime or date.
   - Use `Sleeper` or `SleeperAsync` for code that needs to wait.
   - Use monotonic helpers for elapsed durations, deadlines, polling, and retries.
3. Prefer package-provided implementations before writing local wrappers.
4. Keep real time out of unit tests. Use fixed clocks, mock clocks, mock monotonic clocks, and mock sleepers.
5. Add focused tests for timezone behavior, date-boundary behavior, elapsed-duration behavior, and retry/poll timeout paths when those rules matter.

## What To Load

- Read [references/api-and-usage.md](references/api-and-usage.md) when choosing imports, production wiring, custom clocks, sleepers, deadlines, pollers, retriers, or monotonic-time helpers.
- Read [references/testing.md](references/testing.md) when writing deterministic tests, replacing global time patches, or asserting sleep, poll, retry, or clock interactions.
- Read [references/timezones.md](references/timezones.md) when `today()`, UTC, local calendar rules, IANA timezone strings, or date boundaries matter.

## Default Implementation Pattern

Inject `Clock` into domain code instead of reading global time:

```python
from clock_pattern import Clock, UtcClock


class TimestampService:
    def __init__(self, *, clock: Clock) -> None:
        self._clock = clock

    def issued_at(self) -> str:
        return self._clock.now().isoformat()


service = TimestampService(clock=UtcClock())
```

Use `SystemClock` when a business rule belongs to a local calendar:

```python
from clock_pattern import SystemClock

clock = SystemClock(timezone='Europe/Madrid')
```

Use monotonic-time helpers for elapsed duration behavior:

```python
from clock_pattern import SystemMonotonicClock, SystemSleeper, SystemStopwatch

monotonic_clock = SystemMonotonicClock()
sleeper = SystemSleeper(monotonic_clock=monotonic_clock)

with SystemStopwatch(monotonic_clock=monotonic_clock) as stopwatch:
    pass
```

```python unix
from clock_pattern import SystemDeadline, SystemMonotonicClock

monotonic_clock = SystemMonotonicClock()
with SystemDeadline(seconds=5, monotonic_clock=monotonic_clock):
    pass
```

Continue with polling and retries on all platforms:

```python
from clock_pattern import SystemMonotonicClock, SystemPoller, SystemRetrier, SystemSleeper

monotonic_clock = SystemMonotonicClock()
sleeper = SystemSleeper(monotonic_clock=monotonic_clock)
poller = SystemPoller(sleeper=sleeper, monotonic_clock=monotonic_clock)

poller.poll_until(condition=lambda: True, timeout_seconds=5, interval_seconds=0.1)
SystemRetrier(sleeper=sleeper).retry(
    operation=lambda: 'done',
    attempts=3,
    delay_seconds=0.2,
    backoff=2,
    jitter=True,
)
```

## Review Checklist

- Time-sensitive domain code depends on `Clock`, `Sleeper`, `SleeperAsync`, or a package helper instead of global time.
- Production timestamps default to `UtcClock` unless a local calendar rule requires `SystemClock(timezone='Area/City')`.
- `today()` is treated as timezone-sensitive.
- Timeouts, polling, retries, and elapsed-duration logic use monotonic time rather than wall-clock datetimes.
- Unit tests avoid real `SystemClock`, `UtcClock`, real sleeping, and current real time.
- Exact date/datetime assertions use explicit fixed values.
- Async code depends on `SleeperAsync`, `DeadlineAsync`, `PollerAsync`, or `RetrierAsync` and uses their async implementations.
- Retries pass a specific `retry_on`, and the operation is safe to repeat.
- Constructor and method calls use keyword arguments: `SystemClock(timezone='Europe/Madrid')`.

## Common Mistakes

- Do not call `datetime.now()` or `date.today()` inside code that should be testable through injected time.
- Do not derive a date in a different timezone from the clock that owns the rule.
- Do not use wall-clock datetimes to measure elapsed durations or enforce timeouts.
- Do not use real sleeps in unit tests.
- Do not hide clocks or sleepers in module globals when constructor injection fits the project style.
- Do not create a deadline long before its block. The countdown starts at construction; call `restart()` before entering when setup takes time.
- Do not use `SystemDeadline` as a context manager on Windows, in a worker thread, or in asyncio code. Use `SystemDeadlineAsync` in asyncio code.
- Do not expect `max_delay_seconds` to limit the total retry time. Pass `deadline` for that.
- Do not import from a `testing` package in production code.

## When Editing This Repository

Follow the repository `AGENTS.md`: inspect before modifying, preserve local style, update nearby tests and exports, and run the relevant Make targets. If public APIs, documented behavior, or package-version facts change, update this skill and its routed references in the same change.
