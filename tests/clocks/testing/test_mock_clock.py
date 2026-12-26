from datetime import UTC, date, datetime

from object_mother_pattern.mothers import DateMother, DatetimeMother
from pytest import mark, raises as assert_raises

from clock_pattern.clocks.testing import MockClock


@mark.unit_testing
def test_mock_clock_happy_path() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create()
    clock.prepare_now_method_return_value(now=datetime_value)

    now = clock.now()

    assert isinstance(now, datetime)
    assert now == datetime_value
    clock.assert_now_method_was_called_once()


@mark.unit_testing
def test_mock_clock_call_now_method_without_calling_prepare_method() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock now <<<None>>> must be not None.',
    ):
        MockClock().now()


@mark.unit_testing
def test_mock_clock_prepare_now_method_invalid_now_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock now <<<.*>>> must be a datetime. Got <<<.*>>> type.',
    ):
        MockClock().prepare_now_method_return_value(now=DatetimeMother.invalid_type())


@mark.unit_testing
def test_mock_clock_prepare_now_method_without_timezone() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create().replace(tzinfo=None)
    clock.prepare_now_method_return_value(now=datetime_value)

    now = clock.now()

    assert isinstance(now, datetime)
    assert now == datetime_value.replace(tzinfo=UTC)


@mark.unit_testing
def test_mock_clock_now_method_when_assert_now_method_was_called_once_is_called() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create()
    clock.prepare_now_method_return_value(now=datetime_value)

    clock.now()
    clock.assert_now_method_was_called_once()


@mark.unit_testing
def test_mock_clock_now_method_when_assert_now_method_was_called_once_is_called_more_than_once() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create()
    clock.prepare_now_method_return_value(now=datetime_value)

    clock.now()
    clock.now()

    with assert_raises(
        expected_exception=AssertionError,
        match=r'Expected \'mock\' to be called once. Called 2 times.\nCalls: \[call\(\), call\(\)\].',
    ):
        clock.assert_now_method_was_called_once()


@mark.unit_testing
def test_mock_clock_now_method_when_assert_now_method_was_not_called_is_not_called() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create()
    clock.prepare_now_method_return_value(now=datetime_value)

    clock.assert_now_method_was_not_called()


@mark.unit_testing
def test_mock_clock_now_method_when_assert_now_method_was_not_called_is_called_once() -> None:
    clock = MockClock()
    datetime_value = DatetimeMother.create()
    clock.prepare_now_method_return_value(now=datetime_value)

    clock.now()

    with assert_raises(
        expected_exception=AssertionError,
        match=r'Expected \'mock\' to not have been called. Called 1 times.\nCalls: \[call\(\)\].',
    ):
        clock.assert_now_method_was_not_called()


@mark.unit_testing
def test_mock_clock_today_happy_path() -> None:
    clock = MockClock()
    date_value = DateMother.create()
    clock.prepare_today_method_return_value(today=date_value)

    today = clock.today()

    assert isinstance(today, date)
    assert today == date_value

    clock.assert_today_method_was_called_once()


@mark.unit_testing
def test_mock_clock_prepare_today_method_invalid_today_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock today <<<.*>>> must be a date. Got <<<.*>>> type.',
    ):
        MockClock().prepare_today_method_return_value(today=DateMother.invalid_type())


@mark.unit_testing
def test_mock_clock_today_method_when_assert_today_method_was_called_once_is_called() -> None:
    clock = MockClock()
    date_value = DateMother.create()
    clock.prepare_today_method_return_value(today=date_value)

    clock.today()
    clock.assert_today_method_was_called_once()


@mark.unit_testing
def test_mock_clock_today_method_when_assert_today_method_was_called_once_is_called_more_than_once() -> None:
    clock = MockClock()
    date_value = DateMother.create()
    clock.prepare_today_method_return_value(today=date_value)

    clock.today()
    clock.today()

    with assert_raises(
        expected_exception=AssertionError,
        match=r'Expected \'mock\' to be called once. Called 2 times.\nCalls: \[call\(\), call\(\)\].',
    ):
        clock.assert_today_method_was_called_once()


@mark.unit_testing
def test_mock_clock_today_method_when_assert_today_method_was_not_called_is_not_called() -> None:
    clock = MockClock()
    date_value = DateMother.create()
    clock.prepare_today_method_return_value(today=date_value)

    clock.assert_today_method_was_not_called()


@mark.unit_testing
def test_mock_clock_today_method_when_assert_today_method_was_not_called_is_called_once() -> None:
    clock = MockClock()
    date_value = DateMother.create()
    clock.prepare_today_method_return_value(today=date_value)

    clock.today()

    with assert_raises(
        expected_exception=AssertionError,
        match=r'Expected \'mock\' to not have been called. Called 1 times.\nCalls: \[call\(\)\].',
    ):
        clock.assert_today_method_was_not_called()


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_values_returns_values_in_order_then_repeats_last() -> None:
    first = datetime(year=1999, month=1, day=1, tzinfo=UTC)
    second = datetime(year=1999, month=1, day=2, tzinfo=UTC)
    clock = MockClock()

    clock.prepare_now_method_return_values(values=[first, second])

    assert [clock.now(), clock.now(), clock.now()] == [first, second, second]


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_values_normalizes_naive_values_to_utc() -> None:
    clock = MockClock()

    clock.prepare_now_method_return_values(values=(datetime(year=1999, month=1, day=1),))  # noqa: DTZ001

    assert clock.now() == datetime(year=1999, month=1, day=1, tzinfo=UTC)


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_value_replaces_prepared_sequence() -> None:
    replacement = datetime(year=2000, month=1, day=1, tzinfo=UTC)
    clock = MockClock()
    clock.prepare_now_method_return_values(values=[datetime(year=1999, month=1, day=1, tzinfo=UTC)] * 3)

    clock.prepare_now_method_return_value(now=replacement)

    assert clock.now() == replacement
    assert clock.now() == replacement


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_values_invalid_container_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock values <<<abc>>> must be a list or tuple of datetimes. Got <<<str>>> type.',
    ):
        MockClock().prepare_now_method_return_values(values='abc')  # type: ignore[ty:invalid-argument-type]


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_values_empty() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockClock values <<<\[\]>>> must contain at least one datetime.',
    ):
        MockClock().prepare_now_method_return_values(values=[])


@mark.unit_testing
def test_mock_clock_prepare_now_method_return_values_invalid_item_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock values <<<1>>> must be a datetime. Got <<<int>>> type.',
    ):
        MockClock().prepare_now_method_return_values(values=[1])  # type: ignore[ty:invalid-argument-type]


@mark.unit_testing
def test_mock_clock_prepare_today_method_return_values_returns_values_in_order_then_repeats_last() -> None:
    first = date(year=1999, month=12, day=31)
    second = date(year=2000, month=1, day=1)
    clock = MockClock()

    clock.prepare_today_method_return_values(values=(first, second))

    assert [clock.today(), clock.today(), clock.today()] == [first, second, second]


@mark.unit_testing
def test_mock_clock_prepare_today_method_return_values_empty() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockClock values <<<\(\)>>> must contain at least one date.',
    ):
        MockClock().prepare_today_method_return_values(values=())


@mark.unit_testing
def test_mock_clock_prepare_today_method_return_values_invalid_item_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock values <<<1999-01-01>>> must be a date. Got <<<str>>> type.',
    ):
        MockClock().prepare_today_method_return_values(values=['1999-01-01'])  # type: ignore[ty:invalid-argument-type]


@mark.unit_testing
def test_mock_clock_strict_mode_rejects_naive_datetime() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockClock now <<<1999-01-01 00:00:00>>> must be timezone-aware when strict mode is enabled.',
    ):
        MockClock(strict=True).prepare_now_method_return_value(now=datetime(year=1999, month=1, day=1))  # noqa: DTZ001


@mark.unit_testing
def test_mock_clock_strict_mode_rejects_naive_datetime_in_sequence() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockClock values <<<1999-01-02 00:00:00>>> must be timezone-aware when strict mode is enabled.',
    ):
        MockClock(strict=True).prepare_now_method_return_values(
            values=[datetime(year=1999, month=1, day=1, tzinfo=UTC), datetime(year=1999, month=1, day=2)],  # noqa: DTZ001
        )


@mark.unit_testing
def test_mock_clock_strict_mode_accepts_aware_datetime() -> None:
    aware = datetime(year=1999, month=1, day=1, tzinfo=UTC)
    clock = MockClock(strict=True)

    clock.prepare_now_method_return_value(now=aware)

    assert clock.now() is aware


@mark.unit_testing
def test_mock_clock_strict_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockClock strict <<<1>>> must be a boolean. Got <<<int>>> type.',
    ):
        MockClock(strict=1)  # type: ignore[ty:invalid-argument-type]
