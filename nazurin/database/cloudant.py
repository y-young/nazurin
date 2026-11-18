from typing import Self

from cloudant.client import Cloudant as CloudantBase
from requests.adapters import HTTPAdapter

from nazurin.config import RETRIES, env
from nazurin.database import DatabaseDriver
from nazurin.utils.decorators import async_wrap

with env.prefixed("CLOUDANT_"):
    USERNAME = env.str("USER")
    APIKEY = env.str("APIKEY")
    DATABASE = env.str("DB", default="nazurin")


class Cloudant(DatabaseDriver):
    """Cloudant driver of IBM Cloud."""

    def __init__(self) -> None:
        """Connect to database."""
        self.client = CloudantBase.iam(
            USERNAME,
            APIKEY,
            timeout=5,
            adapter=HTTPAdapter(max_retries=RETRIES),
        )
        self.client.connect()
        self.db = self.client[DATABASE]
        self._partition: str | None = None
        self._document: str | None = None

    def collection(self, key: str) -> Self:
        self._partition = str(key)
        return self

    def document(self, key: str | int | None = None) -> Self:
        self._document = str(key)
        return self

    @async_wrap
    def get(self) -> dict | None:
        try:
            return self.db[self._id()]
        except KeyError:
            return None

    @async_wrap
    def exists(self) -> bool:
        return self._id() in self.db

    @async_wrap
    def insert(self, key: str | int | None, data: dict) -> None:
        self._document = str(key)
        data["_id"] = self._id()
        self.db.create_document(data)

    @async_wrap
    def update(self, data: dict) -> None:
        doc = self.db[self._id()]
        doc.update(data)
        doc.save()

    @async_wrap
    def delete(self) -> None:
        doc = self.db[self._id()]
        doc.delete()

    def _id(self) -> str:
        assert self._partition is not None
        assert self._document is not None
        return ":".join((self._partition, self._document))

    def __del__(self) -> None:
        """Disconnect from database."""
        self.client.disconnect()
