from enum import Enum

from nazurin.config import env


class PixivPrivacy(Enum):
    PUBLIC = "public"
    PRIVATE = "private"


PRIORITY = 10

COLLECTION = "pixiv"
DOCUMENT = "pixiv"
DEFAULT_FILENAME = "{id}_p{page} - {title} - {user[name]}({user[id]})"

with env.prefixed("PIXIV_"):
    REFRESH_TOKEN: str = env.str("TOKEN", default=None)

    IMG_PROXY: str = env.str("MIRROR", default="i.pximg.net")
    TRANSLATION: str = env.str("TRANSLATION", default=None)
    BOOKMARK_PRIVACY: PixivPrivacy = env.enum(
        "BOOKMARK_PRIVACY",
        enum=PixivPrivacy,
        default=PixivPrivacy.PUBLIC,
        by_value=True,
    )

    with env.prefixed("FILE_"):
        DESTINATION: str = env.str("PATH", default="Pixiv")
        FILENAME: str = env.str("NAME", default=DEFAULT_FILENAME)

HEADERS = {"Referer": "https://app-api.pixiv.net/"}
