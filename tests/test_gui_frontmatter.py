"""GUI tests for frontmatter kept current in the open editor."""

from pytestqt.qtbot import QtBot

from plainpad.frontmatter import field_line
from plainpad.gui.main_window import MainWindow
from tests.gui_support import FAST_AUTOSAVE_MS, new_note


def line_of(text: str, key: str) -> str | None:
    """The key's frontmatter line in the text, or None."""
    found = field_line(text, key)
    return None if found is None else found[1]


def test_autosave_updates_lastmod_without_moving_cursor(
    window: MainWindow, qtbot: QtBot
) -> None:
    name = new_note(window, qtbot)
    editor = window._tabs.editor
    library = window._library
    original = line_of(editor.toPlainText(), "lastmod")
    qtbot.keyClicks(editor, "abc")
    position = editor.textCursor().position()
    qtbot.waitUntil(lambda: "abc" in library.read_note(name))
    qtbot.waitUntil(
        lambda: line_of(editor.toPlainText(), "lastmod")
        == line_of(library.read_note(name), "lastmod"))
    assert editor.textCursor().position() == position
    assert not editor.document().isModified()
    qtbot.wait(FAST_AUTOSAVE_MS * 4)
    assert not editor.has_unsaved_changes()
    assert editor.textCursor().position() == position
    assert original is not None


def test_new_note_cursor_after_frontmatter(
    window: MainWindow, qtbot: QtBot
) -> None:
    new_note(window, qtbot)
    editor = window._tabs.editor
    end = len(editor.toPlainText())
    assert editor.textCursor().position() == end


def test_rename_syncs_title_in_open_editor(
    window: MainWindow, qtbot: QtBot
) -> None:
    name = new_note(window, qtbot)
    editor = window._tabs.editor
    window._commands.apply_note_rename(name, "Chili")
    assert line_of(editor.toPlainText(), "title") == 'title: "Chili"'
    assert not editor.document().isModified()
