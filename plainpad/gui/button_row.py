"""The Undo, Redo, and Normalize buttons beside the menus.

The buttons share the menu bar's row, at its right end. A native menu bar
(macOS, and some Linux desktops) lives outside the window and cannot hold
widgets, so there the buttons become a fixed toolbar at the top of the
window instead.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMainWindow, QToolBar

from plainpad.config import BUTTON_ROW_OBJECT_NAME
from plainpad.gui.actions import Actions


def install_button_row(
    window: QMainWindow, actions: Actions, native_menu_bar: bool
) -> QToolBar:
    """Add the button row to ``window`` and return it.

    The buttons are the actions themselves, so they grey out whenever
    the matching menu items do.
    """
    bar = QToolBar(window)
    bar.setObjectName(BUTTON_ROW_OBJECT_NAME)
    bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    bar.addActions([actions.undo, actions.redo, actions.normalize])
    if native_menu_bar:
        bar.setMovable(False)
        window.addToolBar(bar)
    else:
        window.menuBar().setCornerWidget(bar, Qt.Corner.TopRightCorner)
    return bar
