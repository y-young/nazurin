from os import path
from typing import Self

from tinydb import Query, TinyDB

from nazurin.config import DATA_DIR
from nazurin.database import DatabaseDriver
from nazurin.utils.exceptions import AlreadyExistsError, NazurinError
from nazurin.utils.helpers import ensure_existence


class Local(DatabaseDriver):
    """Local database driver using TinyDB."""

    def __init__(self) -> None:
        ensure_existence(DATA_DIR)
        self.db: TinyDB | None = None
        self._key: str | int | None = None

    def collection(self, key: str) -> Self:
        self.db = TinyDB(path.join(DATA_DIR, key + ".json"))
        return self

    def document(self, key: str | int) -> Self:
        self._key = key
        return self

    async def get(self) -> dict | None:
        assert self.db is not None
        document = Query()
        result = self.db.search(document.key == self._key)
        if result:
            return result[0]
        return None

    async def exists(self) -> bool:
        assert self.db is not None
        document = Query()
        return self.db.contains(document.key == self._key)

    async def insert(self, key: str | int, data: dict) -> None:
        assert self.db is not None
        if self.db.contains(Query().key == key):
            raise AlreadyExistsError
        data["key"] = key
        self.db.insert(data)

    async def update(self, data: dict) -> None:
        assert self.db is not None
        document = Query()
        updated_ids = self.db.update(data, document.key == self._key)
        if not updated_ids:
            raise NazurinError("Document not found.")

    async def delete(self) -> None:
        assert self.db is not None
        document = Query()
        self.db.remove(document.key == self._key)
