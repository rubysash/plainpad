"""File > Clean Up Unused Images: trash pictures no note links to.

Pending edits are saved first, so an image just linked in the editor is
never counted as unused.
"""

from PyQt6.QtCore import QObject, pyqtSignal

from plainpad.config import CLEAN_UP_DONE_TEMPLATE, CLEAN_UP_FAILED_TEMPLATE
from plainpad.gui.tab_area import TabArea
from plainpad.library import Library


class ImageCleanup(QObject):
    """Moves unused images to the trash and says how many went."""

    # A message for the status bar.
    status_message = pyqtSignal(str)

    def __init__(
        self, library: Library, tabs: TabArea, parent: QObject
    ) -> None:
        """Remember the Library and the tabs whose edits come first."""
        super().__init__(parent)
        self._library = library
        self._tabs = tabs

    def run(self) -> None:
        """Save pending edits, then trash every image no note links to."""
        self._tabs.flush_pending_saves()
        try:
            moved = self._library.clean_up_unused_images()
        except OSError as error:
            self.status_message.emit(
                CLEAN_UP_FAILED_TEMPLATE.format(error=error)
            )
            return
        self.status_message.emit(CLEAN_UP_DONE_TEMPLATE.format(n=moved))
