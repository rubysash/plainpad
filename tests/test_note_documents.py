"""Tests for NoteDocuments: each note's document and failed-save mark.

The ``qtbot`` fixture is requested so a QApplication exists.
"""

from PyQt6.QtWidgets import QPlainTextDocumentLayout
from pytestqt.qtbot import QtBot

from plainpad.gui.note_documents import NoteDocuments


def make(qtbot: QtBot) -> NoteDocuments:
    """Return a NoteDocuments with no Qt parent, owned by the test."""
    return NoteDocuments(None)


def test_document_for_reuses_and_ignores_new_text(qtbot: QtBot) -> None:
    documents = make(qtbot)
    first = documents.document_for("a", "one")
    assert first.toPlainText() == "one"
    assert not first.isModified()
    assert isinstance(first.documentLayout(), QPlainTextDocumentLayout)
    again = documents.document_for("a", "two")
    assert again is first
    assert again.toPlainText() == "one"
    assert documents.get("a") is first
    assert documents.get("b") is None


def test_rename_moves_document_and_failure(qtbot: QtBot) -> None:
    documents = make(qtbot)
    document = documents.document_for("old", "text")
    documents.mark_failed("old")
    documents.rename("old", "new")
    assert documents.get("old") is None
    assert documents.get("new") is document
    assert documents.take_failed() == {"new"}


def test_discard_forgets_document_and_failure(qtbot: QtBot) -> None:
    documents = make(qtbot)
    documents.document_for("a", "text")
    documents.mark_failed("a")
    documents.discard("a")
    assert documents.get("a") is None
    assert not documents.has_failures()


def test_mark_failed_needs_a_document(qtbot: QtBot) -> None:
    documents = make(qtbot)
    documents.mark_failed("unknown")
    assert not documents.has_failures()


def test_take_failed_clears(qtbot: QtBot) -> None:
    documents = make(qtbot)
    documents.document_for("a", "")
    documents.mark_failed("a")
    assert documents.has_failures()
    assert documents.take_failed() == {"a"}
    assert not documents.has_failures()


def test_forget_failure(qtbot: QtBot) -> None:
    documents = make(qtbot)
    documents.document_for("a", "")
    documents.mark_failed("a")
    documents.forget_failure("a")
    assert not documents.has_failures()


def test_blank_is_empty_and_reused(qtbot: QtBot) -> None:
    documents = make(qtbot)
    blank = documents.blank()
    assert blank.toPlainText() == ""
    assert documents.blank() is blank
