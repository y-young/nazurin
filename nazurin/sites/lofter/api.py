import json
import os
import re
from datetime import UTC, datetime
from http import HTTPStatus

from bs4 import BeautifulSoup, Tag

from nazurin.models import Caption, Illust, Image
from nazurin.utils import Request
from nazurin.utils.decorators import network_retry
from nazurin.utils.exceptions import NazurinError

from .config import DESTINATION, FILENAME


class Lofter:
    API = "https://api.lofter.com/oldapi/post/detail.api"
    UA = "LOFTER/8.1.12 (iPhone; iOS 18.3.1; Scale/3.00)"

    @network_retry
    async def get_post(self, username: str, permalink: str) -> dict:
        """Fetch a post."""
        (blog_id, post_id) = await self.get_real_id(username, permalink)
        async with (
            Request(headers={"User-Agent": self.UA}) as request,
            request.post(
                self.API,
                data={
                    "targetblogid": blog_id,
                    "postid": post_id,
                },
            ) as response,
        ):
            response.raise_for_status()

            data = await response.json()
            if data["meta"]["status"] != HTTPStatus.OK:
                raise NazurinError(data["meta"]["msg"])

            post = data["response"]["posts"][0]["post"]
            return post

    async def fetch(self, username: str, permalink: str) -> Illust:
        post = await self.get_post(username, permalink)
        imgs = self.get_images(post)
        caption = Caption(
            {
                "author": post["blogInfo"]["blogNickName"]
                + " #"
                + post["blogInfo"]["blogName"],
                "url": post["blogPageUrl"],
                "tags": " ".join(["#" + tag for tag in post["tagList"]]),
            },
        )
        return Illust(int(post["id"]), imgs, caption, post)

    @staticmethod
    def get_images(post: dict) -> list[Image]:
        """Get images from post."""
        if "photoLinks" not in post:
            raise NazurinError("No images found")

        photos = json.loads(post["photoLinks"])
        imgs = []
        for index, photo in enumerate(photos):
            url = photo["raw"]
            filename = os.path.basename(url)
            destination, filename = Lofter.get_storage_dest(post, filename, index)
            imgs.append(
                Image(
                    filename,
                    url,
                    destination,
                    thumbnail=photo["orign"],
                    width=photo.get("rw", photo.get("ow", 0)),
                    height=photo.get("rh", photo.get("oh", 0)),
                ),
            )
        return imgs

    @staticmethod
    def get_storage_dest(post: dict, filename: str, index: int) -> tuple[str, str]:
        """
        Format destination and filename.
        """

        publish_time = datetime.fromtimestamp(
            post["publishTime"] / 1000,
            tz=UTC,
        )
        filename, extension = os.path.splitext(filename)
        context = {
            **post,
            # Default filename, without extension
            "filename": filename,
            "publishTime": publish_time,
            "extension": extension,
            "index": index,
            "blogName": post["blogInfo"]["blogName"],
            "nickName": post["blogInfo"]["blogNickName"],
        }
        filename = FILENAME.format_map(context)
        return (DESTINATION.format_map(context), filename + extension)

    @network_retry
    async def get_real_id(self, username: str, post_id: str) -> tuple[int, int]:
        """Get real numeric blog ID and post ID."""
        api = f"https://{username}.lofter.com/post/{post_id}"
        headers = {
            "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_3_1 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "FxiOS/135 Mobile/15E148 Version/15.0",
        }

        async with Request(headers=headers) as request, request.get(api) as response:
            if response.status == HTTPStatus.NOT_FOUND:
                raise NazurinError("Post not found")
            response.raise_for_status()

            response_text = await response.text()
            soup = BeautifulSoup(response_text, "html.parser")
            script_tag = soup.find(
                "script", string=re.compile("window.__initialize_data__")
            )
            if not isinstance(script_tag, Tag) or script_tag.string is None:
                raise NazurinError("Failed to get real post ID")
            script_content = script_tag.string
            match = re.search(
                r"window\.__initialize_data__\s*=\s*({.*});?", script_content, re.DOTALL
            )
            if not match:
                raise NazurinError("Failed to get real post ID")
            json_str = match.group(1)
            data = json.loads(json_str)
            post_view = data["postData"]["data"]["postData"]["postView"]
            post_id = post_view["id"]
            blog_id = post_view["blogId"]
            return (blog_id, post_id)
