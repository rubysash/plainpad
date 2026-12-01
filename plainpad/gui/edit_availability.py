"""Keeping Undo, Redo, and Normalize enabled only when they can act.

EditAvailability watches the note editor and enables or disables the
three actions, so the menu items and their buttons grey out together.
"""

from PyQt6.QtCore import QObject

from plainpad.gui.actions import Actions
from plainpad.gui.editor_tab import EditorTab


class EditAvailability(QObject):
    """Ties the Undo, Redo, and Normalize actions to the editor's state."""

    def __init__(self, editor: EditorTab, actions: Actions) -> None:
        """Start following the editor, and set the actions' state now.

        ``document_swapped`` is needed as well as the editor's own
        signals, because showing another note's document does not
        re-emit undoAvailable, redoAvailable, or copyAvailable.
        """
        super().__init__(editor)
        self._editor = editor
        self._actions = actions
        editor.undoAvailable.connect(self.refresh)
        editor.redoAvailable.connect(self.refresh)
        editor.copyAvailable.connect(self.refresh)
        editor.document_swapped.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        """Enable each action exactly when it would do something.

        All three are off while the View tab is showing, so they never
        change a note the user cannot see. Call this when the tab changes.
        """
        editor = self._editor
        # isVisibleTo, not isVisible, so this is right before the window
        # is first shown, while the last session's note is restored.
        has_note = editor.current_note_name() is not None and (
            editor.isVisibleTo(editor.window())
        )
        document = editor.document()
        self._actions.undo.setEnabled(
            has_note and document.isUndoAvailable()
        )
        self._actions.redo.setEnabled(
            has_note and document.isRedoAvailable()
        )
        self._actions.normalize.setEnabled(
            has_note and editor.textCursor().hasSelection()
        )
