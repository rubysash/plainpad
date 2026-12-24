"""Tests of File > Import Markdown Folder: summary text, menu, and run."""

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QDialog

from plainpad.gui.import_dialog import ImportDialog
from plainpad.gui.import_summary import ImportSummaryDialog, summary_text
from plainpad.gui.main_window import MainWindow
from plainpad.models import ImportOptions, ImportReport
from tests.gui_support import status


def test_summary_text_sections() -> None:
    """A filled report prints every section; an empty one prints none."""
    report = ImportReport(
        imported={"Posts": ["a", "b"], "Misc": ["c"]},
        images_copied=2,
        images_left=[("a", "http://x/y.png")],
        already_imported=[Path("old.md")],
        converted=[Path("odd.md")],
        without_frontmatter=["c"],
        failed=[(Path("bad.md"), "unreadable")],
        cancelled=True,
    )
    assert summary_text(report).splitlines() == [
        "Imported 3 note(s).",
        "  Posts: a, b",
        "  Misc: c",
        "Images copied: 2",
        "Image links left unchanged: 1",
        "  a: http://x/y.png",
        "Already imported, skipped: 1",
        "  old.md",
        "Read as Windows-1252 or Latin-1 and saved as UTF-8: 1",
        "  odd.md",
        "Imported without frontmatter: 1",
        "  c",
        "Could not import: 1",
        "  bad.md: unreadable",
        "Import cancelled before the end.",
    ]
    assert summary_text(ImportReport()) == "Imported 0 note(s)."


def test_import_menu_item_exists(window: MainWindow) -> None:
    """The File menu offers the import after New Category."""
    file_menu = window.menuBar().actions()[0].menu()
    texts = [a.text() for a in file_menu.actions()]
    assert "&Import Markdown Folder..." in texts
    assert texts.index("&Import Markdown Folder...") > texts.index(
        "New &Category"
    )


def test_dialog_enables_import_once_a_folder_is_set(
    window: MainWindow, tmp_path: Path
) -> None:
    """Import stays disabled until a folder is chosen; static is found."""
    found = tmp_path / "static"
    dialog = ImportDialog(window, lambda folder: found)
    assert not dialog.import_button.isEnabled()
    dialog.set_folder(tmp_path)
    assert dialog.import_button.isEnabled()
    options = dialog.options()
    assert options == ImportOptions(tmp_path, found, False)


def test_run_imports_and_refreshes_tree(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running the import adds the category and note to the tree."""
    source = tmp_path / "src"
    (source / "posts").mkdir(parents=True)
    (source / "posts" / "hello.md").write_text("# Hi\n", encoding="utf-8")
    options = ImportOptions(source, None, False)
    monkeypatch.setattr(
        ImportDialog, "exec", lambda self: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(ImportDialog, "options", lambda self: options)
    shown: list[str] = []
    monkeypatch.setattr(
        ImportSummaryDialog, "exec", lambda self: shown.append(self.text())
    )
    window._imports.run()
    names = [
        n for listing in window._library.listings()
        for n in listing.note_names
    ]
    assert any("hello" in n for n in names)
    assert any(
        listing.category.name == "posts"
        for listing in window._library.listings()
    )
    assert "Imported 1 note(s)" in shown[0]
    assert status(window) == "Imported 1 note(s)"
