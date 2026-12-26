"""Tests of ImageEmbedder: PNG copies for the View tab and for mail."""

import base64
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from plainpad import image_embedding
from plainpad.image_embedding import ImageEmbedder
from plainpad.images import ImageStore
from tests.image_samples import GIF, SVG, TIFF_LE

COPY = b"PNGCOPY"
COPY_ADDRESS = "data:image/png;base64," + base64.b64encode(COPY).decode()


def fake(data: bytes) -> bytes:
    """A conversion that always yields the same bytes."""
    return COPY


def refuse(data: bytes) -> None:
    """A conversion that fails."""
    return None


def embedder(tmp_path: Path) -> tuple[ImageEmbedder, ImageStore]:
    """An embedder over a store in tmp_path."""
    store = ImageStore(tmp_path / "images", tmp_path / "trash")
    return ImageEmbedder(store), store


def page_of(*names: str) -> str:
    """A page with one img tag per stored name."""
    tags = "".join(f'<img src="../images/{name}">' for name in names)
    return f"<html><body>{tags}</body></html>"


def test_view_inlines_only_unshowable(tmp_path: Path) -> None:
    images, store = embedder(tmp_path)
    tif = store.add(TIFF_LE, ".tif")
    svg = store.add(SVG, ".svg")
    page = images.inline_for_view(page_of(tif, svg), fake)
    assert f'src="{COPY_ADDRESS}"' in page
    assert f'src="../images/{svg}"' in page
    assert f"../images/{tif}" not in page


def test_view_page_without_such_images_is_identical(tmp_path: Path) -> None:
    images, store = embedder(tmp_path)
    page = page_of(store.add(SVG, ".svg"), "ffff.png") + "<p>x</p>"
    assert images.inline_for_view(page, fake) == page


def test_mail_embeds_png_copy_for_svg_and_original_for_gif(
    tmp_path: Path,
) -> None:
    images, store = embedder(tmp_path)
    gif = store.add(GIF, ".gif")
    svg = store.add(SVG, ".svg")
    soup = BeautifulSoup(page_of(gif, svg), "html.parser")
    images.embed_for_mail(soup, fake)
    first, second = soup.find_all("img")
    assert first["src"] == (
        "data:image/gif;base64," + base64.b64encode(GIF).decode()
    )
    assert second["src"] == COPY_ADDRESS


def test_mail_leaves_src_when_conversion_fails(tmp_path: Path) -> None:
    images, store = embedder(tmp_path)
    svg = store.add(SVG, ".svg")
    soup = BeautifulSoup(page_of(svg), "html.parser")
    images.embed_for_mail(soup, refuse)
    assert soup.find("img")["src"] == f"../images/{svg}"


class CountingCopy:
    """A conversion that counts its calls and can be told to fail."""

    def __init__(self, result: bytes | None = COPY) -> None:
        self.calls = 0
        self.result = result

    def __call__(self, data: bytes) -> bytes | None:
        self.calls += 1
        return self.result


def test_second_view_render_does_not_convert_again(tmp_path: Path) -> None:
    images, store = embedder(tmp_path)
    page = page_of(store.add(TIFF_LE, ".tif"))
    copy = CountingCopy()
    first = images.inline_for_view(page, copy)
    assert images.inline_for_view(page, copy) == first
    assert copy.calls == 1


def test_failed_conversion_is_not_retried(tmp_path: Path) -> None:
    images, store = embedder(tmp_path)
    page = page_of(store.add(TIFF_LE, ".tif"))
    copy = CountingCopy(None)
    images.inline_for_view(page, copy)
    assert images.inline_for_view(page, copy) == page
    assert copy.calls == 1


def test_copy_cache_lets_the_oldest_go_at_its_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(image_embedding, "PNG_COPY_CACHE_LIMIT", 1)
    images, store = embedder(tmp_path)
    tif = store.add(TIFF_LE, ".tif")
    other = store.add(TIFF_LE + b"\x00", ".tif")
    copy = CountingCopy()
    for name in (tif, other, tif):
        images.inline_for_view(page_of(name), copy)
    assert copy.calls == 3
