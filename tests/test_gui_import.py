"""Tests of File > Import Markdown Folder: summary text, menu, and run."""

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QDialog, QProgressDialog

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


def accept_import(
    monkeypatch: pytest.MonkeyPatch, options: ImportOptions
) -> list[str]:
    """Stand in for both dialogs; return the summaries shown."""
    monkeypatch.setattr(
        ImportDialog, "exec", lambda self: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(ImportDialog, "options", lambda self: options)
    shown: list[str] = []
    monkeypatch.setattr(
        ImportSummaryDialog, "exec", lambda self: shown.append(self.text())
    )
    return shown


def test_failure_is_reported_and_progress_closed(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An OSError from the walk reaches the status bar, not Qt."""
    shown = accept_import(
        monkeypatch, ImportOptions(tmp_path, None, False)
    )
    opened: list[QProgressDialog] = []
    real = QProgressDialog.__init__

    def remember(self: QProgressDialog, *args: object) -> None:
        real(self, *args)
        opened.append(self)

    monkeypatch.setattr(QProgressDialog, "__init__", remember)

    def fail(*_args: object) -> None:
        raise OSError("denied")

    monkeypatch.setattr(window._library, "import_folder", fail)
    refreshed: list[bool] = []
    window._imports.tree_changed.connect(lambda: refreshed.append(True))
    window._imports.run()
    assert "Could not import" in status(window)
    assert "denied" in status(window)
    assert shown == []
    assert refreshed
    assert opened and not opened[0].isVisible()


def test_cancelling_reports_cancelled(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cancelled progress box stops the import and says so."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "a.md").write_text("# A\n", encoding="utf-8")
    shown = accept_import(monkeypatch, ImportOptions(source, None, False))
    monkeypatch.setattr(QProgressDialog, "wasCanceled", lambda self: True)
    window._imports.run()
    assert "Import cancelled before the end." in shown[0]


def test_progress_callback_drives_the_box_and_reports_cancel(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The callback sets the box's range and value, then says cancelled."""
    accept_import(monkeypatch, ImportOptions(tmp_path, None, False))
    opened: list[QProgressDialog] = []
    real = QProgressDialog.__init__

    def remember(self: QProgressDialog, *args: object) -> None:
        real(self, *args)
        opened.append(self)

    monkeypatch.setattr(QProgressDialog, "__init__", remember)
    answers: list[bool] = []
    shown: list[tuple[int, int]] = []

    def importing(_options: ImportOptions, progress) -> ImportReport:
        box = opened[-1]
        for done in (0, 2):
            answers.append(progress(done, 4))
            shown.append((box.maximum(), box.value()))
        box.cancel()
        answers.append(progress(3, 4))
        return ImportReport(cancelled=True)

    monkeypatch.setattr(window._library, "import_folder", importing)
    window._imports.run()
    assert answers == [True, True, False]
    assert shown == [(4, 0), (4, 2)]
    assert not opened[0].isVisible()


def test_cancel_stops_before_the_remaining_files(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cancelling after the first file leaves the others unimported."""
    source = tmp_path / "src"
    source.mkdir()
    for name in ("a", "b", "c"):
        (source / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
    shown = accept_import(monkeypatch, ImportOptions(source, None, False))
    asked: list[bool] = []

    def cancelled_after_first(_self: QProgressDialog) -> bool:
        asked.append(True)
        return len(asked) > 1

    monkeypatch.setattr(
        QProgressDialog, "wasCanceled", cancelled_after_first
    )
    refreshed: list[bool] = []
    window._imports.tree_changed.connect(lambda: refreshed.append(True))
    window._imports.run()
    notes = [
        name for listing in window._library.listings()
        for name in listing.note_names
    ]
    assert len(notes) == 1
    assert "Import cancelled before the end." in shown[0]
    assert status(window) == "Imported 1 note(s)"
    assert refreshed
