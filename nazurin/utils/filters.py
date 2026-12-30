from aiogram.filters.base import Filter
from aiogram.types import Message

from .helpers import get_urls_from_message


class URLFilter(Filter):
    # aiogram types __call__ as a writable attribute instead of an overridable method.
    async def __call__(self, message: Message) -> bool | dict[str, list[str]]:  # ty: ignore[incompatible-mutable-override]
        urls = get_urls_from_message(message)
        if urls:
            return {"urls": urls}
        return False


class IDFilter(Filter):
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id

    # aiogram types __call__ as a writable attribute instead of an overridable method.
    async def __call__(self, message: Message) -> bool:  # ty: ignore[incompatible-mutable-override]
        return message.from_user is not None and message.from_user.id == self.user_id
