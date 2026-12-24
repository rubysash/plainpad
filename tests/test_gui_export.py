"""pytest-qt tests of Export as PDF and Export as Word Document.

The save dialog is a stand-in that answers with a path in tmp_path. The
PDF is really printed by the browser engine.
"""

import zipfile
from pathlib import Path

import pytest
from docx import Document
from pytestqt.qtbot import QtBot

from plainpad.gui import export_commands
from plainpad.gui.png_copies import png_copy
from plainpad.gui.main_window import MainWindow
from plainpad.library import Library
from tests.gui_support import new_note, status
from tests.image_samples import PNG, SVG, WEBP

PDF_TIMEOUT_MS = 30000


class SaveDialog:
    """Stands in for ask_for_save_path, answering with a fixed folder."""

    def __init__(self, folder: Path, answer: str | None = None) -> None:
        """Answer with ``answer`` in ``folder``, or the suggested name."""
        self.folder = folder
        self.answer = answer
        self.suggested: list[Path] = []

    def __call__(
        self, _parent: object, _title: str, suggested: Path, _filter: str
    ) -> Path | None:
        """Record the suggestion and return the chosen path."""
        self.suggested.append(suggested)
        return self.folder / (self.answer or suggested.name)


@pytest.fixture
def library(window: MainWindow) -> Library:
    """The window's Library."""
    return window._library


@pytest.fixture
def dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> SaveDialog:
    """A save dialog stand-in that saves into tmp_path/out."""
    stand_in = SaveDialog(tmp_path / "out")
    stand_in.folder.mkdir()
    monkeypatch.setattr(export_commands, "ask_for_save_path", stand_in)
    return stand_in


def test_exports_are_in_file_and_right_click_menus(
    window: MainWindow,
) -> None:
    actions = window._actions
    file_menu = window.menuBar().actions()[0].menu().actions()
    tree_menu = window._locations._menu.actions()
    for action in (actions.export_pdf, actions.export_docx):
        assert action in file_menu
        assert action in tree_menu


def test_file_menu_mnemonics_are_unique(window: MainWindow) -> None:
    file_menu = window.menuBar().actions()[0].menu()
    letters = [
        action.text().split("&", 1)[1][0].casefold()
        for action in file_menu.actions()
        if "&" in action.text()
    ]
    assert len(letters) == len(set(letters))


def test_word_export_of_open_note_includes_unsaved_text(
    window: MainWindow, qtbot: QtBot, dialog: SaveDialog
) -> None:
    name = new_note(window, qtbot, "Hello there")
    window._sidebar.tree.clearSelection()
    window._actions.export_docx.trigger()
    path = dialog.folder / f"{name}.docx"
    assert dialog.suggested[-1].name == path.name
    document = Document(str(path))
    assert [p.text for p in document.paragraphs] == ["Hello there"]
    assert status(window) == f"Exported {path}"


def test_word_export_of_category_adds_extension_and_converts_webp(
    window: MainWindow, library: Library, dialog: SaveDialog
) -> None:
    recipes = library.create_category("Pies: Fruit")
    library.save_note("Apple", library.add_image(WEBP))
    library.move_note("Apple", recipes.category_id)
    window.refresh_tree()
    tree = window._sidebar.tree
    tree.setCurrentItem(tree.find_item("category", recipes.category_id))
    dialog.answer = "pies"
    window._actions.export_docx.trigger()
    # The colon is not allowed in a file name.
    assert dialog.suggested[-1].name == "Pies_ Fruit.docx"
    document = Document(str(dialog.folder / "pies.docx"))
    assert document.paragraphs[0].text == "Pies: Fruit"
    # The sample WebP is not a real picture, so it shows its alt text.
    assert "[image]" in [p.text for p in document.paragraphs]


def test_word_export_places_svg_picture(
    window: MainWindow, library: Library, dialog: SaveDialog
) -> None:
    library.save_note("Drawing", library.add_image(SVG, ".svg"))
    window.refresh_tree()
    window._sidebar.tree.select_note("Drawing")
    window._actions.export_docx.trigger()
    with zipfile.ZipFile(dialog.folder / "Drawing.docx") as archive:
        assert any(n.startswith("word/media/") for n in archive.namelist())


def test_empty_category_is_not_exported(
    window: MainWindow, library: Library, dialog: SaveDialog
) -> None:
    empty = library.create_category("Empty")
    window.refresh_tree()
    tree = window._sidebar.tree
    tree.setCurrentItem(tree.find_item("category", empty.category_id))
    window._actions.export_pdf.trigger()
    assert dialog.suggested == []
    assert status(window) == "Empty has no notes to export"


def test_nothing_to_export_says_so(
    window: MainWindow, dialog: SaveDialog
) -> None:
    window._actions.export_docx.trigger()
    assert dialog.suggested == []
    assert status(window) == "Select a note or category to export"


def test_png_copy_converts_a_real_picture() -> None:
    assert png_copy(PNG).startswith(b"\x89PNG")
    assert png_copy(b"not a picture") is None


def test_pdf_export_prints_tables_links_and_pictures(
    window: MainWindow, library: Library, qtbot: QtBot, dialog: SaveDialog
) -> None:
    text = (
        "# Report\n\n[Example](https://example.com/)\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n\n"
        f"{library.add_image(PNG)}\n"
    )
    library.save_note("Report", text)
    window.refresh_tree()
    window._sidebar.tree.select_note("Report")
    window._actions.export_pdf.trigger()
    path = dialog.folder / "Report.pdf"
    qtbot.waitUntil(
        lambda: status(window) == f"Exported {path}", timeout=PDF_TIMEOUT_MS
    )
    data = path.read_bytes()
    assert data.startswith(b"%PDF")
    # The link is still clickable, and the picture was found.
    assert b"https://example.com/" in data
    assert b"/Image" in data
    assert not window._exports._printer.is_busy()
