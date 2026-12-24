"""Tests for plainpad.folder_import: importing a folder of markdown."""

from pathlib import Path

import pytest

from plainpad.frontmatter import has_frontmatter
from plainpad.folder_import import (
    find_static_folder, import_sources, read_source_text)
from plainpad.image_sources import ImageSourceReader
from plainpad.library import Library
from plainpad.models import ImportOptions
from tests.image_samples import PNG, SVG, FakeWeb


def make_site(root: Path) -> Path:
    content = root / "site" / "content"
    files = {
        "about.md": "About me\n",
        "_index.md": "Home\n",
        "posts/a.md": "Post A\n",
        "posts/trip/index.md": (
            "![](pic.png)\n![](/img/logo.svg)\n![](nope.png)\n"),
        "posts/2024/deep.markdown": "Deep\n",
        "travel/trip/index.md": "Other trip\n",
        "posts/json.md": '{\n  "title": "J"\n}\nbody\n',
        "posts/dated.md": "---\nlastmod: 2020-01-01\n---\nx\n",
    }
    for name, text in files.items():
        path = content / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
    (content / "posts" / "latin.md").write_bytes(b"caf\xe9\n")
    (content / "posts" / "trip" / "pic.png").write_bytes(PNG)
    (root / "site" / "static" / "img").mkdir(parents=True)
    (root / "site" / "static" / "img" / "logo.svg").write_bytes(SVG)
    return content


def options(content: Path, web: bool = False) -> ImportOptions:
    return ImportOptions(content, find_static_folder(content), web)


def library(tmp_path: Path, web: FakeWeb | None = None) -> Library:
    return Library(tmp_path / "data", ImageSourceReader(web or FakeWeb({})))


def run(lib: Library, opts: ImportOptions, progress=None):
    return lib.import_folder(opts, progress or (lambda done, total: True))


def test_find_static_folder(tmp_path) -> None:
    content = make_site(tmp_path)
    static = tmp_path / "site" / "static"
    assert find_static_folder(content / "posts") == static
    assert find_static_folder(tmp_path) is None
    static.rename(tmp_path / "site" / "assets")
    assert find_static_folder(content) == tmp_path / "site" / "assets"


def test_sources_names_and_categories(tmp_path) -> None:
    content = make_site(tmp_path)
    found = {(s.path.relative_to(content).as_posix(), s.name, s.category)
             for s in import_sources(content)}
    assert ("about.md", "about", None) in found
    assert ("_index.md", "content", None) in found
    assert ("posts/a.md", "a", "posts") in found
    assert ("posts/trip/index.md", "trip", "posts") in found
    assert ("travel/trip/index.md", "trip", "travel") in found
    assert ("posts/2024/deep.markdown", "deep", "posts") in found


def test_import_everything_with_frontmatter(tmp_path) -> None:
    content = make_site(tmp_path)
    lib = library(tmp_path)
    lib.create_note("uncategorized")  # unrelated note
    lib.save_note("ABOUT", "mine")
    report = run(lib, options(content))
    names = [n for notes in report.imported.values() for n in notes]
    assert len(names) == 9
    assert {"trip", "trip-2", "deep", "about-2"} <= set(names)
    assert report.without_frontmatter == [] and report.failed == []
    assert all(has_frontmatter(lib.read_note(n)) for n in names)
    assert set(report.imported["posts"]) >= {"a", "trip", "deep"}
    assert (tmp_path / "data" / "notes" / "deep.md").exists()


def test_existing_dates_kept(tmp_path) -> None:
    lib = library(tmp_path)
    run(lib, options(make_site(tmp_path)))
    assert "lastmod: 2020-01-01" in lib.read_note("dated")


def test_images_rewritten_and_missing_reported(tmp_path) -> None:
    lib = library(tmp_path)
    report = run(lib, options(make_site(tmp_path)))
    text = lib.read_note("trip")
    assert text.count("](../images/") == 2
    assert "![](nope.png)" in text
    assert report.images_left == [("trip", "nope.png")]
    assert report.images_copied == 2


def test_web_images_only_when_asked(tmp_path) -> None:
    content = make_site(tmp_path)
    (content / "web.md").write_text("![](https://x.com/a.png)\n")
    web = FakeWeb({"https://x.com/a.png": PNG})
    off = run(library(tmp_path, web), options(content))
    assert web.requested == []
    assert ("web", "https://x.com/a.png") in off.images_left
    lib = library(tmp_path / "second", web)
    on = run(lib, options(content, web=True))
    assert web.requested == ["https://x.com/a.png"]
    assert "../images/" in lib.read_note("web")
    assert ("web", "https://x.com/a.png") not in on.images_left


def test_latin_file_converted_and_listed(tmp_path) -> None:
    content = make_site(tmp_path)
    lib = library(tmp_path)
    report = run(lib, options(content))
    assert report.converted == [content / "posts" / "latin.md"]
    assert "café" in lib.read_note("latin")
    assert read_source_text(content / "about.md") == ("About me\n", False)


def test_second_import_skips_everything(tmp_path) -> None:
    opts = options(make_site(tmp_path))
    lib = library(tmp_path)
    run(lib, opts)
    count = len(lib.listings()[0].note_names)
    again = run(lib, opts)
    assert again.imported == {} and len(again.already_imported) == 9
    assert len(lib.listings()[0].note_names) == count


def test_deleted_note_not_reimported(tmp_path) -> None:
    opts = options(make_site(tmp_path))
    lib = library(tmp_path)
    run(lib, opts)
    lib.delete_note("about")
    run(lib, opts)
    assert not lib.note_exists("about")


def snapshot(root: Path) -> dict:
    return {p: (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


def test_source_folder_unchanged(tmp_path) -> None:
    content = make_site(tmp_path)
    before = snapshot(tmp_path / "site")
    run(library(tmp_path), options(content))
    assert snapshot(tmp_path / "site") == before


def test_cancel_stops_and_keeps_done(tmp_path) -> None:
    lib = library(tmp_path)
    report = run(lib, options(make_site(tmp_path)),
                 lambda done, total: done < 2)
    assert report.cancelled
    assert sum(len(n) for n in report.imported.values()) == 2


def test_one_failure_does_not_stop_the_rest(tmp_path, monkeypatch) -> None:
    from plainpad.crud import NoteStore
    real_add = NoteStore.add

    def failing_add(self, base_name, text):
        if base_name == "about":
            raise OSError("path too long")
        return real_add(self, base_name, text)

    monkeypatch.setattr(NoteStore, "add", failing_add)
    content = make_site(tmp_path)
    report = run(library(tmp_path), options(content))
    assert report.failed == [(content / "about.md", "path too long")]
    assert sum(len(n) for n in report.imported.values()) == 8


def test_bad_url_does_not_fail_the_note(tmp_path) -> None:
    content = make_site(tmp_path)
    (content / "bad.md").write_text(
        "![](http://[x)\n![](posts/trip/pic.png)\n")
    lib = library(tmp_path)
    report = run(lib, options(content))
    text = lib.read_note("bad")
    assert "![](http://[x)" in text and "](../images/" in text
    assert ("bad", "http://[x") in report.images_left
    assert report.failed == []


def test_assign_failure_keeps_note_recorded(tmp_path, monkeypatch) -> None:
    from plainpad.categories import CategoryIndex

    def failing_assign(self, note, category_id):
        raise OSError("disk full")

    monkeypatch.setattr(CategoryIndex, "assign", failing_assign)
    content = make_site(tmp_path)
    opts = options(content)
    lib = library(tmp_path)
    first = run(lib, opts)
    assert lib.note_exists("a")
    assert any(p.name == "a.md" for p, _ in first.failed)
    second = run(lib, opts)
    assert not lib.note_exists("a-2")
    assert any(p.name == "a.md" for p in second.already_imported)


def test_utf16_files_are_decoded_and_listed_as_converted(tmp_path) -> None:
    for name, data in (
        ("le.md", "caf\u00e9 ok\n".encode("utf-16")),
        ("be.md", b"\xfe\xff" + "caf\u00e9 ok\n".encode("utf-16-be")),
    ):
        path = tmp_path / name
        path.write_bytes(data)
        assert read_source_text(path) == ("caf\u00e9 ok\n", True)


def test_import_refuses_the_data_folder_and_its_neighbours(tmp_path) -> None:
    lib = library(tmp_path)
    data = tmp_path / "data"
    (data / "notes" / "Mine.md").write_text("x", encoding="utf-8")
    for folder in (data, data / "notes", tmp_path):
        with pytest.raises(ValueError):
            run(lib, ImportOptions(folder, None, False))
    assert lib.read_note("Mine") == "x"
    assert [n for ls in lib.listings() for n in ls.note_names] == ["Mine"]
