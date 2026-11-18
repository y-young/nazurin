from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from nazurin import bot, dp
from nazurin.utils.exceptions import InvalidCommandUsageError

from .api import Zerochan

api = Zerochan()


@dp.message_handler(
    Command("zerochan"),
    args="POST_ID",
    description="View Zerochan post",
)
async def zerochan_view(message: Message, command: CommandObject) -> None:
    if command.args is None:
        raise InvalidCommandUsageError("zerochan")
    try:
        post_id = int(command.args)
    except ValueError as error:
        raise InvalidCommandUsageError("zerochan") from error
    if post_id < 0:
        await message.reply("Invalid post id!")
        return
    illust = await api.view(post_id)
    await bot.send_illust(illust, message)


@dp.message_handler(
    Command("zerochan_download"),
    args="POST_ID",
    description="Download Zerochan post",
)
async def zerochan_download(message: Message, command: CommandObject) -> None:
    if command.args is None:
        raise InvalidCommandUsageError("zerochan_download")
    try:
        post_id = int(command.args)
    except ValueError as error:
        raise InvalidCommandUsageError("zerochan_download") from error
    if post_id <= 0:
        await message.reply("Invalid post id!")
        return
    illust = await api.view(post_id)
    await illust.download()
    await bot.send_docs(illust, message)
