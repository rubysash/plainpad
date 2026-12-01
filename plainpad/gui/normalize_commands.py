"""Edit > Normalize Selection: clean the selected text in place.

NormalizeCommands runs TextNormalizer on the editor's selection, puts the
result back as one undoable edit, and copies it to the clipboard.
"""

from PyQt6.QtCore import QMimeData, QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from plainpad.config import RICH_COPY_MARKER_FORMAT
from plainpad.gui.editor_tab import EditorTab
from plainpad.text_normalize import TextNormalizer


class NormalizeCommands(QObject):
    """Normalizes the open note's selection and copies the result."""

    # A message for the status bar.
    status_message = pyqtSignal(str)

    def __init__(
        self,
        editor: EditorTab,
        normalizer: TextNormalizer,
        parent: QObject,
    ) -> None:
        """Remember the editor to act on and the rules to apply."""
        super().__init__(parent)
        self._editor = editor
        self._normalizer = normalizer

    def normalize_selection(self) -> None:
        """Clean the selection, copy it, and say what was changed.

        Clean text is still copied, but the note is left alone so no
        empty undo step or needless save is made.
        """
        selected = self._editor.selected_text()
        if not selected:
            self.status_message.emit("Select text to normalize first")
            return
        result = self._normalizer.normalize(selected)
        if result.changed:
            self._editor.replace_selection(result.text)
        if not result.text:
            # An empty copy would only wipe what the user had copied.
            self.status_message.emit(
                result.summary() + "; clipboard unchanged"
            )
            return
        mime = QMimeData()
        mime.setText(result.text)
        # Marks the copy as the app's own, so the View tab leaves it be.
        mime.setData(RICH_COPY_MARKER_FORMAT, b"1")
        QApplication.clipboard().setMimeData(mime)
        self.status_message.emit(result.summary())
