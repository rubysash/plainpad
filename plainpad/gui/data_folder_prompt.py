"""The two dialogs shown when the saved data folder cannot be found."""

from pathlib import Path

from PyQt6.QtWidgets import QFileDialog, QMessageBox

from plainpad.config import (
    MISSING_FOLDER_CHOOSE,
    MISSING_FOLDER_DEFAULT,
    MISSING_FOLDER_QUIT,
    MISSING_FOLDER_RETRY,
    MISSING_FOLDER_TEXT,
    MISSING_FOLDER_TITLE,
    PICK_DATA_FOLDER_TITLE,
)
from plainpad.data_folder import StartupChoice


def ask_about_missing_folder(path: Path) -> StartupChoice:
    """Ask what to do about a data folder that cannot be found."""
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(MISSING_FOLDER_TITLE)
    box.setText(MISSING_FOLDER_TEXT.format(path=path))
    role = QMessageBox.ButtonRole.ActionRole
    choices = {
        box.addButton(MISSING_FOLDER_RETRY, role): StartupChoice.RETRY,
        box.addButton(MISSING_FOLDER_DEFAULT, role): (
            StartupChoice.USE_DEFAULT
        ),
        box.addButton(MISSING_FOLDER_CHOOSE, role): StartupChoice.CHOOSE,
        box.addButton(MISSING_FOLDER_QUIT, role): StartupChoice.QUIT,
    }
    box.exec()
    return choices.get(box.clickedButton(), StartupChoice.QUIT)


def pick_data_folder() -> Path | None:
    """Let the user pick a folder; return None if they cancel."""
    chosen = QFileDialog.getExistingDirectory(None, PICK_DATA_FOLDER_TITLE)
    return Path(chosen) if chosen else None
