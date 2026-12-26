"""
Controllable mock asynchronous deadline for deterministic tests.
"""

from sys import version_info

if version_info >= (3, 12):
    from typing import Self, override  # pragma: no cover
else:
    from typing_extensions import Self, override  # pragma: no cover

from types import TracebackType

from clock_pattern.deadlines.models import DeadlineAsync
from clock_pattern.deadlines.testing.mock_deadline import MockDeadline


class MockDeadlineAsync(MockDeadline, DeadlineAsync):
    """
    Test double for `DeadlineAsync` with explicitly controlled elapsed seconds.

    It shares the state, `advance()` and assertion helpers of `MockDeadline` and adds `async with` support.

    Example:
    ```python
    from clock_pattern.deadlines.testing import MockDeadlineAsync

    deadline = MockDeadlineAsync(seconds=2)
    async with deadline:
        deadline.advance(seconds=1)

    print(deadline.remaining_seconds)
    # >>> 1.0
    ```
    """

    @override
    async def __aenter__(self) -> Self:
        """
        Return this active mock deadline when entering an asynchronous context manager.

        Raises:
            TimeoutExpiredError: If the mock deadline already expired.

        Returns:
            Self: This mock deadline instance.

        Example:
        ```python
        from clock_pattern.deadlines.testing import MockDeadlineAsync

        async with MockDeadlineAsync(seconds=1) as deadline:
            print(deadline.remaining_seconds)
        # >>> 1.0
        ```
        """
        self.raise_if_expired()
        return self

    @override
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """
        Raise if the mock deadline expired while a successful block ran.

        Args:
            exc_type (type[BaseException] | None): Exception type raised by the managed block, if any.
            exc_value (BaseException | None): Exception raised by the managed block, if any.
            traceback (TracebackType | None): Traceback raised by the managed block, if any.

        Raises:
            TimeoutExpiredError: If the mock deadline expired.

        Returns:
            bool | None: `None`, so exceptions from the managed block are not suppressed.

        Example:
        ```python
        from clock_pattern.deadlines.testing import MockDeadlineAsync

        async with MockDeadlineAsync(seconds=1):
            pass
        ```
        """
        return self.__exit__(exc_type, exc_value, traceback)
