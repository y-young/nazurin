import os
from http import HTTPStatus
from typing import Any
from urllib.parse import urlparse

from nazurin.models import Caption, Illust, Image
from nazurin.utils import Request
from nazurin.utils.exceptions import NazurinError
from nazurin.utils.helpers import fromasctimeformat

from .config import API_KEY, DESTINATION, FILENAME, USER_ID
from .models import GelbooruIllust, GelbooruImage, post_url


class Gelbooru:
    async def get_post(self, post_id: int) -> dict[str, Any]:
        """Fetch an post."""
        api = (
            "https://gelbooru.com/index.php?page=dapi&s=post&q=index&json=1&id="
            + str(post_id)
        )
        if API_KEY and USER_ID:
            api += f"&api_key={API_KEY}&user_id={USER_ID}"
        async with Request() as request, request.get(api) as response:
            if response.status == HTTPStatus.UNAUTHORIZED and not (API_KEY and USER_ID):
                raise NazurinError(
                    "Gelbooru API returned 401 error, you need to set API_KEY "
                    "and USER_ID to access this post."
                )
            response.raise_for_status()
            response_json = await response.json()
            if "post" not in response_json:
                raise NazurinError("Post not found")
            post = response_json["post"][0]
            return post

    async def fetch(self, post_id: int) -> Illust:
        post = await self.get_post(post_id)
        imgs = self.get_images(post)
        caption = self.build_caption(post)
        return GelbooruIllust(int(post_id), imgs, caption, post)

    def get_images(self, post: dict[str, Any]) -> list[Image]:
        """Get images from post."""
        url = post["file_url"]
        imgs = []
        destination, filename = self.get_storage_dest(post)
        imgs.append(
            GelbooruImage(
                filename,
                url,
                destination,
                self.get_thumbnail(post),
                width=post["width"],
                height=post["height"],
                referer=post_url(post["id"]),
            ),
        )
        return imgs

    @staticmethod
    def get_storage_dest(post: dict) -> tuple[str, str]:
        """
        Format destination and filename.
        """

        created_at = fromasctimeformat(post["created_at"])
        filename, extension = os.path.splitext(post["image"])
        context = {
            **post,
            # Default filename (MD5), without extension
            "filename": filename,
            "created_at": created_at,
            "extension": extension,
        }
        filename = FILENAME.format_map(context)
        return (DESTINATION.format_map(context), filename + extension)

    @staticmethod
    def build_caption(post: dict[str, Any]) -> Caption:
        tags = post["tags"].split(" ")
        tag_string = ""
        for tag in tags:
            tag_string += "#" + tag + " "
        return Caption(
            {
                "title": post["title"],
                "source": post["source"],
                "url": post_url(post["id"]),
                "tags": tag_string,
            },
        )

    @staticmethod
    def get_thumbnail(post: dict[str, Any]) -> str | None:
        """
        Get thumbnail URL from post['file_url'].
        eg:
        https://img3.gelbooru.com/images/a1/b2/12ab34cd56ef7890ab12cd34ef567890.jpg ->
        https://img3.gelbooru.com/samples/a1/b2/sample_12ab34cd56ef7890ab12cd34ef567890.jpg
        """

        if post["sample"] != 1:
            return None
        url = urlparse(post["file_url"])
        return (
            f"{url.scheme}://{url.netloc}/samples/"
            f"{post['directory']}/sample_{post['image']}"
        )
