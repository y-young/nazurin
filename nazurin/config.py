import enum
import hashlib
from os import path

from dotenv import load_dotenv
from environs import Env

env = Env()
# Export .env values for clients that discover proxies from the environment.
# Existing environment variables take precedence.
load_dotenv(override=False)

ENV: str = env.str("ENV", default="production")
TOKEN: str = env.str("TOKEN")

# Webhook url, eg: https://xxx.fly.dev/, should end with '/'
WEBHOOK_URL: str | None = env.str("WEBHOOK_URL", default=None)
WEBHOOK_PATH: str = "/webhook"
WEBHOOK_SECRET: str = hashlib.sha256(TOKEN.encode()).hexdigest()
HOST: str = env.str("HOST", default="0.0.0.0")
# Port is automatically set if on Heroku or fly.io
PORT: int = env.int("PORT", default=80)

STORAGE: list[str] = env.list("STORAGE", subcast=str, default=["Local"])
STORAGE_DIR: str = env.str("STORAGE_DIR", default="Pictures")

DATABASE: str = env.str("DATABASE", default="Local")
# Nazurin data collection in database
NAZURIN_DATA: str = "nazurin"
# Ignored items in image caption
CAPTION_IGNORE: list[str] = env.list("CAPTION_IGNORE", subcast=str, default=[])

GALLERY_ID: int | None = env.int("GALLERY_ID", default=None)

ADMIN_ID: int = env.int("ADMIN_ID")
IS_PUBLIC: bool = env.bool("IS_PUBLIC", default=False)
# If IS_PUBLIC is True, the following items will be ignored
ALLOW_ID: list[int] = env.list("ALLOW_ID", subcast=int, default=[])
ALLOW_USERNAME: list[str] = env.list("ALLOW_USERNAME", subcast=str, default=[])
ALLOW_GROUP: list[int] = env.list("ALLOW_GROUP", subcast=int, default=[])

RETRIES: int = env.int("RETRIES", default=5)
TIMEOUT: int = env.int("TIMEOUT", default=20)
DOWNLOAD_CHUNK_SIZE: int = env.int("DOWNLOAD_CHUNK_SIZE", default=4096)
MAX_PARALLEL_DOWNLOAD: int = env.int("MAX_PARALLEL_DOWNLOAD", default=5)
MAX_PARALLEL_UPLOAD: int = env.int("MAX_PARALLEL_UPLOAD", default=5)
PROXY: str | None = env.str("HTTP_PROXY", default=None)
UA: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/141.0.0.0 Safari/537.36"
)

# Local directory to store database and temporary files
DATA_DIR: str = "data"
TEMP_DIR: str = path.join(DATA_DIR, "temp")
CLEANUP_INTERVAL: int = env.int("CLEANUP_INTERVAL", default=7)
ACCESS_LOG_FORMAT: str = '%a "%r" %s %b "%{Referer}i" "%{User-Agent}i"'
LOG_LEVEL: int = env.log_level("LOG_LEVEL", default="INFO")


class FeedbackType(enum.StrEnum):
    REPLY = "reply"
    REACTION = "reaction"
    BOTH = "both"


FEEDBACK_TYPE: FeedbackType = env.enum(
    "FEEDBACK_TYPE",
    default=FeedbackType.REPLY,
    enum=FeedbackType,
    by_value=True,
)
