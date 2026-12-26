from math import inf, nan
from re import escape

from object_mother_pattern import BooleanMother, FloatMother, IntegerMother
from pytest import mark, raises as assert_raises

from clock_pattern.deadlines.testing import MockDeadline
from clock_pattern.retriers import Retrier, RetryAttempt
from clock_pattern.retriers.testing import MockRetrier


@mark.unit_testing
def test_mock_retrier_happy_path() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.prepare_retry_method_return_value(value='done')

    result = retrier.retry(operation=operation, attempts=3)

    assert isinstance(retrier, Retrier)
    assert result == 'done'
    retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=3)


@mark.unit_testing
def test_mock_retrier_returns_unprepared_none_value() -> None:
    assert MockRetrier().retry(operation=lambda: 'ignored', attempts=1) is None


@mark.unit_testing
def test_mock_retrier_prepare_retry_method_exception() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.prepare_retry_method_exception(exception=ValueError('failed'))

    with assert_raises(expected_exception=ValueError, match=escape('failed')):
        retrier.retry(operation=operation, attempts=1)

    retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=1)


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_called_once() -> None:
    retrier = MockRetrier()
    retrier.retry(operation=lambda: 'ignored', attempts=1)

    retrier.assert_retry_method_was_called_once()


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_called_once_after_multiple_calls() -> None:
    retrier = MockRetrier()
    retrier.retry(operation=lambda: 'ignored', attempts=1)
    retrier.retry(operation=lambda: 'ignored', attempts=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=escape("Expected 'mock' to have been called once. Called 2 times."),
    ):
        retrier.assert_retry_method_was_called_once()


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_called_once_with_custom_values() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.retry(
        operation=operation,
        attempts=3,
        delay_seconds=0.25,
        backoff=2,
        jitter=True,
        retry_on=(ValueError, RuntimeError),
    )

    retrier.assert_retry_method_was_called_once_with(
        operation=operation,
        attempts=3,
        delay_seconds=0.25,
        backoff=2,
        jitter=True,
        retry_on=(ValueError, RuntimeError),
    )


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_called_once_with_different_arguments() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.retry(operation=operation, attempts=1)

    with assert_raises(expected_exception=AssertionError, match=escape('expected call not found.')):
        retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=2)


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_called_once_with_after_multiple_calls() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.retry(operation=operation, attempts=1)
    retrier.retry(operation=operation, attempts=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=escape("Expected 'mock' to be called once. Called 2 times."),
    ):
        retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=1)


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_not_called() -> None:
    MockRetrier().assert_retry_method_was_not_called()


@mark.unit_testing
def test_mock_retrier_assert_retry_method_was_not_called_after_call() -> None:
    retrier = MockRetrier()
    retrier.retry(operation=lambda: 'ignored', attempts=1)

    with assert_raises(
        expected_exception=AssertionError,
        match=escape("Expected 'mock' to not have been called. Called 1 times."),
    ):
        retrier.assert_retry_method_was_not_called()


@mark.unit_testing
def test_mock_retrier_attempts_invalid_type() -> None:
    attempts = IntegerMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'MockRetrier attempts <<<{attempts}>>> must be an integer. Got <<<{type(attempts).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        MockRetrier().retry(operation=lambda: 'ignored', attempts=attempts)


@mark.unit_testing
def test_mock_retrier_attempts_negative_random_value() -> None:
    attempts = IntegerMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'MockRetrier attempts <<<{attempts}>>> must be a positive integer.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=attempts)


@mark.unit_testing
def test_mock_retrier_attempts_zero_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier attempts <<<0>>> must be a positive integer.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=0)


@mark.unit_testing
def test_mock_retrier_attempts_positive_random_value() -> None:
    attempts = IntegerMother.positive()

    assert MockRetrier().retry(operation=lambda: 'ignored', attempts=attempts) is None


@mark.unit_testing
def test_mock_retrier_delay_seconds_invalid_type() -> None:
    delay_seconds = FloatMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'MockRetrier delay_seconds <<<{delay_seconds}>>> must be an integer or float. Got <<<{type(delay_seconds).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        MockRetrier().retry(
            operation=lambda: 'ignored',
            attempts=1,
            delay_seconds=delay_seconds,
        )


@mark.unit_testing
def test_mock_retrier_delay_seconds_negative_random_value() -> None:
    delay_seconds = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'MockRetrier delay_seconds <<<{delay_seconds}>>> must be greater than or equal to zero.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, delay_seconds=delay_seconds)


@mark.unit_testing
def test_mock_retrier_delay_seconds_non_finite_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier delay_seconds <<<inf>>> must be finite and representable as a float.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, delay_seconds=inf)


@mark.unit_testing
def test_mock_retrier_delay_seconds_zero_value() -> None:
    assert MockRetrier().retry(operation=lambda: 'ignored', attempts=1, delay_seconds=0) is None


@mark.unit_testing
def test_mock_retrier_delay_seconds_positive_random_value() -> None:
    delay_seconds = FloatMother.positive()

    assert MockRetrier().retry(operation=lambda: 'ignored', attempts=1, delay_seconds=delay_seconds) is None


@mark.unit_testing
def test_mock_retrier_backoff_invalid_type() -> None:
    backoff = FloatMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'MockRetrier backoff <<<{backoff}>>> must be an integer or float. Got <<<{type(backoff).__name__}>>> type.'),  # noqa: E501
    ):  # fmt: skip
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, backoff=backoff)


@mark.unit_testing
def test_mock_retrier_backoff_negative_random_value() -> None:
    backoff = FloatMother.negative()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'MockRetrier backoff <<<{backoff}>>> must be greater than zero.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, backoff=backoff)


@mark.unit_testing
def test_mock_retrier_backoff_zero_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier backoff <<<0>>> must be greater than zero.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, backoff=0)


@mark.unit_testing
def test_mock_retrier_backoff_non_finite_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier backoff <<<nan>>> must be finite and representable as a float.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, backoff=nan)


@mark.unit_testing
def test_mock_retrier_backoff_positive_random_value() -> None:
    backoff = FloatMother.positive()

    assert MockRetrier().retry(operation=lambda: 'ignored', attempts=1, backoff=backoff) is None


@mark.unit_testing
def test_mock_retrier_jitter_invalid_type() -> None:
    jitter = BooleanMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'MockRetrier jitter <<<{jitter}>>> must be a boolean. Got <<<{type(jitter).__name__}>>> type.'),
    ):
        MockRetrier().retry(operation=lambda: 'ignored', attempts=1, jitter=jitter)


@mark.unit_testing
def test_mock_retrier_retry_on_tuple_value() -> None:
    assert (
        MockRetrier().retry(
            operation=lambda: 'ignored',
            attempts=1,
            retry_on=(ValueError, RuntimeError),
        )
        is None
    )


@mark.unit_testing
def test_mock_retrier_assert_retry_method_attempts_invalid_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier attempts <<<0>>> must be a positive integer.'),
    ):
        MockRetrier().assert_retry_method_was_called_once_with(operation=lambda: 'ignored', attempts=0)


@mark.unit_testing
def test_mock_retrier_assert_retry_method_delay_seconds_invalid_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier delay_seconds <<<-1>>> must be greater than or equal to zero.'),
    ):
        MockRetrier().assert_retry_method_was_called_once_with(
            operation=lambda: 'ignored',
            attempts=1,
            delay_seconds=-1,
        )


@mark.unit_testing
def test_mock_retrier_assert_retry_method_backoff_invalid_value() -> None:
    with assert_raises(
        expected_exception=ValueError,
        match=escape('MockRetrier backoff <<<0>>> must be greater than zero.'),
    ):
        MockRetrier().assert_retry_method_was_called_once_with(
            operation=lambda: 'ignored',
            attempts=1,
            backoff=0,
        )


@mark.unit_testing
def test_mock_retrier_assert_retry_method_jitter_invalid_type() -> None:
    jitter = BooleanMother.invalid_type()

    with assert_raises(
        expected_exception=TypeError,
        match=escape(f'MockRetrier jitter <<<{jitter}>>> must be a boolean. Got <<<{type(jitter).__name__}>>> type.'),
    ):
        MockRetrier().assert_retry_method_was_called_once_with(
            operation=lambda: 'ignored',
            attempts=1,
            jitter=jitter,
        )


@mark.unit_testing
def test_mock_retrier_records_delay_cap() -> None:
    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.prepare_retry_method_return_value(value='done')

    assert retrier.retry(operation=operation, attempts=3, max_delay_seconds=2) == 'done'
    retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=3, max_delay_seconds=2)

    with assert_raises(
        expected_exception=AssertionError,
        match=escape(f"expected call not found.\nExpected: mock(operation={operation!r}, attempts=3, delay_seconds=0.0, max_delay_seconds=1, backoff=1.0, jitter=False, retry_on=<class 'Exception'>, on_retry=None, deadline=None)\n  Actual: mock(operation={operation!r}, attempts=3, delay_seconds=0.0, max_delay_seconds=2, backoff=1.0, jitter=False, retry_on=<class 'Exception'>, on_retry=None, deadline=None)"),  # noqa: E501
    ):  # fmt: skip
        retrier.assert_retry_method_was_called_once_with(operation=operation, attempts=3, max_delay_seconds=1)


@mark.unit_testing
def test_mock_retrier_retry_method_max_delay_seconds_negative_random_value() -> None:
    max_delay_seconds = FloatMother.negative()

    def operation() -> None:
        return None

    retrier = MockRetrier()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'MockRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be greater than or equal to zero.'),
    ):
        retrier.retry(operation=operation, attempts=1, max_delay_seconds=max_delay_seconds)

    retrier.assert_retry_method_was_not_called()


@mark.unit_testing
def test_mock_retrier_assert_retry_method_max_delay_seconds_negative_random_value() -> None:
    max_delay_seconds = FloatMother.negative()

    def operation() -> None:
        return None

    retrier = MockRetrier()

    with assert_raises(
        expected_exception=ValueError,
        match=escape(f'MockRetrier max_delay_seconds <<<{max_delay_seconds}>>> must be greater than or equal to zero.'),
    ):
        retrier.assert_retry_method_was_called_once_with(
            operation=operation,
            attempts=1,
            max_delay_seconds=max_delay_seconds,
        )

    retrier.assert_retry_method_was_not_called()


@mark.unit_testing
def test_mock_retrier_records_on_retry_and_deadline() -> None:
    hook_calls: list[RetryAttempt] = []
    deadline = MockDeadline(seconds=1, elapsed_seconds=1)

    def operation() -> str:
        return 'ignored'

    retrier = MockRetrier()
    retrier.prepare_retry_method_return_value(value='done')

    assert retrier.retry(operation=operation, attempts=3, on_retry=hook_calls.append, deadline=deadline) == 'done'
    retrier.assert_retry_method_was_called_once_with(
        operation=operation,
        attempts=3,
        on_retry=hook_calls.append,
        deadline=deadline,
    )
    assert hook_calls == []


@mark.unit_testing
def test_mock_retrier_retry_method_rejects_invalid_retry_on() -> None:
    with assert_raises(
        expected_exception=TypeError,
        match=r'MockRetrier retry_on <<<ValueError>>> must be an exception type or a tuple of exception types.',
    ):
        MockRetrier().retry(operation=lambda: None, attempts=1, retry_on='ValueError')  # type: ignore[ty:invalid-argument-type]
