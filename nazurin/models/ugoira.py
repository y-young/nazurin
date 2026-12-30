from dataclasses import dataclass

from .caption import Caption
from .file import File
from .illust import Illust


@dataclass(init=False)
class Ugoira(Illust):
    video: File

    def __init__(
        self,
        id: int | str,
        video: File,
        caption: Caption | None = None,
        metadata: dict | None = None,
        files: list[File] | None = None,
    ) -> None:
        super().__init__(id)
        self.video = video
        self.caption = caption or Caption()
        self.metadata = metadata if metadata is not None else {}
        self.files = files or []

    @property
    def all_files(self) -> list[File]:
        return [self.video, *self.files]

    def has_image(self) -> bool:
        return self.video is not None
