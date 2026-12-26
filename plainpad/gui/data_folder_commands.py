"""Settings > Data Folder: move, switch, or reset the data folder.

A change is saved in the session settings and takes effect after a
restart, because the Library is built once at startup.
"""

from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QFileDialog, QMainWindow, QMessageBox

from plainpad.config import (
    DATA_DIR,
    DATA_FOLDER_COPY_FAILED_TEMPLATE,
    DATA_FOLDER_IN_USE_TEXT,
    DATA_FOLDER_MESSAGE_TITLE,
    DATA_FOLDER_MOVE_PICK_TITLE,
    DATA_FOLDER_NOT_DATA_TEXT,
    DATA_FOLDER_NOT_EMPTY_TEXT,
    DATA_FOLDER_OLD_STILL_TEMPLATE,
    DATA_FOLDER_SHOW_OLD_TEXT,
    DATA_FOLDER_START_EMPTY_QUESTION,
    DATA_FOLDER_UNSAVED_TEXT,
    DATA_FOLDER_USE_PICK_TITLE,
    NOTES_DIR_NAME,
)
from plainpad.data_folder import (
    DataFolderError,
    holds_plainpad_data,
    is_empty_folder,
    same_folder,
)
from plainpad.desktop_launch import DesktopLauncher
from plainpad.gui.data_folder_dialog import DataFolderDialog
from plainpad.gui.dialogs import confirm
from plainpad.gui.session import SessionMemory
from plainpad.gui.tab_area import TabArea
from plainpad.library import Library


class DataFolderCommands(QObject):
    """Carries out the actions of the Data Folder window."""

    def __init__(
        self,
        library: Library,
        tabs: TabArea,
        session: SessionMemory,
        launcher: DesktopLauncher,
        window: QMainWindow,
        restart: Callable[[], None],
    ) -> None:
        """Remember the collaborators; ``restart`` relaunches the app."""
        super().__init__(window)
        self._library = library
        self._tabs = tabs
        self._session = session
        self._launcher = launcher
        self._window = window
        self._restart = restart

    def open_dialog(self) -> None:
        """Show the Data Folder window and answer its requests."""
        current = self._library.data_folder()
        dialog = DataFolderDialog(
            self._window, current, same_folder(current, DATA_DIR)
        )
        dialog.move_requested.connect(
            lambda: self.pick_and_run(DATA_FOLDER_MOVE_PICK_TITLE,
                                      self.move_to, dialog)
        )
        dialog.use_existing_requested.connect(
            lambda: self.pick_and_run(DATA_FOLDER_USE_PICK_TITLE,
                                      self.use_existing, dialog)
        )
        dialog.reset_requested.connect(self.reset_to_default)
        dialog.show_requested.connect(
            lambda: self._launcher.show_in_file_browser(current)
        )
        dialog.exec()

    def pick_and_run(
        self,
        title: str,
        action: Callable[[Path], bool],
        dialog: DataFolderDialog,
    ) -> None:
        """Ask for a folder, run ``action`` on it, close on success."""
        chosen = QFileDialog.getExistingDirectory(
            dialog, title, str(self._library.data_folder())
        )
        if chosen and action(Path(chosen)):
            dialog.accept()

    def tell(self, text: str) -> None:
        """Show a message about the data folder."""
        QMessageBox.warning(self._window, DATA_FOLDER_MESSAGE_TITLE, text)

    def ready_to_change(self) -> bool:
        """Save pending edits; False, with a message, if some remain."""
        self._tabs.flush_pending_saves()
        if self._tabs.has_unsaved_changes():
            self.tell(DATA_FOLDER_UNSAVED_TEXT)
            return False
        return True

    def move_to(self, target: Path) -> bool:
        """Copy the data into an empty ``target`` and switch to it."""
        if not self.ready_to_change():
            return False
        if not is_empty_folder(target):
            self.tell(DATA_FOLDER_NOT_EMPTY_TEXT)
            return False
        old = self._library.data_folder()
        try:
            self._library.copy_data_to(target)
        except (DataFolderError, OSError) as error:
            self.tell(DATA_FOLDER_COPY_FAILED_TEMPLATE.format(error=error))
            return False
        self._session.save_data_folder(target)
        self.offer_old_folder(old)
        self._restart()
        return True

    def use_existing(self, target: Path) -> bool:
        """Switch to a folder that holds data, or an empty one if allowed.

        The folder already in use is refused with a message, since a
        restart into it would change nothing.
        """
        if same_folder(target, self._library.data_folder()):
            self.tell(DATA_FOLDER_IN_USE_TEXT)
            return False
        return self.switch_to(target, target)

    def switch_to(self, target: Path, remembered: Path | None) -> bool:
        """Validate ``target``, store ``remembered`` and restart.

        ``remembered`` is None for the default folder, so the setting is
        removed rather than pinned to the default's path.
        """
        if not self.ready_to_change():
            return False
        if not holds_plainpad_data(target):
            if not is_empty_folder(target):
                self.tell(DATA_FOLDER_NOT_DATA_TEXT)
                return False
            if not confirm(
                self._window,
                DATA_FOLDER_MESSAGE_TITLE,
                DATA_FOLDER_START_EMPTY_QUESTION,
            ):
                return False
        if remembered is not None and not self.make_notes_folder(target):
            return False
        self._session.save_data_folder(remembered)
        self._restart()
        return True

    def make_notes_folder(self, target: Path) -> bool:
        """Make ``target``'s notes folder, which marks it as set up.

        Without it the next start finds the folder "missing" again.
        """
        try:
            (target / NOTES_DIR_NAME).mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self.tell(DATA_FOLDER_COPY_FAILED_TEMPLATE.format(error=error))
            return False
        return True

    def reset_to_default(self) -> bool:
        """Go back to the default data folder; nothing if already on it."""
        if same_folder(self._library.data_folder(), DATA_DIR):
            return False
        return self.switch_to(DATA_DIR, None)

    def offer_old_folder(self, old: Path) -> None:
        """Say where the old data folder is, with a button to open it."""
        box = QMessageBox(self._window)
        box.setWindowTitle(DATA_FOLDER_MESSAGE_TITLE)
        box.setText(DATA_FOLDER_OLD_STILL_TEMPLATE.format(old=old))
        show = box.addButton(
            DATA_FOLDER_SHOW_OLD_TEXT, QMessageBox.ButtonRole.ActionRole
        )
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if box.clickedButton() is show:
            self._launcher.show_in_file_browser(old)
