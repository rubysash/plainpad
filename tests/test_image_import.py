"""Tests for plainpad.image_import: finding and storing linked images."""

from pathlib import Path

import pytest

from plainpad.image_import import ImportedImages
from plainpad.image_links import image_address_for
from plainpad.image_sources import ImageSourceReader
from plainpad.images import ImageStore
from tests.image_samples import PNG, PNG_DATA_ADDRESS, SVG, FakeWeb


@pytest.fixture
def web() -> FakeWeb:
    return FakeWeb({
        "https://x.com/a.png": PNG, "https://x.com/s.svg": SVG})


def build(tmp_path: Path, web: FakeWeb, download: bool = False,
          static: Path | None = None) -> ImportedImages:
    store = ImageStore(tmp_path / "images", tmp_path / "trash")
    return ImportedImages(
        store, ImageSourceReader(web), static, download)


def test_relative_file_is_stored(tmp_path, web) -> None:
    (tmp_path / "pic one.png").write_bytes(PNG)
    images = build(tmp_path, web)
    address = images.address_for("pic%20one.png?x=1#top", tmp_path)
    assert address is not None
    name = address.rsplit("/", 1)[1]
    assert address == image_address_for(name)
    assert (tmp_path / "images" / name).read_bytes() == PNG
    assert images.copied == {name}


def test_root_relative_uses_static_folder(tmp_path, web) -> None:
    static = tmp_path / "static"
    (static / "img").mkdir(parents=True)
    (static / "img" / "l.svg").write_bytes(SVG)
    images = build(tmp_path, web, static=static)
    assert images.address_for("/img/l.svg", tmp_path / "x") is not None
    assert build(tmp_path, web).address_for("/img/l.svg", tmp_path) is None


def test_relative_falls_back_to_static(tmp_path, web) -> None:
    static = tmp_path / "static"
    static.mkdir()
    (static / "p.png").write_bytes(PNG)
    images = build(tmp_path, web, static=static)
    assert images.address_for("p.png", tmp_path / "notes") is not None


def test_data_address_decoded(tmp_path, web) -> None:
    assert build(tmp_path, web).address_for(PNG_DATA_ADDRESS, tmp_path)


def test_web_only_when_enabled(tmp_path, web) -> None:
    off = build(tmp_path, web)
    assert off.address_for("https://x.com/a.png", tmp_path) is None
    assert web.requested == []
    on = build(tmp_path, web, download=True)
    assert on.address_for("https://x.com/a.png", tmp_path)
    assert on.address_for("https://x.com/a.png", tmp_path)
    # A "//..." tail is a fragment of a bare URL; it is never rewritten.
    assert on.address_for("//x.com/s.svg", tmp_path) is None
    assert web.requested == ["https://x.com/a.png"]


def test_unresolvable_gives_none(tmp_path, web) -> None:
    (tmp_path / "t.png").write_bytes(b"not an image")
    images = build(tmp_path, web, download=True)
    for address in ("nope.png", "t.png", "mailto:a@b.c", "https://x/y",
                    "", "a\0b.png", "ftp://x/a.png"):
        assert images.address_for(address, tmp_path) is None


def test_malformed_and_foreign_addresses_left(tmp_path, web) -> None:
    (tmp_path / "x.png").write_bytes(PNG)
    images = build(tmp_path, web, download=True)
    for address in ("http://[x", "\\\\server\\share\\x.png",
                    "C:\\x.png", "C:/x.png", "/C:/x.png",
                    "%5C%5Cserver%5Cx.png"):
        assert images.address_for(address, tmp_path) is None
    assert web.requested == []
    assert images.address_for("x.png", tmp_path) is not None
