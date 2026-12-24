"""Tests for plainpad.library. Every test uses pytest's tmp_path."""

import json
from datetime import datetime
from pathlib import Path

import pytest

from plainpad.config import UNCATEGORIZED_ID, UNCATEGORIZED_NAME
from plainpad.frontmatter import body_of, field_value, format_time, new_block
from plainpad.image_sources import ImageSourceReader
from plainpad.library import (
    ImageFormatError,
    ImageSourceError,
    Library,
    NoteNameError,
)
from plainpad.render import MarkdownRenderer
from tests.image_samples import GIF, JPEG, PNG, PNG_DATA_ADDRESS, FakeWeb


@pytest.fixture
def library(tmp_path: Path) -> Library:
    """A Library over a data folder that does not exist yet."""
    return Library(tmp_path / "data")


def notes_by_category(library: Library) -> dict[str, list[str]]:
    """Return {category name: note names} from the listings."""
    return {
        listing.category.name: listing.note_names
        for listing in library.listings()
    }


def test_new_data_folder_is_created(library: Library, tmp_path: Path) -> None:
    assert (tmp_path / "data" / "notes").is_dir()
    assert (tmp_path / "data" / "trash").is_dir()
    assert notes_by_category(library) == {UNCATEGORIZED_NAME: []}


def test_create_note_goes_into_requested_category(library: Library) -> None:
    recipes = library.create_category("Recipes")
    name = library.create_note(recipes.category_id)
    assert notes_by_category(library) == {
        "Recipes": [name],
        UNCATEGORIZED_NAME: [],
    }
    assert body_of(library.read_note(name)) == "\n"


def test_create_note_in_uncategorized(library: Library) -> None:
    name = library.create_note(UNCATEGORIZED_ID)
    assert notes_by_category(library) == {UNCATEGORIZED_NAME: [name]}


def test_rename_note_keeps_category(library: Library) -> None:
    recipes = library.create_category("Recipes")
    name = library.create_note(recipes.category_id)
    library.rename_note(name, "Chili")
    assert notes_by_category(library)["Recipes"] == ["Chili"]
    assert library.note_exists("chili")


def test_rename_note_rejects_bad_name(library: Library) -> None:
    name = library.create_note(UNCATEGORIZED_ID)
    with pytest.raises(NoteNameError):
        library.rename_note(name, "a:b")


def test_delete_note_removes_from_listings_and_index(
    library: Library, tmp_path: Path
) -> None:
    recipes = library.create_category("Recipes")
    name = library.create_note(recipes.category_id)
    library.delete_note(name)
    assert notes_by_category(library)["Recipes"] == []
    index = json.loads((tmp_path / "data" / "index.json").read_text())
    assert index["assignments"] == {}
    assert (tmp_path / "data" / "trash" / f"{name}.md").is_file()


def test_move_note_changes_listing(library: Library) -> None:
    recipes = library.create_category("Recipes")
    library.save_note("Chili", "beans")
    library.move_note("Chili", recipes.category_id)
    assert notes_by_category(library) == {
        "Recipes": ["Chili"],
        UNCATEGORIZED_NAME: [],
    }


def test_delete_category_moves_notes_to_uncategorized(
    library: Library,
) -> None:
    recipes = library.create_category("Recipes")
    library.save_note("Chili", "beans")
    library.move_note("Chili", recipes.category_id)
    library.delete_category(recipes.category_id)
    assert notes_by_category(library) == {UNCATEGORIZED_NAME: ["Chili"]}


def test_hand_added_file_is_uncategorized(tmp_path: Path) -> None:
    notes_dir = tmp_path / "data" / "notes"
    notes_dir.mkdir(parents=True)
    (notes_dir / "by hand.md").write_text("hello", encoding="utf-8")
    library = Library(tmp_path / "data")
    assert notes_by_category(library) == {UNCATEGORIZED_NAME: ["by hand"]}


def test_index_entry_for_missing_file_is_dropped(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    index_file = data_dir / "index.json"
    index_file.write_text(
        json.dumps(
            {
                "version": 1,
                "categories": [{"id": "3f9a1c2e", "name": "Recipes"}],
                "assignments": {"vanished": "3f9a1c2e"},
            }
        ),
        encoding="utf-8",
    )
    library = Library(data_dir)
    assert notes_by_category(library) == {
        "Recipes": [],
        UNCATEGORIZED_NAME: [],
    }
    stored = json.loads(index_file.read_text(encoding="utf-8"))
    assert stored["assignments"] == {}


def test_search_goes_through_library(library: Library) -> None:
    library.save_note("Chili", "Beans and cumin")
    assert library.search("CUMIN") == {"Chili"}


def image_library(tmp_path: Path, pages: dict[str, bytes]) -> Library:
    """A Library whose web serves only ``pages``."""
    return Library(tmp_path / "data", ImageSourceReader(FakeWeb(pages)))


def test_add_image_returns_link_to_stored_file(library: Library) -> None:
    link = library.add_image(GIF)
    name = link.removeprefix("![](../images/").removesuffix(")")
    assert (library.images_folder() / name).read_bytes() == GIF
    # The link is relative to the notes folder.
    assert (library.notes_folder() / "../images" / name).is_file()


def test_add_image_refuses_other_files(library: Library) -> None:
    with pytest.raises(ImageFormatError):
        library.add_image(b"not a picture")


def test_add_image_from_address(tmp_path: Path) -> None:
    address = "https://example.com/a.gif"
    library = image_library(tmp_path, {address: GIF})
    assert library.add_image_from(address) == library.add_image(GIF)
    with pytest.raises(ImageSourceError):
        library.add_image_from("https://example.com/missing.gif")


def test_clean_up_keeps_images_linked_from_notes_and_trash(
    library: Library, tmp_path: Path
) -> None:
    in_note, in_trashed, unused = (
        library.add_image(data) for data in (PNG, GIF, JPEG)
    )
    keeper = library.create_note(UNCATEGORIZED_ID)
    library.save_note(keeper, f"text {in_note}")
    library.save_note("old", in_trashed)
    library.delete_note("old")
    assert library.clean_up_unused_images() == 1
    left = sorted(path.name for path in library.images_folder().iterdir())
    assert len(left) == 2
    assert all(name in in_note + in_trashed for name in left)
    trashed = list((tmp_path / "data" / "trash" / "images").iterdir())
    assert [path.name in unused for path in trashed] == [True]
    assert library.clean_up_unused_images() == 0


def test_rich_text_round_trip(tmp_path: Path) -> None:
    library = image_library(tmp_path, {})
    link = library.add_image(PNG)
    html = library.rich_html_of_note(
        f"# Title\n\nSome **bold**.\n\n{link}", lambda data: None
    )
    assert PNG_DATA_ADDRESS in html
    imported = library.import_rich_text(html)
    assert imported.markdown == f"# Title\n\nSome **bold**.\n\n{link}"
    assert imported.images_missed == 0


def test_stored_image_file_reads_links_and_file_addresses(
    library: Library,
) -> None:
    link = library.add_image(PNG)
    path = library.images_folder() / link.removeprefix("![](../images/")[:-1]
    relative = link.removeprefix("![](")[:-1]
    assert library.stored_image_file(relative) == path
    assert library.stored_image_file(path.as_uri()) == path
    assert library.stored_image_file("https://example.com/a.png") is None
    missing = library.images_folder() / "0000000000000000.png"
    assert library.stored_image_file(missing.as_uri()) is None


EARLIER = datetime(2026, 1, 1, 9, 0, 0).astimezone()
LATER = datetime(2026, 12, 20, 9, 0, 0).astimezone()


@pytest.fixture
def clocked(tmp_path: Path) -> Library:
    """A Library whose clock always says LATER."""
    return Library(tmp_path / "data", clock=lambda: LATER)


def test_new_note_has_frontmatter(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    assert clocked.read_note(name) == new_block(name, LATER, LATER)


def test_save_stamps_lastmod_and_returns_text(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    text = clocked.save_note(name, new_block(name, EARLIER, EARLIER) + "hi")
    assert clocked.read_note(name) == text
    assert field_value(text, "lastmod") == format_time(LATER)
    assert text.endswith("hi")


def test_rename_updates_untouched_title(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    assert clocked.rename_note(name, "Chili") is True
    assert field_value(clocked.read_note("Chili"), "title") == "Chili"


def test_rename_keeps_custom_title(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    clocked.save_note(name, new_block("Custom", LATER, LATER))
    assert clocked.rename_note(name, "Chili") is False
    assert field_value(clocked.read_note("Chili"), "title") == "Custom"


def test_view_and_search_ignore_frontmatter(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    text = clocked.save_note(name, new_block(name, LATER, LATER) + "body")
    assert clocked.search("draft") == set()
    assert clocked.search("body") == {name}
    assert "title" not in MarkdownRenderer().body_html(text)


def test_save_leaves_a_lookalike_block_alone(clocked: Library) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)
    text = "---\n## Shopping\neggs\n---\nmore\n"
    assert clocked.save_note(name, text) == text
    assert clocked.read_note(name) == text


def test_rename_stands_when_the_title_rewrite_fails(
        clocked: Library, monkeypatch: pytest.MonkeyPatch) -> None:
    name = clocked.create_note(UNCATEGORIZED_ID)

    def refuse(note: str, text: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(clocked._notes, "write", refuse)
    assert clocked.rename_note(name, "Chili") is False
    assert clocked.read_note("Chili") == new_block(name, LATER, LATER)
    assert not clocked.note_path(name).exists()


def test_plain_text_of_note_drops_block_and_one_blank_line(
        clocked: Library) -> None:
    text = new_block("T", LATER, LATER) + "\nbody\n"
    assert clocked.plain_text_of_note(text) == "\nbody\n"
    assert clocked.plain_text_of_note("no block\n") == "no block\n"
    crlf = "---\r\ntitle: T\r\n---\r\n\r\nhi"
    assert clocked.plain_text_of_note(crlf) == "hi"
