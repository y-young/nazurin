from dataclasses import dataclass, field

from nazurin.models import Illust, Image


@dataclass
class WeiboImage(Image):
    referer: str = field(kw_only=True)

    async def size(self, **kwargs) -> int | None:
        return await super().size(headers={"Referer": self.referer}, **kwargs)


@dataclass
class WeiboIllust(Illust):
    referer: str = field(kw_only=True)

    async def download(self, **kwargs) -> None:
        await super().download(headers={"Referer": self.referer}, **kwargs)
