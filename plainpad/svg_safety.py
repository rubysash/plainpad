"""Spotting SVG pictures that point at files outside themselves.

Qt loads whatever an SVG's <image> or CSS refers to, including local
paths and network shares. A PNG copy is only made of a picture that
carries everything it shows.
"""

import gzip
import re

from plainpad.config import (
    SVG_EXTERNAL_PATTERNS,
    SVG_GZIP_MAGIC,
    SVG_MARKER,
    TEXT_ENCODING,
)

_EXTERNAL = [re.compile(pattern, re.IGNORECASE)
             for pattern in SVG_EXTERNAL_PATTERNS]


def svg_text(data: bytes) -> str | None:
    """The picture as SVG markup, or None if it is not an SVG."""
    if data.startswith(SVG_GZIP_MAGIC):
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError):
            return None
    text = data.decode(TEXT_ENCODING, errors="replace")
    return text if SVG_MARKER in text.lower() else None


def refers_outside(data: bytes) -> bool:
    """Whether the picture is an SVG that reads anything but its own text."""
    text = svg_text(data)
    if text is None:
        return False
    return any(pattern.search(text) for pattern in _EXTERNAL)
