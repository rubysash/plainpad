"""Each open note's QTextDocument, and which notes failed to save.

The editor shows a note by swapping in that note's own document, which is
what keeps every note's undo history when the user moves between notes.
NoteDocuments keeps those documents for the session, along with the notes
whose last save failed, so their text can be saved again later.
"""

from PyQt6.QtCore import QObject
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QPlainTextDocumentLayout


class NoteDocuments(QObject):
    """The per-note documents of one editor, by note name.

    This object is the Qt owner of every document: QPlainTextEdit
    deletes a replaced document that it owns, so the documents must not
    belong to the editor itself.
    """

    def __init__(self, parent: QObject | None) -> None:
        """Start with no documents and an empty placeholder document."""
        super().__init__(parent)
        self._documents: dict[str, QTextDocument] = {}
        # Notes whose last save failed; their text lives on here.
        self._failed: set[str] = set()
        self._blank = self.new_document("")

    def new_document(self, text: str) -> QTextDocument:
        """Create an unmodified plain text document holding ``text``."""
        document = QTextDocument(self)
        # Without this layout QPlainTextEdit shows nothing.
        document.setDocumentLayout(QPlainTextDocumentLayout(document))
        document.setPlainText(text)
        document.setModified(False)
        return document

    def blank(self) -> QTextDocument:
        """Return the empty document shown when no note is open."""
        return self._blank

    def document_for(self, name: str, text: str) -> QTextDocument:
        """Return the note's document, creating it from ``text`` if new.

        ``text`` is ignored for a note already open this session, because
        its document may hold newer edits and owns the undo history.
        """
        document = self._documents.get(name)
        if document is None:
            document = self.new_document(text)
            self._documents[name] = document
        return document

    def get(self, name: str) -> QTextDocument | None:
        """Return the note's document, or None if it has none."""
        return self._documents.get(name)

    def rename(self, old: str, new: str) -> None:
        """Keep a renamed note's document and failed mark."""
        document = self._documents.pop(old, None)
        if document is not None:
            self._documents[new] = document
        if old in self._failed:
            self._failed.discard(old)
            self._failed.add(new)

    def discard(self, name: str) -> None:
        """Forget a note, and delete its document once Qt is idle."""
        self._failed.discard(name)
        document = self._documents.pop(name, None)
        if document is not None:
            document.deleteLater()

    def mark_failed(self, name: str) -> None:
        """Remember that a note's save failed, if it has a document."""
        if name in self._documents:
            self._failed.add(name)

    def forget_failure(self, name: str) -> None:
        """Clear a note's failed mark, as a newer save supersedes it."""
        self._failed.discard(name)

    def take_failed(self) -> set[str]:
        """Return the notes whose save failed, and clear the marks."""
        failed, self._failed = self._failed, set()
        return failed

    def has_failures(self) -> bool:
        """Return True if any note's last save failed."""
        return bool(self._failed)
