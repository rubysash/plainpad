"""GUI tests for Normalize Selection and the Undo / Redo / Normalize
enabled state, using pytest-qt."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication, QMainWindow, QToolBar
from pytestqt.qtbot import QtBot

from plainpad.config import BUTTON_ROW_OBJECT_NAME, RICH_COPY_MARKER_FORMAT
from plainpad.gui.actions import Actions
from plainpad.gui.button_row import install_button_row
from plainpad.gui.editor_tab import EditorTab
from plainpad.gui.main_window import MainWindow
from plainpad.gui.shortcuts_dialog import ShortcutsDialog
from tests.gui_support import new_note, status
from tests.test_gui_shortcuts import table_rows

SMART = "He said \u201chi\u201d\u2014ok"
PLAIN = 'He said "hi" - ok'


def note_with(window: MainWindow, qtbot: QtBot, text: str) -> EditorTab:
    """Create a note holding ``text``, typed in as one edit."""
    new_note(window, qtbot)
    editor = window._tabs.editor
    # Replace the frontmatter too, so positions in tests start at 0.
    editor.selectAll()
    editor.insertPlainText(text)
    return editor


def select_range(editor: EditorTab, start: int, end: int) -> None:
    """Select the characters from ``start`` up to ``end``."""
    cursor = editor.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)


def clipboard_text() -> str:
    """Return the clipboard's plain text."""
    return QApplication.clipboard().text()


def test_normalize_replaces_selection_and_copies(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, SMART)
    editor.selectAll()
    window._actions.normalize.trigger()
    assert editor.toPlainText() == PLAIN
    assert clipboard_text() == PLAIN
    mime = QApplication.clipboard().mimeData()
    assert mime.hasFormat(RICH_COPY_MARKER_FORMAT)
    assert status(window) == "Normalized: 2 smart quotes, 1 dash"


def test_normalized_text_stays_selected(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, "x \u201ca\u201d y")
    select_range(editor, 2, 5)
    window._actions.normalize.trigger()
    assert editor.textCursor().selectedText() == '"a"'


def test_one_undo_restores_the_original(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, SMART)
    editor.selectAll()
    window._actions.normalize.trigger()
    editor.undo()
    assert editor.toPlainText() == SMART


def test_only_the_selection_changes(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, "\u201ca\u201d \u201cb\u201d")
    select_range(editor, 0, 3)
    window._actions.normalize.trigger()
    assert editor.toPlainText() == '"a" \u201cb\u201d'


def test_line_breaks_survive(window: MainWindow, qtbot: QtBot) -> None:
    editor = note_with(window, qtbot, "one\u2019s\ntwo\u2019s")
    editor.selectAll()
    window._actions.normalize.trigger()
    assert editor.toPlainText() == "one's\ntwo's"
    assert clipboard_text() == "one's\ntwo's"


def test_letters_beyond_the_basic_plane_keep_the_selection_whole(
    window: MainWindow, qtbot: QtBot
) -> None:
    bold = "\U0001d407\U0001d41e"
    editor = note_with(window, qtbot, f"x \u201c{bold}\u201d y")
    name = editor.current_note_name()
    # Qt positions count UTF-16 units; each bold letter is two.
    select_range(editor, 2, 8)
    window._actions.normalize.trigger()
    assert editor.selected_text() == f'"{bold}"'
    window._actions.normalize.trigger()
    expected = f'x "{bold}" y'
    assert editor.toPlainText() == expected
    qtbot.waitUntil(lambda: window._library.read_note(name) == expected)


def test_edit_commands_are_disabled_on_the_view_tab(
    window: MainWindow, qtbot: QtBot
) -> None:
    actions = window._actions
    editor = note_with(window, qtbot, SMART)
    editor.selectAll()
    window._tabs.show_view_tab()
    assert not actions.undo.isEnabled()
    assert not actions.normalize.isEnabled()
    window._tabs.show_edit_tab()
    assert actions.undo.isEnabled()
    assert actions.normalize.isEnabled()


def test_normalized_text_is_autosaved(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, SMART)
    name = editor.current_note_name()
    editor.selectAll()
    window._actions.normalize.trigger()
    qtbot.waitUntil(lambda: window._library.read_note(name) == PLAIN)


def test_clean_selection_adds_no_undo_step(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, "plain")
    qtbot.waitUntil(lambda: not editor.document().isModified())
    steps = editor.document().availableUndoSteps()
    editor.selectAll()
    window._actions.normalize.trigger()
    assert editor.toPlainText() == "plain"
    assert not editor.document().isModified()
    assert editor.document().availableUndoSteps() == steps
    assert clipboard_text() == "plain"
    assert status(window) == "Nothing to normalize"


def test_no_selection_disables_normalize_and_does_nothing(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, SMART)
    assert not window._actions.normalize.isEnabled()
    window._normalize.normalize_selection()
    assert editor.toPlainText() == SMART
    assert status(window) == "Select text to normalize first"


def test_selecting_text_enables_normalize(
    window: MainWindow, qtbot: QtBot
) -> None:
    editor = note_with(window, qtbot, SMART)
    editor.selectAll()
    assert window._actions.normalize.isEnabled()


def test_undo_and_redo_follow_the_open_note(
    window: MainWindow, qtbot: QtBot
) -> None:
    actions = window._actions
    first = new_note(window, qtbot, "typed")
    assert actions.undo.isEnabled()
    new_note(window, qtbot)
    assert not actions.undo.isEnabled()
    window.open_note(first)
    assert actions.undo.isEnabled()
    assert not actions.redo.isEnabled()
    window._tabs.editor.undo()
    assert actions.redo.isEnabled()


def test_everything_disabled_without_a_note(window: MainWindow) -> None:
    actions = window._actions
    assert not actions.undo.isEnabled()
    assert not actions.redo.isEnabled()
    assert not actions.normalize.isEnabled()


def test_undo_targets_the_note_when_the_tree_has_focus(
    window: MainWindow, qtbot: QtBot
) -> None:
    new_note(window, qtbot, "abc")
    window._sidebar.tree.setFocus()
    window._actions.undo.trigger()
    assert window._tabs.editor.toPlainText() != "abc"


def test_edit_menu_and_shortcuts_table_list_normalize(
    window: MainWindow,
) -> None:
    edit_menu = window.menuBar().actions()[1].menu()
    by_text = {a.text(): a for a in edit_menu.actions()}
    action = by_text["Normali&ze Selection"]
    assert action.shortcut().toString() == "Ctrl+Shift+L"
    dialog = ShortcutsDialog(window, window.menuBar())
    rows = table_rows(dialog.table)
    assert ("Edit", "Normalize Selection", "Ctrl+Shift+L") in rows
    dialog.deleteLater()


def test_button_row_sits_in_the_menu_bar_corner(window: MainWindow) -> None:
    bar = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
    actions = window._actions
    assert isinstance(bar, QToolBar)
    assert bar.objectName() == BUTTON_ROW_OBJECT_NAME
    assert bar.actions() == [actions.undo, actions.redo, actions.normalize]


def test_native_menu_bar_gets_a_window_toolbar(qtbot: QtBot) -> None:
    win = QMainWindow()
    qtbot.addWidget(win)
    actions = Actions(win, [], "Show")
    bar = install_button_row(win, actions, True)
    assert win.toolBarArea(bar) == Qt.ToolBarArea.TopToolBarArea
    assert not bar.isMovable()
    assert win.menuBar().cornerWidget(Qt.Corner.TopRightCorner) is None


def test_buttons_follow_action_state(
    window: MainWindow, qtbot: QtBot
) -> None:
    bar = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
    undo_button = bar.widgetForAction(window._actions.undo)
    assert not undo_button.isEnabled()
    new_note(window, qtbot, "typed")
    assert undo_button.isEnabled()


def test_buttons_show_short_names(window: MainWindow) -> None:
    bar = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
    labels = [
        bar.widgetForAction(action).text() for action in bar.actions()
    ]
    assert labels == ["Undo", "Redo", "Normalize"]


def test_all_removed_selection_keeps_the_clipboard(
    window: MainWindow, qtbot: QtBot
) -> None:
    QApplication.clipboard().setText("before")
    editor = note_with(window, qtbot, "a\U0001f389b")
    # The emoji is two UTF-16 units.
    select_range(editor, 1, 3)
    window._actions.normalize.trigger()
    assert editor.toPlainText() == "ab"
    assert clipboard_text() == "before"
    assert status(window) == (
        "Normalized: 1 removed character; clipboard unchanged"
    )


def test_edit_menu_mnemonics_are_unique(window: MainWindow) -> None:
    edit_menu = window.menuBar().actions()[1].menu()
    letters = [
        action.text().split("&", 1)[1][0].casefold()
        for action in edit_menu.actions()
        if "&" in action.text()
    ]
    assert len(letters) == len(set(letters))
