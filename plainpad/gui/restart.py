"""Starting Plainpad again, for changes that apply at startup."""

import os
import sys

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QMainWindow, QMessageBox

from plainpad.config import RESTART_FAILED_TEXT, RESTART_FAILED_TITLE


def restart_application(window: QMainWindow) -> None:
    """Start a new copy of this program, then close ``window``.

    The new copy is detached so it outlives this process. ``orig_argv``
    keeps options such as ``-m plainpad``.
    """
    started = QProcess.startDetached(
        sys.executable, sys.orig_argv[1:], os.getcwd())
    if not started:
        # The setting is already saved, so only the start is missing.
        QMessageBox.warning(
            window, RESTART_FAILED_TITLE, RESTART_FAILED_TEXT)
    window.close()
