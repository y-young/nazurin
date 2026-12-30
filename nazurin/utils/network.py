import abc
import asyncio
import os
from collections.abc import AsyncGenerator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from types import TracebackType
from typing import Self

import aiofiles
import cloudscraper
from aiohttp import ClientSession, ClientTimeout, TCPConnector
from curl_cffi import BrowserTypeLiteral, ProxySpec
from curl_cffi.requests import AsyncSession as CurlSession
from curl_cffi.requests import Response as CurlResponse
from requests import Response as RequestsResponse
from requests import Session

from nazurin.config import DOWNLOAD_CHUNK_SIZE, PROXY, TIMEOUT, UA
from nazurin.utils.logging import logger


class NazurinRequestSession(AbstractAsyncContextManager):
    def __init__(
        self,
        cookies: dict | None = None,
        headers: dict | None = None,
        timeout: int = TIMEOUT,
        **kwargs,
    ) -> None:
        raise NotImplementedError

    async def __aenter__(self) -> Self:
        return self

    @abc.abstractmethod
    def get(self, *args, **kwargs) -> AbstractAsyncContextManager[object]:
        raise NotImplementedError

    @abc.abstractmethod
    async def download(self, url: str, destination: str | os.PathLike[str]) -> None:
        raise NotImplementedError


class Request(ClientSession, NazurinRequestSession):
    """
    Wrapped ClientSession with default user agent,
    timeout and proxy support.
    """

    def __init__(
        self,
        cookies: dict | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = TIMEOUT,
        **kwargs,
    ) -> None:
        headers = headers or {}
        headers.setdefault("User-Agent", UA)

        connector = None
        if PROXY:
            connector = TCPConnector(ssl=False)
        super().__init__(
            connector=connector,
            cookies=cookies,
            headers=headers,
            trust_env=True,
            timeout=ClientTimeout(total=timeout),
            **kwargs,
        )

    async def __aenter__(self) -> Self:
        await super().__aenter__()
        return self

    async def download(self, url: str, destination: str | os.PathLike[str]) -> None:
        async with self.get(url) as response:
            if not response.ok:
                logger.error("Download failed with status code {}", response.status)
                logger.info("Response: {}", await response.content.read())
                response.raise_for_status()
            async with aiofiles.open(destination, "wb") as f:
                async for chunk in response.content.iter_chunked(DOWNLOAD_CHUNK_SIZE):
                    await f.write(chunk)


class CurlRequest(CurlSession, NazurinRequestSession):
    """
    Wrapped curl_cffi AsyncSession to impersonate a browser,
    with timeout and proxy support.
    """

    def __init__(
        self,
        cookies: dict | None = None,
        headers: dict | None = None,
        timeout: int = TIMEOUT,
        **kwargs,
    ) -> None:
        self._cookies = cookies
        self._headers = headers
        self.timeout = timeout
        self._proxies: ProxySpec | None = (
            {"https": PROXY, "http": PROXY} if PROXY else None
        )
        super().__init__(**kwargs)

    async def __aenter__(self) -> Self:
        await super().__aenter__()
        return self

    @asynccontextmanager
    async def get(
        self,
        *args,
        impersonate: BrowserTypeLiteral = "chrome146",
        **kwargs,
    ) -> AsyncGenerator[CurlResponse, None]:
        yield await super().request(
            "GET",
            *args,
            cookies=self._cookies,
            headers=self._headers,
            timeout=self.timeout,
            impersonate=impersonate,
            proxies=self._proxies,
            **kwargs,
        )

    async def download(self, url: str, destination: str | os.PathLike[str]) -> None:
        async with self.get(url, stream=True) as response:
            if not response.ok:
                logger.error(
                    "Download failed with status code {}",
                    response.status_code,
                )
                logger.info("Response: {}", await response.acontent())
                response.raise_for_status()
            async with aiofiles.open(destination, "wb") as f:
                async for chunk in response.aiter_content():
                    await f.write(chunk)


class CloudScraperRequest(NazurinRequestSession):
    """
    Wrapped CloudScraper to pass CloudFlare checks,
    with timeout and proxy support.
    """

    def __init__(
        self,
        cookies: dict | None = None,
        headers: dict | None = None,
        timeout: int = TIMEOUT,
        **kwargs,
    ) -> None:
        proxies = {"https": PROXY, "http": PROXY} if PROXY else {}
        session = Session()
        session.cookies.update(cookies or {})
        session.headers.update(headers or {})
        session.proxies.update(proxies or {})
        self.timeout = timeout
        self.scraper = cloudscraper.create_scraper(sess=session, **kwargs)

    @asynccontextmanager
    async def get(
        self,
        *args,
        **kwargs,
    ) -> AsyncGenerator[RequestsResponse, None]:
        yield await asyncio.to_thread(
            self.scraper.get, *args, timeout=self.timeout, **kwargs
        )

    async def download(self, url: str, destination: str | os.PathLike[str]) -> None:
        async with self.get(url, stream=True) as response:
            if not response.ok:
                logger.error(
                    "Download failed with status code {}",
                    response.status_code,
                )
                logger.info("Response: {}", response.text)
                response.raise_for_status()
            async with aiofiles.open(destination, "wb") as f:
                for chunk in response.iter_content(DOWNLOAD_CHUNK_SIZE):
                    await f.write(chunk)

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.scraper.close()
