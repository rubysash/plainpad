"""Put stored images into HTML as ``data:`` addresses.

Pictures a note links are local files. For mail they are packed into the
HTML; for the View tab only the formats the browser engine cannot show
are. A format that must change is sent through a PNG copy, made by the
GUI because it needs Qt. The stored file is never touched, and since a
stored name is a hash of the content, each copy is made only once.
"""

import base64
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from bs4 import BeautifulSoup

from plainpad.config import (
    BROWSER_IMAGE_EXTENSIONS,
    IMAGE_MIME_TYPES,
    MAIL_SAFE_IMAGE_EXTENSIONS,
    PNG_COPY_CACHE_LIMIT,
)
from plainpad.image_links import stored_image_name
from plainpad.image_sources import FILE_SCHEME
from plainpad.images import ImageStore

# Turns a picture's bytes into a PNG's, or None when it cannot.
PngCopy = Callable[[bytes], bytes | None]

PNG_MIME_TYPE = IMAGE_MIME_TYPES[".png"]
# An img tag's src attribute, in a page that is still text.
_IMG_SRC = re.compile(
    r"(<img\b[^>]*?\bsrc=)([\"'])(.*?)\2", re.IGNORECASE | re.DOTALL
)


def data_address(mime_type: str, data: bytes) -> str:
    """Return ``data`` as a ``data:`` address of the given type."""
    return f"data:{mime_type};base64,{base64.b64encode(data).decode()}"


class ImageEmbedder:
    """Replaces the addresses of stored images with their content."""

    def __init__(self, images: ImageStore) -> None:
        """Remember where the images are."""
        self._images = images
        self._copies: dict[tuple[PngCopy, str], bytes | None] = {}

    def png_of(self, name: str, png_copy: PngCopy) -> bytes | None:
        """Return the PNG copy of a stored image, made the first time.

        A stored file never changes, so a copy, or the failure to make
        one, holds for as long as the app runs. The oldest copy is let
        go once the limit is reached, so memory stays bounded.
        """
        key = (png_copy, name)
        if key not in self._copies:
            if len(self._copies) >= PNG_COPY_CACHE_LIMIT:
                del self._copies[next(iter(self._copies))]
            self._copies[key] = png_copy(self._images.read(name))
        return self._copies[key]

    def stored_name(self, address: str) -> str | None:
        """Return the stored image an address refers to, if any.

        A note links images relatively; the browser engine turns that
        into a ``file:`` address inside the images folder. Both count.
        """
        name = stored_image_name(address)
        if name is not None:
            return name
        parts = urlsplit(address)
        if parts.scheme.lower() != FILE_SCHEME:
            return None
        path = Path(url2pathname(parts.path))
        inside = path.parent.resolve() == self._images.folder.resolve()
        return path.name if inside else None

    def embed_for_mail(self, soup: BeautifulSoup, png_copy: PngCopy) -> None:
        """Embed every stored image so a mail program can show it.

        Formats mail programs accept go in as they are; the rest go in
        as a PNG copy, or keep their address if none can be made. Images
        on the web keep their address too.
        """
        for image in soup.find_all("img", src=True):
            name = self.existing_name(image["src"])
            if name is None:
                continue
            suffix = Path(name).suffix.lower()
            if suffix in MAIL_SAFE_IMAGE_EXTENSIONS:
                image["src"] = data_address(
                    IMAGE_MIME_TYPES[suffix], self._images.read(name)
                )
                continue
            converted = self.png_of(name, png_copy)
            if converted is not None:
                image["src"] = data_address(PNG_MIME_TYPE, converted)

    def inline_for_view(self, page_html: str, png_copy: PngCopy) -> str:
        """Swap images the View tab cannot show for PNG copies.

        Everything the browser engine reads is left linked, so the page
        is returned as it came when there is nothing to swap.
        """
        def swap(match: re.Match[str]) -> str:
            name = self.existing_name(match.group(3))
            if name is None:
                return match.group(0)
            if Path(name).suffix.lower() in BROWSER_IMAGE_EXTENSIONS:
                return match.group(0)
            converted = self.png_of(name, png_copy)
            if converted is None:
                return match.group(0)
            address = data_address(PNG_MIME_TYPE, converted)
            quote = match.group(2)
            return f"{match.group(1)}{quote}{address}{quote}"

        return _IMG_SRC.sub(swap, page_html)

    def existing_name(self, address: str) -> str | None:
        """Return the stored image an address names, if its file exists."""
        name = self.stored_name(address)
        if name is None or not self._images.exists(name):
            return None
        return name
