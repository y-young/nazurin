"""Nazurin database drivers and database manager."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Self

from nazurin.config import DATABASE

if TYPE_CHECKING:
    from collections.abc import Callable


class Database:
    """Nazurin database manager."""

    def __init__(self) -> None:
        """Dynamically load all database drivers."""
        module = importlib.import_module("nazurin.database." + DATABASE.lower())
        self.driver: Callable[..., DatabaseDriver] = getattr(module, DATABASE)


class DatabaseDriver:
    def collection(self, key: str) -> Self:
        raise NotImplementedError

    def document(self, key: str | int) -> Self:
        raise NotImplementedError

    async def get(self) -> dict | None:
        raise NotImplementedError

    async def exists(self) -> bool:
        raise NotImplementedError

    async def insert(self, key: str | int, data: dict) -> None:
        """Insert a new document, raising AlreadyExistsError for duplicate keys.

        Return only when the database acknowledges the insert.
        """
        raise NotImplementedError

    async def update(self, data: dict) -> None:
        raise NotImplementedError

    async def delete(self) -> None:
        raise NotImplementedError
