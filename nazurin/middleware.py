from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject, Update

from nazurin import config
from nazurin.utils import logger


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if config.IS_PUBLIC:
            return await handler(event, data)
        if not isinstance(event, Update) or event.message is None:
            return None
        message = event.message
        user = message.from_user
        allowed_chats = config.ALLOW_ID + config.ALLOW_GROUP + [config.ADMIN_ID]
        if message.chat.id in allowed_chats or (
            user is not None
            and (
                user.id in [*config.ALLOW_ID, config.ADMIN_ID]
                or user.username in config.ALLOW_USERNAME
            )
        ):
            return await handler(event, data)
        return None


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message):
            logger.info(
                "Message {}: {}",
                event.message_id,
                event.text or event.caption,
            )
        return await handler(event, data)
