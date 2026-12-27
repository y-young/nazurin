from __future__ import annotations

import json
from typing import TYPE_CHECKING, Self

import firebase_admin
from firebase_admin import credentials, firestore_async
from google.api_core.exceptions import Aborted, Conflict

from nazurin.config import env
from nazurin.database import DatabaseDriver
from nazurin.utils.exceptions import AlreadyExistsError

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from google.cloud.firestore import AsyncClient
    from google.cloud.firestore_v1.async_collection import AsyncCollectionReference
    from google.cloud.firestore_v1.async_document import AsyncDocumentReference


class Firebase(DatabaseDriver):
    """Firestore driver of Firebase."""

    db: AsyncClient

    def __init__(self) -> None:
        """Load credentials and initialize Firebase app."""
        cert = env.str("GOOGLE_APPLICATION_CREDENTIALS")
        if cert.startswith("{"):
            cert = json.loads(cert)
        cred = credentials.Certificate(cert)
        if len(firebase_admin._apps) == 0:
            firebase_admin.initialize_app(cred)
        self.db = firestore_async.client()
        self._collection: AsyncCollectionReference | None = None
        self._document: AsyncDocumentReference | None = None

    def collection(self, key: str) -> Self:
        self._collection = self.db.collection(str(key))
        return self

    def document(self, key: str | int) -> Self:
        assert self._collection is not None
        self._document = self._collection.document(str(key))
        return self

    async def list(
        self, page_size: int | None = None
    ) -> AsyncGenerator[AsyncDocumentReference, None]:
        assert self._collection is not None
        return self._collection.list_documents(page_size)

    async def get(self) -> dict | None:
        assert self._document is not None
        document = await self._document.get()
        return document.to_dict()

    async def exists(self) -> bool:
        assert self._document is not None
        document = await self._document.get()
        return document.exists

    async def insert(self, key: str | int, data: dict) -> None:
        assert self._collection is not None
        try:
            await self._collection.document(str(key)).create(data)
        except Aborted:
            # Firestore also classifies aborted transactions as conflicts.
            raise
        except Conflict as error:
            raise AlreadyExistsError from error

    async def update(self, data: dict) -> None:
        assert self._document is not None
        await self._document.update(data)

    async def delete(self) -> None:
        assert self._document is not None
        await self._document.delete()
