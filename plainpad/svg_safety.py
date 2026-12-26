"""Spotting SVG pictures that point at files outside themselves.

Qt loads whatever an SVG's <image> or CSS refers to, including local
paths and network shares. A PNG copy is only made of a picture that
carries everything it shows. The markup is read in whatever encoding
it declares, so a UTF-16 picture cannot hide its references.
"""

import gzip
import re

from plainpad.config import (
    SVG_EXTERNAL_PATTERNS,
    SVG_GZIP_MAGIC,
    SVG_MARKER,
    SVG_NUL,
    SVG_TEXT_ENCODINGS,
    TEXT_ENCODING,
)

_EXTERNAL = [re.compile(pattern, re.IGNORECASE)
             for pattern in SVG_EXTERNAL_PATTERNS]


def unpacked(data: bytes) -> bytes | None:
    """The picture's bytes with any gzip wrapper taken off, or None."""
    if not data.startswith(SVG_GZIP_MAGIC):
        return data
    try:
        return gzip.decompress(data)
    except (OSError, EOFError):
        return None


def text_encoding(data: bytes) -> str:
    """The encoding an XML reader would read these bytes in."""
    for opening, encoding in SVG_TEXT_ENCODINGS:
        if data.startswith(opening):
            return encoding
    return TEXT_ENCODING


def svg_text(data: bytes) -> str | None:
    """The picture as SVG markup, or None if it is not an SVG."""
    data = unpacked(data)
    if data is None:
        return None
    text = data.decode(text_encoding(data), errors="replace")
    return text if SVG_MARKER in text.lower() else None


def refers_outside(data: bytes) -> bool:
    """Whether the picture is an SVG that reads anything but its own text.

    Markup that only shows up as SVG once its NUL bytes are dropped is
    in an encoding this check cannot read, so it counts as unsafe.
    """
    text = svg_text(data)
    if text is not None:
        return any(pattern.search(text) for pattern in _EXTERNAL)
    data = unpacked(data) or b""
    if SVG_NUL not in data:
        return False
    stripped = data.replace(SVG_NUL, b"").decode(
        TEXT_ENCODING, errors="replace")
    return SVG_MARKER in stripped.lower()
