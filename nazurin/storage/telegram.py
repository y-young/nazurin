from humanize import naturalsize

from nazurin import bot
from nazurin.config import MAX_PARALLEL_UPLOAD, env
from nazurin.models import File
from nazurin.storage import StorageDriver
from nazurin.utils import logger
from nazurin.utils.exceptions import NazurinError
from nazurin.utils.helpers import run_in_pool

ALBUM_ID = env.int("ALBUM_ID")


class Telegram(StorageDriver):
    async def store(self, files: list[File]) -> None:
        uploads: list[File] = []
        for file in files:
            size = await file.size()
            if size is None:
                raise NazurinError(f"Cannot upload missing file: {file.path}")
            if size > 50 * 1024 * 1024:
                # Telegram bot currently only supports files up to 50MB
                # https://core.telegram.org/bots/api#senddocument
                logger.warning(
                    "File {} exceeds size limit ({}) and won't be save to Telegram",
                    file.name,
                    naturalsize(size, binary=True),
                )
                continue
            uploads.append(file)
        tasks = [bot.send_doc(file, chat_id=ALBUM_ID) for file in uploads]
        await run_in_pool(tasks, MAX_PARALLEL_UPLOAD)
