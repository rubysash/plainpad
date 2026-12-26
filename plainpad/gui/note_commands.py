"""Opening and saving notes in the editor.

NoteCommands loads a note into the editor when the tree picks one and
writes the editor's text through the Library when autosave asks. It
reports in the status bar and never touches the tree.
"""

from collections.abc import Callable
from datetime import datetime

from PyQt6.QtCore import QObject, pyqtSignal

from plainpad.config import (
    NOTE_OPEN_FAILED_TEMPLATE,
    SAVE_FAILED_TEMPLATE,
    SAVED_TEMPLATE,
    STATUS_TIME_FORMAT,
)
from plainpad.gui.tab_area import TabArea
from plainpad.library import Library


class NoteCommands(QObject):
    """Moves note text between the Library and the editor."""

    # A message for the status bar.
    status_message = pyqtSignal(str)
    # A note was put in the editor, so the window title is out of date.
    note_loaded = pyqtSignal()

    def __init__(
        self, library: Library, tabs: TabArea, parent: QObject
    ) -> None:
        """Remember the Library and the tabs that show the open note."""
        super().__init__(parent)
        self._library = library
        self._tabs = tabs

    def open_note(self, name: str) -> None:
        """Load a note and switch to the Edit tab, as a click does."""
        if self.load_note(name):
            self._tabs.show_edit_tab()

    def browse_note(self, name: str) -> None:
        """Load a note but stay on the current tab, re-rendering View.

        Used for arrow keys in the tree, so the user can step through
        rendered notes without being sent back to Edit each time.
        """
        if self.load_note(name):
            self._tabs.refresh_view()

    def load_note(self, name: str) -> bool:
        """Flush pending saves, put a note in the editor, return success."""
        self._tabs.flush_pending_saves()
        try:
            text = self._library.read_note(name)
        except (OSError, UnicodeDecodeError) as error:
            self.status_message.emit(
                NOTE_OPEN_FAILED_TEMPLATE.format(name=name, error=error)
            )
            return False
        self._tabs.editor.open_note(name, text)
        self.note_loaded.emit()
        return True

    def save_note(self, name: str, text: str) -> None:
        """Write a note; on failure the editor keeps it for a retry.

        The library stamps lastmod into the file only; the open editor
        keeps its text so the user's undo history stays intact.
        """
        if not self.save_and_report(
            lambda: self._library.save_note(name, text)
        ):
            self._tabs.editor.save_failed(name)

    def save_and_report(self, write: Callable[[], None]) -> bool:
        """Run a save, show its time or its error, and return success."""
        try:
            write()
        except OSError as error:
            self.status_message.emit(SAVE_FAILED_TEMPLATE.format(error=error))
            return False
        saved_at = datetime.now().strftime(STATUS_TIME_FORMAT)
        self.status_message.emit(SAVED_TEMPLATE.format(time=saved_at))
        return True
