from object_mother_pattern import FloatMother
from pytest import mark, raises as assert_raises

from clock_pattern.monotonic_clocks.testing import MockMonotonicClock


@mark.unit_testing
def test_mock_monotonic_clock_happy_path() -> None:
    current_seconds_value = FloatMother.positive()
    monotonic_clock = MockMonotonicClock(current_seconds=current_seconds_value)

    assert type(monotonic_clock.current_seconds()) is float
    assert monotonic_clock.current_seconds() == current_seconds_value


@mark.unit_testing
def test_mock_monotonic_clock_default_current_seconds() -> None:
    monotonic_clock = MockMonotonicClock()

    assert monotonic_clock.current_seconds() == 0.0


@mark.unit_testing
def test_mock_monotonic_clock_current_seconds_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockMonotonicClock current_seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',
    ):
        MockMonotonicClock(current_seconds=FloatMother.invalid_type())


@mark.unit_testing
def test_mock_monotonic_clock_current_seconds_negative_random_value() -> None:
    current_seconds = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=rf'MockMonotonicClock current_seconds <<<{current_seconds}>>> must be greater than or equal to zero.',
    ):
        MockMonotonicClock(current_seconds=current_seconds)


@mark.unit_testing
def test_mock_monotonic_clock_current_seconds_negative_limit_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockMonotonicClock current_seconds <<<-1.0>>> must be greater than or equal to zero.',  # noqa: E501
    ):
        MockMonotonicClock(current_seconds=-1.0)


@mark.unit_testing
def test_mock_monotonic_clock_current_seconds_zero_value() -> None:
    monotonic_clock = MockMonotonicClock(current_seconds=0)

    assert monotonic_clock.current_seconds() == 0.0


@mark.unit_testing
def test_mock_monotonic_clock_current_seconds_positive_random_value() -> None:
    current_seconds = FloatMother.positive()
    monotonic_clock = MockMonotonicClock(current_seconds=current_seconds)

    assert monotonic_clock.current_seconds() == current_seconds


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_happy_path() -> None:
    monotonic_clock = MockMonotonicClock(current_seconds=1)

    monotonic_clock.advance(seconds=2)

    assert monotonic_clock.current_seconds() == 3.0


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_zero_value() -> None:
    monotonic_clock = MockMonotonicClock(current_seconds=1)

    monotonic_clock.advance(seconds=0)

    assert monotonic_clock.current_seconds() == 1.0


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockMonotonicClock seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',  # noqa: E501
    ):
        MockMonotonicClock().advance(seconds=FloatMother.invalid_type())


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_negative_random_value() -> None:
    seconds = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=rf'MockMonotonicClock seconds <<<{seconds}>>> must be greater than or equal to zero.',  # noqa: E501
    ):
        MockMonotonicClock().advance(seconds=seconds)


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_negative_limit_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=r'MockMonotonicClock seconds <<<-1.0>>> must be greater than or equal to zero.',  # noqa: E501
    ):
        MockMonotonicClock().advance(seconds=-1.0)


@mark.unit_testing
def test_mock_monotonic_clock_advance_method_positive_random_value() -> None:
    seconds = FloatMother.positive()
    monotonic_clock = MockMonotonicClock()

    monotonic_clock.advance(seconds=seconds)

    assert monotonic_clock.current_seconds() == seconds


@mark.unit_testing
def test_mock_monotonic_clock_set_current_seconds_method_happy_path() -> None:
    current_seconds = FloatMother.positive()
    monotonic_clock = MockMonotonicClock()

    monotonic_clock.set_current_seconds(current_seconds=current_seconds)

    assert monotonic_clock.current_seconds() == current_seconds


@mark.unit_testing
def test_mock_monotonic_clock_set_current_seconds_method_invalid_type() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockMonotonicClock current_seconds <<<.*>>> must be an integer or float. Got <<<.*>>> type.',  # noqa: E501
    ):
        MockMonotonicClock().set_current_seconds(current_seconds=FloatMother.invalid_type())


@mark.unit_testing
def test_mock_monotonic_clock_set_current_seconds_method_equal_value() -> None:
    monotonic_clock = MockMonotonicClock(current_seconds=1)

    monotonic_clock.set_current_seconds(current_seconds=1)

    assert monotonic_clock.current_seconds() == 1.0


@mark.unit_testing
def test_mock_monotonic_clock_set_current_seconds_method_lower_value() -> None:
    monotonic_clock = MockMonotonicClock(current_seconds=2)

    with assert_raises(
        expected_exception=ValueError,
        match=r'MockMonotonicClock current_seconds <<<1.0>>> must be greater than or equal to current seconds <<<2.0>>>.',  # noqa: E501
    ):
        monotonic_clock.set_current_seconds(current_seconds=1)

    assert monotonic_clock.current_seconds() == 2.0


@mark.unit_testing
def test_mock_monotonic_clock_assert_current_seconds_method_was_called_once() -> None:
    monotonic_clock = MockMonotonicClock()

    monotonic_clock.current_seconds()

    monotonic_clock.assert_current_seconds_method_was_called_once()


@mark.unit_testing
def test_mock_monotonic_clock_assert_current_seconds_method_was_called_once_after_multiple_calls() -> None:
    monotonic_clock = MockMonotonicClock()
    monotonic_clock.current_seconds()
    monotonic_clock.current_seconds()

    with assert_raises(expected_exception=AssertionError):
        monotonic_clock.assert_current_seconds_method_was_called_once()


@mark.unit_testing
def test_mock_monotonic_clock_assert_current_seconds_method_was_not_called() -> None:
    MockMonotonicClock().assert_current_seconds_method_was_not_called()


@mark.unit_testing
def test_mock_monotonic_clock_assert_current_seconds_method_was_not_called_after_call() -> None:
    monotonic_clock = MockMonotonicClock()
    monotonic_clock.current_seconds()

    with assert_raises(expected_exception=AssertionError):
        monotonic_clock.assert_current_seconds_method_was_not_called()
