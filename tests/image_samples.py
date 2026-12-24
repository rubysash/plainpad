"""Tiny image files and a network stand-in shared by the image tests."""

import base64
import gzip
import io
from typing import BinaryIO
from urllib.request import Request

# A real one pixel PNG.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAE"
    "hQGAhKmMIQAAAABJRU5ErkJggg=="
)
# Only the opening bytes matter to the app, which never decodes images.
GIF = b"GIF89a" + b"\x01\x00\x01\x00\x00\x00\x00;"
JPEG = b"\xff\xd8\xff\xe0" + b"jpeg body"
WEBP = b"RIFF\x10\x00\x00\x00WEBPVP8 body"
NOT_AN_IMAGE = b"just some text"

SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4">'
    b'<rect width="4" height="4" fill="red"/></svg>'
)
SVG_XML = b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8"?>\n' + SVG
SVGZ = gzip.compress(SVG)
BMP = b"BM" + bytes(12) + (40).to_bytes(4, "little") + bytes(8)
ICO = b"\x00\x00\x01\x00\x01\x00" + bytes(16)
CUR = b"\x00\x00\x02\x00\x01\x00" + bytes(16)
TIFF_LE = b"II*\x00" + bytes(8)
TIFF_BE = b"MM\x00*" + bytes(8)
ICNS = b"icns" + (8).to_bytes(4, "big")
PPM = b"P6\n1 1\n255\n\x00\x00\x00"
XPM = b'/* XPM */\nstatic char *a[] = {\n"1 1 1 1",\n". c red",\n"."};\n'
XBM = (
    b"#define a_width 1\n#define a_height 1\n"
    b"static char a_bits[] = {0x00};\n"
)
TGA = bytes([0, 0, 2]) + bytes(15)
WBMP = bytes([0, 0, 1, 1, 0])

PNG_DATA_ADDRESS = "data:image/png;base64," + base64.b64encode(PNG).decode()


class FakeWeb:
    """Stands in for urllib's urlopen, serving bytes from a dictionary.

    An address that is not in the dictionary fails like an unreachable
    server. Every address asked for is recorded.
    """

    def __init__(self, pages: dict[str, bytes]) -> None:
        """Remember what each address serves."""
        self._pages = pages
        self.requested: list[str] = []

    def __call__(self, request: Request, timeout: float) -> BinaryIO:
        """Return the bytes for the request's address as a stream."""
        address = request.full_url
        self.requested.append(address)
        if address not in self._pages:
            raise OSError("unreachable")
        return io.BytesIO(self._pages[address])
