from dataclasses import dataclass

from multidict import CIMultiDict

from nazurin.models import Illust, Image


def post_url(post_id: int | str) -> str:
    return f"https://gelbooru.com/index.php?page=post&s=view&id={post_id}"


@dataclass(kw_only=True)
class GelbooruImage(Image):
    referer: str

    async def size(self, **kwargs) -> int | None:
        headers = CIMultiDict(kwargs.pop("headers", None) or {})
        headers["Referer"] = self.referer
        return await super().size(headers=headers, **kwargs)


class GelbooruIllust(Illust):
    async def download(self, **kwargs) -> None:
        headers = CIMultiDict(kwargs.pop("headers", None) or {})
        headers["Referer"] = post_url(self.id)
        await super().download(headers=headers, **kwargs)
