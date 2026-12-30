import shutil
import traceback
from textwrap import dedent

import aiofiles.os
from aiogram import flags
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandObject
from aiogram.types import ErrorEvent, Message
from aiohttp import ClientResponseError

from nazurin import config, dp
from nazurin.utils import logger
from nazurin.utils.decorators import Cache
from nazurin.utils.exceptions import InvalidCommandUsageError, NazurinError
from nazurin.utils.filters import IDFilter
from nazurin.utils.helpers import format_error


@dp.message_handler(Command("start"), description="Get help")
@flags.chat_action(ChatAction.TYPING)
async def start(message: Message) -> None:
    await show_help(message, None)


@dp.message_handler(
    Command("help"),
    args="[COMMAND]",
    description="Get help of all commands or a specific command",
)
@flags.chat_action(ChatAction.TYPING)
async def show_help(message: Message, command: CommandObject | None) -> None:
    if command and command.args:
        help_text = dp.commands.help(command.args)
        await message.reply(help_text or "Command not found.")
        return
    await message.reply(
        dedent(
            """
            小さな小さな賢将, can help you collect images from various sites.

            <b>Commands:</b>
            """,
        )
        + dp.commands.help_text()
        + dedent(
            """

            PS: Send a URL of supported sites to collect image(s)
            """,
        ),
    )


@dp.message_handler(Command("ping"), description="Pong")
async def ping(message: Message) -> None:
    await message.reply("Pong!")


@dp.message_handler(
    IDFilter(config.ADMIN_ID),
    Command("set_commands"),
    description="Set commands",
)
async def set_commands(message: Message) -> None:
    await dp.bot.set_my_commands(list(dp.commands.list()))
    await message.reply("Commands set successfully.")


@dp.message_handler(
    IDFilter(config.ADMIN_ID),
    Command("clear_cache"),
    description="Clear cache",
)
async def clear_cache(message: Message) -> None:
    try:
        if await aiofiles.os.path.exists(config.TEMP_DIR):
            shutil.rmtree(config.TEMP_DIR)
        Cache.clear()
        await message.reply("Cache cleared successfully.")
    except PermissionError:
        await message.reply("Permission denied.")
    except OSError as error:
        await message.reply(error.strerror or str(error))


@dp.error()
async def on_error(event: ErrorEvent) -> bool:
    update = event.update
    message = update.message
    if message is None:
        logger.opt(exception=event.exception).error(
            "Update {} caused an error without a message to reply to", update
        )
        return True
    try:
        raise event.exception
    except InvalidCommandUsageError as error:
        await message.reply(dp.commands.help(error.command) or error.msg)
    except ClientResponseError as error:
        traceback.print_exc()
        await message.reply(f"Response Error: {error.status} {error.message}")
    except NazurinError as error:
        await message.reply(error.msg)
    except TimeoutError:
        traceback.print_exc()
        await message.reply("Error: Timeout, please try again.")
    except Exception as error:
        logger.exception("Update {} caused {}: {}", update, type(error), error)
        await message.reply(f"Error: {format_error(error)}")

    return True


def main() -> None:
    dp.start()


if __name__ == "__main__":
    main()
