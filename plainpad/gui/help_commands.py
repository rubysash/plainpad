"""The Help menu: Keyboard Shortcuts, Images and Pasting, and About.

Help pages are markdown files in ``plainpad/help/``, rendered each time
one is opened.
"""

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QMainWindow

from plainpad.config import (
    HELP_OPEN_FAILED_TEMPLATE,
    IMAGES_HELP_FILE,
    IMAGES_HELP_TITLE,
    TEXT_ENCODING,
)
from plainpad.gui.dialogs import show_about
from plainpad.gui.help_dialog import HelpDialog
from plainpad.gui.shortcuts_dialog import ShortcutsDialog
from plainpad.render import MarkdownRenderer


class HelpCommands(QObject):
    """Opens the Help menu's windows over the main window."""

    # A message for the status bar.
    status_message = pyqtSignal(str)

    def __init__(self, window: QMainWindow) -> None:
        """Open every Help window over ``window``."""
        super().__init__(window)
        self._window = window

    def show_shortcuts(self) -> None:
        """List every menu item that has a keyboard shortcut."""
        ShortcutsDialog(self._window, self._window.menuBar()).exec()

    def show_images_help(self) -> None:
        """Open Help > Images and Pasting, rendered from its file."""
        try:
            text = IMAGES_HELP_FILE.read_text(encoding=TEXT_ENCODING)
        except (OSError, UnicodeDecodeError) as error:
            self.status_message.emit(
                HELP_OPEN_FAILED_TEMPLATE.format(error=error)
            )
            return
        html = MarkdownRenderer().body_html(text)
        HelpDialog(self._window, IMAGES_HELP_TITLE, html).exec()

    def show_about(self) -> None:
        """Show the application name and version."""
        show_about(self._window)
