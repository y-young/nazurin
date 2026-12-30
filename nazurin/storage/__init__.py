"""Nazurin storage drivers and storage manager."""

import asyncio
import importlib
from abc import abstractmethod
from typing import ClassVar, Protocol

from nazurin.config import STORAGE
from nazurin.models import File, Illust
from nazurin.utils import logger


class StorageDriver(Protocol):
    """Shared interface for storage backends."""

    @abstractmethod
    async def store(self, files: list[File]) -> None: ...


class Storage:
    """Storage manager."""

    disks: ClassVar[list[StorageDriver]] = []

    def load(self) -> None:
        """Dynamically load all storage drivers."""
        for driver_name in STORAGE:
            module = importlib.import_module("nazurin.storage." + driver_name.lower())
            driver: type[StorageDriver] = getattr(module, driver_name)
            self.disks.append(driver())
        logger.info("Loaded {} storage(s), using: {}", len(self.disks), STORAGE)

    async def store(self, illust: Illust) -> None:
        tasks = [disk.store(illust.all_files) for disk in self.disks]
        await asyncio.gather(*tasks)
        logger.info("Storage completed")
