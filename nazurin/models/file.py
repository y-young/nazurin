import os
import pathlib
from dataclasses import dataclass, field
from uuid import uuid4

import aiofiles
import aiofiles.os

from nazurin.config import STORAGE_DIR, TEMP_DIR
from nazurin.utils import logger
from nazurin.utils.decorators import network_retry
from nazurin.utils.exceptions import NazurinError
from nazurin.utils.helpers import (
    ensure_existence_async,
    sanitize_filename,
    sanitize_path,
)
from nazurin.utils.network import NazurinRequestSession


@dataclass
class File:
    name: str
    url: str | None = None
    _destination: str | pathlib.PurePath = ""
    _local_dir: str = field(
        default=TEMP_DIR,
        kw_only=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        self.name = sanitize_filename(self.name)

    @property
    def path(self) -> str:
        """
        Path to the file in temporary directory.
        """
        return os.path.join(self._local_dir, self.name)

    @property
    def local_dir(self) -> str:
        """Local directory containing the file, without the file name."""
        return self._local_dir

    @local_dir.setter
    def local_dir(self, value: str | os.PathLike[str]) -> None:
        self._local_dir = os.fspath(value)

    @property
    def destination(self) -> pathlib.Path:
        """
        Destination directory in storage, without file name,
        as relative path to `STORAGE_DIR` (should not begin with `/`),
        e.g. `Pixiv/Artist`.
        """
        return pathlib.Path(STORAGE_DIR, self._destination)

    @destination.setter
    def destination(self, value: str | os.PathLike[str]) -> None:
        self._destination = sanitize_path(value)

    async def size(self) -> int | None:
        """
        Get file size in bytes
        """

        if await aiofiles.os.path.exists(self.path):
            stat = await aiofiles.os.stat(self.path)
            return stat.st_size
        return None

    async def exists(self) -> bool:
        return (
            await aiofiles.os.path.exists(self.path)
            and (await aiofiles.os.stat(self.path)).st_size != 0
        )

    @network_retry
    async def download(self, session: NazurinRequestSession) -> int | None:
        if await self.exists():
            logger.info("File {} already exists", self.path)
            return await self.size()
        if self.url is None:
            raise NazurinError("Cannot download file without a URL.")
        await ensure_existence_async(os.path.dirname(self.path) or TEMP_DIR)
        logger.info("Downloading {} to {}...", self.url, self.path)
        # Download to a temporary file first, otherwise a partial file left by
        # an interrupted download will be regarded as already downloaded on retry
        temp_path = os.path.join(self.local_dir, f"{uuid4().hex}.tmp")
        try:
            await session.download(self.url, temp_path)
            await aiofiles.os.replace(temp_path, self.path)
        finally:
            if await aiofiles.os.path.exists(temp_path):
                await aiofiles.os.remove(temp_path)
        size = await self.size()
        logger.info("Downloaded to {}, size = {}", self.path, size)
        return size
