"""Application entry point.

Builds the storage objects and shows the main window, which applies the
saved theme. This is the only module that knows how all three layers are
constructed.
"""

import sys

# WebEngine must be imported before the QApplication is created.
from PyQt6 import QtWebEngineWidgets  # noqa: F401
from PyQt6.QtWidgets import QApplication

from plainpad.config import (
    APP_NAME,
    ORGANIZATION_NAME,
    THEMES_DIR,
)
from plainpad.data_folder import resolve_data_folder
from plainpad.desktop_launch import DesktopLauncher
from plainpad.gui.data_folder_prompt import (
    ask_about_missing_folder,
    pick_data_folder,
)
from plainpad.gui.main_window import MainWindow
from plainpad.gui.session import SessionMemory
from plainpad.library import Library
from plainpad.theme_store import ThemeStore


def main() -> int:
    """Start Plainpad and return the process exit code."""
    application = QApplication(sys.argv)
    # QSettings reads these to decide where the session is remembered.
    application.setOrganizationName(ORGANIZATION_NAME)
    application.setApplicationName(APP_NAME)

    memory = SessionMemory()
    # Before Library: building one creates its folders, which would
    # replace a missing saved folder with an empty one.
    data_dir = resolve_data_folder(
        memory.data_folder(),
        ask_about_missing_folder,
        pick_data_folder,
        memory.save_data_folder,
    )
    if data_dir is None:
        return 0

    window = MainWindow(
        Library(data_dir), ThemeStore(THEMES_DIR), DesktopLauncher()
    )
    window.show()
    exit_code = application.exec()
    # WebEngine crashes if a page outlives its profile, which goes away
    # with the application, so the window and its View tab go first.
    del window
    return exit_code
