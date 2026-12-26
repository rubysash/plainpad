"""Tell which image format some bytes are, judged by their content.

A file's own suffix can be wrong, so the content decides. Only formats
with no usable magic (TGA, WBMP) also look at the suffix, and only last.
"""

import zlib
from collections.abc import Callable

from plainpad.config import (
    BMP_HEADER_SIZE_BYTES,
    BMP_HEADER_SIZE_OFFSET,
    BMP_HEADER_SIZES,
    GZIP_MAGIC,
    GZIP_WINDOW_BITS,
    ICON_COUNT_BYTES,
    ICON_ENTRY_BYTES,
    ICON_HEADER_BYTES,
    ICON_MAGIC,
    ICON_MAGIC_BYTES,
    IMAGE_HEADER_BYTE_ORDER,
    IMAGE_SIGNATURES,
    PNM_MAGIC,
    PNM_MAGIC_BYTES,
    SVG_SNIFF_BYTES,
    SVG_STARTS,
    SVG_TAG,
    TGA_IMAGE_TYPE_OFFSET,
    TGA_IMAGE_TYPES,
    TGA_MIN_BYTES,
    UTF8_BOM,
    WBMP_MIN_BYTES,
    WBMP_ZERO_PREFIX,
    XBM_MARKERS,
    XBM_SNIFF_BYTES,
    XPM_HEADER,
)


class ImageFormatError(ValueError):
    """Some bytes are not an accepted image format, or are too large."""


def _signature_format(data: bytes) -> str | None:
    """Match the fixed-signature formats, checking BMP's header size."""
    for offset, signature, extension in IMAGE_SIGNATURES:
        if data[offset:offset + len(signature)] != signature:
            continue
        start = BMP_HEADER_SIZE_OFFSET
        header = int.from_bytes(
            data[start:start + BMP_HEADER_SIZE_BYTES],
            IMAGE_HEADER_BYTE_ORDER,
        )
        if extension == ".bmp" and header not in BMP_HEADER_SIZES:
            continue
        return extension
    return None


def _icon_format(data: bytes) -> str | None:
    """Match ICO and CUR, which need a non-empty directory that fits."""
    extension = ICON_MAGIC.get(data[:ICON_MAGIC_BYTES])
    count = int.from_bytes(
        data[ICON_MAGIC_BYTES:ICON_MAGIC_BYTES + ICON_COUNT_BYTES],
        IMAGE_HEADER_BYTE_ORDER,
    )
    fits = len(data) >= ICON_HEADER_BYTES + ICON_ENTRY_BYTES * count
    return extension if extension and count >= 1 and fits else None


def _pnm_format(data: bytes) -> str | None:
    """Match the portable bitmap family; whitespace must follow the magic."""
    extension = PNM_MAGIC.get(data[:PNM_MAGIC_BYTES])
    after = data[PNM_MAGIC_BYTES:PNM_MAGIC_BYTES + 1]
    return extension if extension and after.isspace() else None


def _xpm_format(data: bytes) -> str | None:
    """Match an X pixmap by its header comment."""
    return ".xpm" if data.startswith(XPM_HEADER) else None


def _xbm_format(data: bytes) -> str | None:
    """Match an X bitmap by its #define lines near the start."""
    head = data[:XBM_SNIFF_BYTES]
    return ".xbm" if all(mark in head for mark in XBM_MARKERS) else None


def _looks_like_svg(head: bytes) -> bool:
    """Return True if the opening bytes read as an SVG document."""
    text = head.removeprefix(UTF8_BOM).lstrip()
    return text.startswith(SVG_STARTS) and SVG_TAG in head


def _svg_format(data: bytes) -> str | None:
    """Match plain SVG text."""
    return ".svg" if _looks_like_svg(data[:SVG_SNIFF_BYTES]) else None


def _svgz_format(data: bytes) -> str | None:
    """Match gzip-compressed SVG by inflating only its opening bytes."""
    if not data.startswith(GZIP_MAGIC):
        return None
    try:
        head = zlib.decompressobj(GZIP_WINDOW_BITS).decompress(
            data, SVG_SNIFF_BYTES
        )
    except zlib.error:
        return None
    return ".svgz" if _looks_like_svg(head) else None


def _tga_format(data: bytes) -> str | None:
    """Match a TGA header; callers only try this with a .tga suffix."""
    plausible = (len(data) >= TGA_MIN_BYTES
                 and data[TGA_IMAGE_TYPE_OFFSET] in TGA_IMAGE_TYPES)
    return ".tga" if plausible else None


def _wbmp_format(data: bytes) -> str | None:
    """Match a WBMP header; callers only try this with a .wbmp suffix."""
    plausible = (len(data) >= WBMP_MIN_BYTES
                 and data.startswith(WBMP_ZERO_PREFIX))
    return ".wbmp" if plausible else None


CONTENT_RULES: tuple[Callable[[bytes], str | None], ...] = (
    _signature_format, _icon_format, _pnm_format, _xpm_format,
    _xbm_format, _svg_format, _svgz_format,
)
SUFFIX_RULES: dict[str, Callable[[bytes], str | None]] = {
    ".tga": _tga_format,
    ".wbmp": _wbmp_format,
}


def image_extension(data: bytes, file_suffix: str = "") -> str:
    """Return the extension for image bytes, judged by their content.

    ``file_suffix`` (any case) is consulted only for formats that cannot
    be told by content. Raises ImageFormatError if nothing matches.
    """
    for rule in CONTENT_RULES:
        extension = rule(data)
        if extension:
            return extension
    suffix_rule = SUFFIX_RULES.get(file_suffix.lower())
    extension = suffix_rule(data) if suffix_rule else None
    if extension:
        return extension
    raise ImageFormatError("Not an image format Plainpad accepts.")
