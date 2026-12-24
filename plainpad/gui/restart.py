"""Starting Plainpad again, for changes that apply at startup."""

import os
import sys

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QMainWindow


def restart_application(window: QMainWindow) -> None:
    """Start a new copy of this program, then close ``window``.

    The new copy is detached so it outlives this process. ``orig_argv``
    keeps options such as ``-m plainpad``.
    """
    QProcess.startDetached(sys.executable, sys.orig_argv[1:], os.getcwd())
    window.close()
