"""The Edit tab: a markdown editor with autosave and per-note undo.

Each note opened during a session gets its own QTextDocument, kept by
NoteDocuments. Swapping the document, instead of replacing the text, is
what keeps every note's undo history intact when the user moves between
notes.
"""

from PyQt6.QtCore import QMimeData, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from plainpad.autosave import AutosaveTimer
from plainpad.config import AUTOSAVE_DELAY_MS, PARAGRAPH_SEPARATOR
from plainpad.gui.frontmatter_sync import copy_frontmatter_lines
from plainpad.gui.note_documents import NoteDocuments
from plainpad.gui.pasted_content import PastedContent

NO_NOTE_HINT = "Select a note, or press Ctrl+N to create one."


class EditorTab(QPlainTextEdit):
    """Plain text editor for the open note."""

    # Time to write the note to disk: note name, full text.
    save_due = pyqtSignal(str, str)
    # A paste or drop holds images to store: a PastedContent, which is
    # only valid while the signal is being delivered.
    images_offered = pyqtSignal(object)
    # A different note's document (or none) is now shown. setDocument
    # does not re-emit undoAvailable and the like, so listeners refresh.
    document_swapped = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Create a disabled, word-wrapped editor and its AutosaveTimer."""
        super().__init__(parent)
        self._documents = NoteDocuments(self)
        self._current_name: str | None = None
        self._syncing = False
        self._autosave = AutosaveTimer(AUTOSAVE_DELAY_MS, self)
        self._autosave.due.connect(self.emit_save)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.textChanged.connect(self.on_text_changed)
        self.close_note()

    def open_note(self, name: str, text: str) -> None:
        """Show a note.

        Reuses the note's document if it was opened earlier in this
        session, ignoring ``text``; see NoteDocuments.document_for.
        """
        if name == self._current_name:
            return
        self.flush()
        document = self._documents.document_for(name, text)
        document.setDefaultFont(self.font())
        self._current_name = name
        self.setDocument(document)
        self.setPlaceholderText("")
        self.setEnabled(True)
        self.document_swapped.emit()

    def close_note(self) -> None:
        """Show no note and disable the editor."""
        self.flush()
        self._current_name = None
        self.setDocument(self._documents.blank())
        self.setPlaceholderText(NO_NOTE_HINT)
        self.setEnabled(False)
        self.document_swapped.emit()

    def current_note_name(self) -> str | None:
        """Return the name of the open note, or None."""
        return self._current_name

    def current_text(self) -> str:
        """Return the open note's text as it is in the editor now."""
        return self.toPlainText()

    def canInsertFromMimeData(self, source: QMimeData) -> bool:
        """Accept pastes and drops of images as well as of text."""
        return PastedContent(source).offers_images() or (
            super().canInsertFromMimeData(source)
        )

    def insertFromMimeData(self, source: QMimeData) -> None:
        """Announce pasted or dropped images; insert anything else.

        Qt calls this for both a paste and a drop, with the cursor
        already at the place the content goes. Formatted text is still
        inserted as plain text.
        """
        content = PastedContent(source)
        if content.offers_images():
            self.images_offered.emit(content)
        else:
            super().insertFromMimeData(source)

    def selected_text(self) -> str:
        """Return the selected text, or "" when nothing is selected.

        Qt reports line breaks inside a selection as U+2029, so they are
        turned back into new lines.
        """
        return self.textCursor().selectedText().replace(
            PARAGRAPH_SEPARATOR, "\n"
        )

    def replace_selection(self, text: str) -> None:
        """Replace the selection with ``text`` as one undoable edit.

        The new text is left selected, so the user sees what changed.
        """
        cursor = self.textCursor()
        # Qt positions count UTF-16 units, not Python characters, so the
        # start is remembered rather than worked out from len(text).
        start = cursor.selectionStart()
        cursor.insertText(text)
        cursor.setPosition(start, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cursor)

    def insert_markdown(self, text: str) -> None:
        """Insert text at the cursor as one undoable edit."""
        self.textCursor().insertText(text)

    def flush(self) -> None:
        """Emit ``save_due`` now for unsaved edits and failed saves.

        Every note whose earlier save failed is retried, not only the
        open one, because switching notes must not abandon its text.
        """
        retry = self._documents.take_failed()
        if self._autosave.is_pending():
            # Flushing the timer saves the open note; do not save it twice.
            retry.discard(self._current_name)
            self._autosave.flush()
        for name in retry:
            document = self._documents.get(name)
            if document is not None:
                self.save_due.emit(name, document.toPlainText())

    def save_failed(self, name: str) -> None:
        """Remember that a note's save failed so the next flush retries."""
        self._documents.mark_failed(name)

    def has_unsaved_changes(self) -> bool:
        """Return True if any note has edits not yet on disk."""
        return self._documents.has_failures() or self._autosave.is_pending()

    def note_was_renamed(self, old_name: str, new_name: str) -> None:
        """Keep the note's document and undo history under its new name."""
        self._documents.rename(old_name, new_name)
        if self._current_name == old_name:
            self._current_name = new_name

    def note_was_deleted(self, name: str) -> None:
        """Discard the note's document; close it if it is the open note."""
        if self._current_name == name:
            # Cancel first so closing does not write the note back.
            self._autosave.cancel()
            self.close_note()
        self._documents.discard(name)

    def move_cursor_to_end(self) -> None:
        """Put the cursor after the last character, ready to type."""
        self.moveCursor(QTextCursor.MoveOperation.End)

    def sync_frontmatter(
        self, name: str, saved_text: str, keys: tuple[str, ...]
    ) -> None:
        """Copy lines the library rewrote into the note's document.

        The guard keeps the resulting textChanged from restarting
        autosave; see copy_frontmatter_lines.
        """
        document = self._documents.get(name)
        if document is None:
            return
        self._syncing = True
        try:
            copy_frontmatter_lines(document, saved_text, keys)
        finally:
            self._syncing = False

    def on_text_changed(self) -> None:
        """Restart the autosave countdown after a real edit.

        Loading or swapping a document also fires textChanged; the
        modified flag tells those apart from typing.
        """
        if self._syncing:
            return
        if self._current_name is not None and self.document().isModified():
            self._autosave.restart()

    def emit_save(self) -> None:
        """Announce the open note's text and mark it as saved.

        Clearing the modified flag moves the document's clean point, so
        undoing back past a save counts as an edit and is saved too.
        """
        if self._current_name is None:
            return
        # This save supersedes any earlier failed one; a new failure
        # re-adds the note through save_failed.
        self._documents.forget_failure(self._current_name)
        self.document().setModified(False)
        self.save_due.emit(self._current_name, self.toPlainText())
