"""GUI tests for Help > Images and Pasting, using pytest-qt."""

from pathlib import Path

import pytest

from plainpad.config import IMAGES_HELP_FILE, TEXT_ENCODING
from plainpad.gui import help_commands
from plainpad.gui.help_dialog import HelpDialog
from plainpad.gui.main_window import MainWindow


def test_help_menu_lists_images_help(window: MainWindow) -> None:
    help_menu = window.menuBar().actions()[-1].menu()
    labels = [a.text() for a in help_menu.actions() if not a.isSeparator()]
    assert labels == [
        "&Keyboard Shortcuts", "&Images and Pasting", "&About Plainpad"
    ]


def test_images_help_opens_a_dialog_with_the_page(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[str] = []
    monkeypatch.setattr(
        HelpDialog,
        "exec",
        lambda self: shown.append(self.browser.toPlainText()) or 0,
    )
    window._actions.images_help.trigger()
    assert shown, "the help dialog did not open"
    page = shown[0]
    for fact in (
        "Ctrl+V", "Ctrl+Shift+V", "Copy image", "Clean Up Unused Images",
        "20 MB", "GIF",
    ):
        assert fact in page


def test_images_help_file_covers_the_facts() -> None:
    text = IMAGES_HELP_FILE.read_text(encoding=TEXT_ENCODING)
    for fact in (
        "data/images", "PNG", "JPEG", "WebP", "Paste Formatted",
        "Copy Note as Rich Text", "Gmail",
    ):
        assert fact in text


def test_missing_help_file_is_reported_in_the_status_bar(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        help_commands, "IMAGES_HELP_FILE", tmp_path / "missing.md"
    )
    monkeypatch.setattr(HelpDialog, "exec", lambda self: 0)
    window._actions.images_help.trigger()
    assert window.statusBar().currentMessage().startswith(
        "Could not open help"
    )


def test_images_help_says_where_pictures_really_live() -> None:
    text = IMAGES_HELP_FILE.read_text(encoding=TEXT_ENCODING)
    # Pictures sit beside the notes folder, not in it; backing up only
    # the notes folder would lose them.
    assert "inside your notes folder" not in text
    assert "into the notes folder" not in text
    assert "whole `data` folder" in text


def test_images_help_does_not_overclaim() -> None:
    text = IMAGES_HELP_FILE.read_text(encoding=TEXT_ENCODING)
    assert "never converts anything" not in text
    # A picture that cannot be downloaded is kept as a still PNG.
    assert "still PNG" in text
