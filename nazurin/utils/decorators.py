from __future__ import annotations

import asyncio
import functools
import inspect
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Concatenate,
    ParamSpec,
    Protocol,
    TypeVar,
    cast,
    overload,
)

import tenacity
from aiogram.exceptions import TelegramRetryAfter
from aiohttp import ClientError, ClientResponseError
from async_lru import alru_cache
from tenacity import retry_if_exception, stop_after_attempt, wait_exponential

from nazurin import config
from nazurin.utils import logger

if TYPE_CHECKING:
    from types import CoroutineType

AsyncFunction = TypeVar("AsyncFunction", bound=Callable[..., Coroutine[Any, Any, Any]])
P = ParamSpec("P")
BoundP = ParamSpec("BoundP")
R = TypeVar("R")
R_co = TypeVar("R_co", covariant=True)
T = TypeVar("T")


def after_log(retry_state: tenacity.RetryCallState) -> None:
    assert retry_state.outcome is not None
    assert retry_state.fn is not None
    # Set frame depth to get the real caller
    logger.opt(depth=3).info(
        "{} during {} execution, {} of {} attempted.",
        repr(retry_state.outcome.exception()),
        tenacity._utils.get_callback_name(retry_state.fn),
        retry_state.attempt_number,
        config.RETRIES,
    )


def exception_predicate(exception: BaseException) -> bool:
    """Predicate to check if we should retry when an exception occurs."""
    if not isinstance(exception, ClientError | asyncio.exceptions.TimeoutError):
        return False
    if isinstance(exception, ClientResponseError):
        return exception.status in [408, 429, 500, 502, 503, 504]
    return True


network_retry = tenacity.retry(
    reraise=True,
    stop=stop_after_attempt(config.RETRIES),
    after=after_log,
    retry=retry_if_exception(exception_predicate),
    wait=wait_exponential(multiplier=1, max=8),
)


def async_wrap(func: Callable[P, R]) -> Callable[P, CoroutineType[Any, Any, R]]:
    """Transform a synchronous function to an asynchronous one."""

    @wraps(func)
    async def run(*args: P.args, **kwargs: P.kwargs) -> R:
        return await asyncio.to_thread(func, *args, **kwargs)

    return run


def retry_after(func: AsyncFunction) -> AsyncFunction:
    """Retry after hitting flood limit."""

    @wraps(func)
    async def decorator(*args, **kwargs) -> Any:
        while True:
            try:
                result = await func(*args, **kwargs)
                return result
            except TelegramRetryAfter as error:
                logger.opt(depth=1).warning(
                    "Hit flood limit, retry after {} seconds",
                    error.retry_after + 1,
                )
                await asyncio.sleep(error.retry_after + 1)

    # Preserve the original function type, including method descriptor binding.
    return cast("AsyncFunction", decorator)


class ClearableCache(Protocol):
    def cache_clear(self) -> None: ...


class CachedCallable(ClearableCache, Protocol[P, R_co]):
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R_co: ...


class CachedDescriptor(CachedCallable[P, R_co], Protocol[P, R_co]):
    @overload
    def __get__(
        self, instance: None, owner: type | None = None
    ) -> CachedCallable[P, R_co]: ...

    @overload
    def __get__(
        self: CachedDescriptor[Concatenate[T, BoundP], R_co],
        instance: T,
        owner: type[T] | None = None,
    ) -> CachedCallable[BoundP, R_co]: ...


class AsyncCachedCallable(
    CachedCallable[P, Coroutine[Any, Any, R_co]], Protocol[P, R_co]
):
    def cache_invalidate(self, *args: P.args, **kwargs: P.kwargs) -> bool: ...


class AsyncCachedDescriptor(AsyncCachedCallable[P, R_co], Protocol[P, R_co]):
    @overload
    def __get__(
        self, instance: None, owner: type | None = None
    ) -> AsyncCachedCallable[P, R_co]: ...

    @overload
    def __get__(
        self: AsyncCachedDescriptor[Concatenate[T, BoundP], R_co],
        instance: T,
        owner: type[T] | None = None,
    ) -> AsyncCachedCallable[BoundP, R_co]: ...


class CacheDecorator(Protocol):
    @overload
    def __call__(
        self, func: Callable[P, Coroutine[Any, Any, R]], /
    ) -> AsyncCachedDescriptor[P, R]: ...

    @overload
    def __call__(self, func: Callable[P, R], /) -> CachedDescriptor[P, R]: ...


class Cache:
    cached_functions: ClassVar[list[ClearableCache]] = []

    @staticmethod
    def lru(*args, **kwargs) -> CacheDecorator:
        """Least-recently-used cache decorator."""

        def decorator(func: Callable[..., Any]) -> ClearableCache:
            if inspect.iscoroutinefunction(func):
                cached = alru_cache(*args, **kwargs)(func)
            else:
                cached = functools.lru_cache(*args, **kwargs)(func)
            Cache.cached_functions.append(cached)
            return cached

        # The backends preserve call signatures and expose different cache APIs.
        return cast("CacheDecorator", decorator)

    @staticmethod
    def clear() -> None:
        for func in Cache.cached_functions:
            func.cache_clear()
