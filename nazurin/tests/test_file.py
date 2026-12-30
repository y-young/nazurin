import asyncio
from os import PathLike
from pathlib import Path
from typing import Never

import aiofiles
import pytest
from aiohttp import ClientPayloadError

from nazurin.models import File
from nazurin.utils.network import NazurinRequestSession

CONTENT = b"complete content"


class StubSession(NazurinRequestSession):
    """Session whose first `failures` downloads are interrupted halfway."""

    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.attempts = 0

    async def __aexit__(self, *args) -> None:
        pass

    def get(self, *args, **kwargs) -> Never:
        raise AssertionError("Unexpected network request")

    async def download(self, url: str, destination: str | PathLike[str]) -> None:
        self.attempts += 1
        interrupted = self.attempts <= self.failures
        async with aiofiles.open(destination, "wb") as f:
            await f.write(CONTENT[:8] if interrupted else CONTENT)
        if interrupted:
            raise ClientPayloadError


@pytest.fixture
def file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> File:
    # Don't wait between retries
    monkeypatch.setattr(
        "nazurin.models.file.File.download.retry.sleep",
        lambda _: asyncio.sleep(0),
    )
    return File("video.mp4", "https://example.com/video.mp4", _local_dir=str(tmp_path))


def test_interrupted_download_is_retried(file: File, tmp_path: Path) -> None:
    session = StubSession(failures=1)

    assert asyncio.run(file.download(session)) == len(CONTENT)
    assert session.attempts == session.failures + 1
    assert [path.name for path in tmp_path.iterdir()] == ["video.mp4"]
    assert (tmp_path / "video.mp4").read_bytes() == CONTENT


def test_failed_download_leaves_no_partial_file(file: File, tmp_path: Path) -> None:
    with pytest.raises(ClientPayloadError):
        asyncio.run(file.download(StubSession(failures=100)))
    assert list(tmp_path.iterdir()) == []

    # Collecting the same link again should download the whole file
    assert asyncio.run(file.download(StubSession(failures=0))) == len(CONTENT)
