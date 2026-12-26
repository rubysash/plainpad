"""An SVG that reads files outside itself is not turned into a PNG."""

import gzip
from pathlib import Path

import pytest
from PyQt6.QtGui import QColor, QImage

from plainpad.gui.png_copies import png_copy
from plainpad.svg_safety import refers_outside
from tests.image_samples import SVG, SVGZ


def red_png(path: Path) -> Path:
    """Write a solid red PNG at ``path``."""
    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    assert image.save(str(path))
    return path


def referencing(target: str) -> bytes:
    """An SVG whose only content is an <image> pointing at ``target``."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="8" height="8">'
        f'<image xlink:href="{target}" width="8" height="8"/></svg>'
    ).encode("utf-8")


def test_self_contained_svg_still_converts(qtbot) -> None:
    assert png_copy(SVG).startswith(b"\x89PNG")
    assert png_copy(SVGZ).startswith(b"\x89PNG")


def test_svg_with_local_image_is_not_converted(
        qtbot, tmp_path: Path) -> None:
    red = red_png(tmp_path / "red.png")
    for address in (str(red), red.as_uri(), "\\\\host\\share\\x.png"):
        data = referencing(address)
        assert refers_outside(data)
        assert png_copy(data) is None
        assert png_copy(gzip.compress(data)) is None


def test_data_uri_and_fragment_references_are_allowed() -> None:
    inline = referencing("data:image/png;base64,AAAA")
    assert not refers_outside(inline)
    assert not refers_outside(SVG.replace(
        b"<rect", b"<use href=\"#a\"/><rect"))


@pytest.mark.parametrize("fragment", [
    b'<style>@import "x.css";</style>',
    b'<rect style="fill:url(file:///c:/a.svg#b)"/>',
    b"<script>1</script>",
])
def test_other_external_references_are_refused(fragment: bytes) -> None:
    assert refers_outside(SVG.replace(b"<rect", fragment + b"<rect"))


@pytest.mark.parametrize("encoding", [
    "utf-16", "utf-16-le", "utf-16-be", "utf-32",
])
def test_utf16_svg_with_local_image_is_not_converted(
        qtbot, tmp_path: Path, encoding: str) -> None:
    red = red_png(tmp_path / "red.png")
    data = referencing(str(red)).decode("utf-8").encode(encoding)
    assert refers_outside(data)
    assert png_copy(data) is None
    assert png_copy(gzip.compress(data)) is None


def test_self_contained_utf16_svg_is_not_refused() -> None:
    assert not refers_outside(SVG.decode("utf-8").encode("utf-16"))


def test_svg_in_an_unreadable_encoding_is_refused() -> None:
    hidden = referencing("x.png").decode("utf-8").encode("utf-16-le")
    assert refers_outside(b"  " + hidden)
