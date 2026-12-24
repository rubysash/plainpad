"""Copy frontmatter lines the library rewrote into an open document."""

from PyQt6.QtGui import QTextCursor, QTextDocument

from plainpad.frontmatter import field_line


def copy_frontmatter_lines(
        document: QTextDocument, saved_text: str, keys: tuple[str, ...]
) -> None:
    """Make the document's line for each key match the saved text.

    Only a line that exists in both and differs is replaced. The
    replacement joins the previous undo step and leaves the modified
    flag as it was, so the user's typing is neither interrupted nor
    marked as unsaved.
    """
    was_modified = document.isModified()
    for key in keys:
        saved = field_line(saved_text, key)
        shown = field_line(document.toPlainText(), key)
        if saved is None or shown is None or saved[1] == shown[1]:
            continue
        cursor = QTextCursor(document.findBlockByNumber(shown[0]))
        cursor.movePosition(
            QTextCursor.MoveOperation.EndOfBlock,
            QTextCursor.MoveMode.KeepAnchor)
        cursor.joinPreviousEditBlock()
        cursor.insertText(saved[1])
        cursor.endEditBlock()
    document.setModified(was_modified)
