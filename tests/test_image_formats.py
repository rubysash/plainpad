"""Tests for plainpad.image_formats and the stores that use it."""

from pathlib import Path

import pytest

from plainpad.image_formats import ImageFormatError, image_extension
from plainpad.image_sources import ImageSourceReader
from plainpad.images import ImageStore
from plainpad.library import Library
from tests.image_samples import (
    BMP, CUR, ICNS, ICO, PNG, PPM, SVG, SVG_XML, SVGZ, TGA, TIFF_BE,
    TIFF_LE, WBMP, XBM, XPM, FakeWeb,
)


@pytest.mark.parametrize(("data", "suffix", "extension"), [
    (SVG, "", ".svg"), (SVG_XML, "", ".svg"), (SVGZ, "", ".svgz"),
    (BMP, "", ".bmp"), (ICO, "", ".ico"), (CUR, "", ".cur"),
    (TIFF_LE, "", ".tif"), (TIFF_BE, "", ".tif"), (ICNS, "", ".icns"),
    (PPM, "", ".ppm"), (XPM, "", ".xpm"), (XBM, "", ".xbm"),
    (TGA, ".TGA", ".tga"), (WBMP, ".wbmp", ".wbmp"),
    (PNG, ".tga", ".png"),
])
def test_format_comes_from_content(
    data: bytes, suffix: str, extension: str
) -> None:
    assert image_extension(data, suffix) == extension


def test_tga_without_suffix_is_refused() -> None:
    with pytest.raises(ImageFormatError):
        image_extension(TGA)


def test_text_starting_bm_is_not_bmp() -> None:
    with pytest.raises(ImageFormatError):
        image_extension(b"BMW owners\n" * 3)


def test_html_is_not_svg() -> None:
    with pytest.raises(ImageFormatError):
        image_extension(b"<html><body>svg</body></html>")


def test_svg_stored_byte_for_byte(tmp_path: Path) -> None:
    store = ImageStore(tmp_path / "images", tmp_path / "trash")
    name = store.add(SVG)
    assert name.endswith(".svg")
    assert store.read(name) == SVG


def test_library_add_image_from_file_uses_suffix(tmp_path: Path) -> None:
    picture = tmp_path / "file.tga"
    picture.write_bytes(TGA)
    library = Library(
        tmp_path / "data", ImageSourceReader(FakeWeb({}))
    )
    assert library.add_image_from(picture.as_uri()).endswith(".tga)")
