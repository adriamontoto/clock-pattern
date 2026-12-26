"""
Testing clock with prepared return values and call assertions.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import override  # pragma: no cover
else:
    from typing_extensions import override  # pragma: no cover

from collections.abc import Sequence
from datetime import UTC, date, datetime
from unittest.mock import Mock

from value_object_pattern.usables import BooleanValueObject, NotNoneValueObject
from value_object_pattern.usables.dates import DateValueObject, DatetimeValueObject

from clock_pattern.clocks.models import Clock


class MockClock(Clock):
    """
    Test double for `Clock` with explicit return values and interaction assertions.

    `MockClock` is useful when tests need both deterministic time and proof that a service requested `now()` or
    `today()`. Return values must be prepared before calling the corresponding method. Naive datetimes passed to
    `prepare_now_method_return_value()` are normalized to UTC unless the clock is created with `strict=True`, which
    rejects them so tests catch code that relies on naive datetimes. Use `prepare_now_method_return_values()` or
    `prepare_today_method_return_values()` to return a different value on each call.

    Example:
    ```python
    from datetime import datetime

    from clock_pattern.clocks.testing import MockClock

    return_datetime = datetime(year=1999, month=1, day=1)
    clock = MockClock()

    clock.prepare_now_method_return_value(now=return_datetime)
    print(clock.now())
    # >>> 1999-01-01 00:00:00+00:00

    clock.assert_now_method_was_called_once()
    ```
    """

    _now_mock: Mock
    _today_mock: Mock
    _now_datetimes: list[datetime]
    _today_dates: list[date]
    _strict: bool

    def __init__(self, *, strict: bool = False) -> None:
        """
        Create a mock clock with no prepared return values and no recorded calls.

        Args:
            strict (bool, optional): Whether to reject naive datetimes instead of normalizing them to UTC. Defaults
            to `False`.

        Raises:
            TypeError: If `strict` is not a boolean.

        Example:
        ```python
        from datetime import datetime

        from clock_pattern.clocks.testing import MockClock

        return_datetime = datetime(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_now_method_return_value(now=return_datetime)
        print(clock.now())
        # >>> 1999-01-01 00:00:00+00:00

        clock.assert_now_method_was_called_once()
        ```
        """
        BooleanValueObject(value=strict, title='MockClock', parameter='strict')

        self._now_mock = Mock()
        self._today_mock = Mock()
        self._now_datetimes = []
        self._today_dates = []
        self._strict = strict

    @override
    def now(self) -> datetime:
        """
        Retrieve the prepared datetime and record a `now()` call.

        Call `prepare_now_method_return_value()` before using this method.

        Raises:
            TypeError: If the `now()` return value has not been prepared.

        Returns:
            datetime: Prepared datetime.

        Example:
        ```python
        from datetime import datetime

        from clock_pattern.clocks.testing import MockClock

        return_datetime = datetime(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_now_method_return_value(now=return_datetime)
        print(clock.now())
        # >>> 1999-01-01 00:00:00+00:00

        clock.assert_now_method_was_called_once()
        ```
        """
        NotNoneValueObject(value=self._now_datetimes or None, title='MockClock', parameter='now')

        self._now_mock()

        return self._now_datetimes.pop(0) if len(self._now_datetimes) > 1 else self._now_datetimes[0]

    def prepare_now_method_return_value(self, *, now: datetime) -> None:
        """
        Prepare the datetime returned by `now()`.

        If `now` is naive, UTC is added as its timezone, unless the clock is strict. A timezone-aware datetime is
        preserved as provided.

        Args:
            now: Datetime returned by the next and subsequent `now()` calls.

        Raises:
            TypeError: If `now` is not of type datetime.
            ValueError: If `now` is naive and the clock is strict.

        Example:
        ```python
        from datetime import datetime

        from clock_pattern.clocks.testing import MockClock

        return_datetime = datetime(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_now_method_return_value(now=return_datetime)
        print(clock.now())
        # >>> 1999-01-01 00:00:00+00:00

        clock.assert_now_method_was_called_once()
        ```
        """
        self._now_datetimes = [self._normalize_now(now=now, parameter='now')]

    def prepare_now_method_return_values(self, *, values: Sequence[datetime]) -> None:
        """
        Prepare datetimes returned by successive `now()` calls.

        Each call returns the next value; once only the last value is left, it is returned for every later call. Naive
        datetimes follow the same rules as `prepare_now_method_return_value()`.

        Args:
            values: Non-empty list or tuple of datetimes returned in order.

        Raises:
            TypeError: If `values` is not a list or tuple, or contains a value that is not a datetime.
            ValueError: If `values` is empty, or contains a naive datetime and the clock is strict.

        Example:
        ```python
        from datetime import UTC, datetime

        from clock_pattern.clocks.testing import MockClock

        clock = MockClock()
        clock.prepare_now_method_return_values(
            values=[datetime(1999, 1, 1, tzinfo=UTC), datetime(1999, 1, 2, tzinfo=UTC)],
        )
        print(clock.now().day, clock.now().day, clock.now().day)
        # >>> 1 2 2
        ```
        """
        self._validate_return_values(values=values, kind='datetime')
        self._now_datetimes = [self._normalize_now(now=value, parameter='values') for value in values]

    def _normalize_now(self, *, now: datetime, parameter: str) -> datetime:
        """
        Validate a prepared datetime and add UTC to naive values when the clock is not strict.

        Args:
            now (datetime): Prepared datetime.
            parameter (str): Parameter name used in error messages.

        Raises:
            TypeError: If `now` is not of type datetime.
            ValueError: If `now` is naive and the clock is strict.

        Returns:
            datetime: Timezone-aware prepared datetime.
        """
        DatetimeValueObject(value=now, title='MockClock', parameter=parameter)

        if now.tzinfo is None:
            if self._strict:
                raise ValueError(f'MockClock {parameter} <<<{now}>>> must be timezone-aware when strict mode is enabled.')  # noqa: E501  # fmt: skip

            now = now.replace(tzinfo=UTC)

        return now

    @staticmethod
    def _validate_return_values(*, values: object, kind: str) -> None:
        """
        Validate that prepared return values are a non-empty list or tuple.

        Args:
            values (object): Prepared return values.
            kind (str): Expected item kind used in error messages.

        Raises:
            TypeError: If `values` is not a list or tuple.
            ValueError: If `values` is empty.
        """
        if not isinstance(values, list | tuple):
            raise TypeError(f'MockClock values <<<{values}>>> must be a list or tuple of {kind}s. Got <<<{type(values).__name__}>>> type.')  # noqa: E501  # fmt: skip

        if not values:
            raise ValueError(f'MockClock values <<<{values}>>> must contain at least one {kind}.')

    def assert_now_method_was_called_once(self) -> None:
        """
        Assert that `now()` was called exactly once.

        Example:
        ```python
        from datetime import datetime

        from clock_pattern.clocks.testing import MockClock

        return_datetime = datetime(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_now_method_return_value(now=return_datetime)
        print(clock.now())
        # >>> 1999-01-01 00:00:00+00:00

        clock.assert_now_method_was_called_once()
        ```
        """
        self._now_mock.assert_called_once_with()

    def assert_now_method_was_not_called(self) -> None:
        """
        Assert that `now()` was not called.

        Example:
        ```python
        from datetime import date

        from clock_pattern.clocks.testing import MockClock

        return_date = date(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_today_method_return_value(today=return_date)
        print(clock.today())
        # >>> 1999-01-01

        clock.assert_now_method_was_not_called()
        ```
        """
        self._now_mock.assert_not_called()

    @override
    def today(self) -> date:
        """
        Retrieve the prepared date and record a `today()` call.

        Call `prepare_today_method_return_value()` before using this method.

        Raises:
            TypeError: If the `today()` return value has not been prepared.

        Returns:
            date: Prepared date.

        Example:
        ```python
        from datetime import date

        from clock_pattern.clocks.testing import MockClock

        return_date = date(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_today_method_return_value(today=return_date)
        print(clock.today())
        # >>> 1999-01-01

        clock.assert_today_method_was_called_once()
        ```
        """
        NotNoneValueObject(value=self._today_dates or None, title='MockClock', parameter='today')

        self._today_mock()

        return self._today_dates.pop(0) if len(self._today_dates) > 1 else self._today_dates[0]

    def prepare_today_method_return_value(self, *, today: date) -> None:
        """
        Prepare the date returned by `today()`.

        Args:
            today: Date returned by the next and subsequent `today()` calls.

        Raises:
            TypeError: If `today` is not of type date.

        Example:
        ```python
        from datetime import date

        from clock_pattern.clocks.testing import MockClock

        return_date = date(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_today_method_return_value(today=return_date)
        print(clock.today())
        # >>> 1999-01-01

        clock.assert_today_method_was_called_once()
        ```
        """
        DateValueObject(value=today, title='MockClock', parameter='today')
        self._today_dates = [today]

    def prepare_today_method_return_values(self, *, values: Sequence[date]) -> None:
        """
        Prepare dates returned by successive `today()` calls.

        Each call returns the next value; once only the last value is left, it is returned for every later call.

        Args:
            values: Non-empty list or tuple of dates returned in order.

        Raises:
            TypeError: If `values` is not a list or tuple, or contains a value that is not a date.
            ValueError: If `values` is empty.

        Example:
        ```python
        from datetime import date

        from clock_pattern.clocks.testing import MockClock

        clock = MockClock()
        clock.prepare_today_method_return_values(values=(date(1999, 12, 31), date(2000, 1, 1)))
        print(clock.today().year, clock.today().year)
        # >>> 1999 2000
        ```
        """
        self._validate_return_values(values=values, kind='date')
        for value in values:
            DateValueObject(value=value, title='MockClock', parameter='values')

        self._today_dates = list(values)

    def assert_today_method_was_called_once(self) -> None:
        """
        Assert that `today()` was called exactly once.

        Example:
        ```python
        from datetime import date

        from clock_pattern.clocks.testing import MockClock

        return_date = date(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_today_method_return_value(today=return_date)
        print(clock.today())
        # >>> 1999-01-01

        clock.assert_today_method_was_called_once()
        ```
        """
        self._today_mock.assert_called_once_with()

    def assert_today_method_was_not_called(self) -> None:
        """
        Assert that `today()` was not called.

        Example:
        ```python
        from datetime import datetime

        from clock_pattern.clocks.testing import MockClock

        return_datetime = datetime(year=1999, month=1, day=1)
        clock = MockClock()

        clock.prepare_now_method_return_value(now=return_datetime)
        print(clock.now())
        # >>> 1999-01-01 00:00:00+00:00

        clock.assert_today_method_was_not_called()
        ```
        """
        self._today_mock.assert_not_called()
