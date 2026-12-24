"""The Settings > Data Folder window: shows the folder, offers actions."""

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from plainpad.config import (
    DATA_FOLDER_CLOSE_TEXT,
    DATA_FOLDER_CURRENT_LABEL,
    DATA_FOLDER_DEFAULT_NOTE,
    DATA_FOLDER_DIALOG_SIZE,
    DATA_FOLDER_DIALOG_TITLE,
    DATA_FOLDER_MOVE_TEXT,
    DATA_FOLDER_RESET_TEXT,
    DATA_FOLDER_SHOW_TEXT,
    DATA_FOLDER_USE_TEXT,
)


class DataFolderDialog(QDialog):
    """Shows the data folder and asks for a change by signal.

    It decides nothing; DataFolderCommands answers each signal.
    """

    move_requested = pyqtSignal()
    use_existing_requested = pyqtSignal()
    reset_requested = pyqtSignal()
    show_requested = pyqtSignal()

    def __init__(
        self, parent: QWidget, current: Path, is_default: bool
    ) -> None:
        """Build the window; Reset is off when already on the default."""
        super().__init__(parent)
        self.setWindowTitle(DATA_FOLDER_DIALOG_TITLE)
        self.resize(*DATA_FOLDER_DIALOG_SIZE)
        text = str(current)
        if is_default:
            text = f"{text} {DATA_FOLDER_DEFAULT_NOTE}"
        self.path_label = QLabel(text, self)
        self.path_label.setWordWrap(True)
        self.move_button = self.add_button(
            DATA_FOLDER_MOVE_TEXT, self.move_requested
        )
        self.use_button = self.add_button(
            DATA_FOLDER_USE_TEXT, self.use_existing_requested
        )
        self.reset_button = self.add_button(
            DATA_FOLDER_RESET_TEXT, self.reset_requested
        )
        self.reset_button.setEnabled(not is_default)
        self.show_button = self.add_button(
            DATA_FOLDER_SHOW_TEXT, self.show_requested
        )
        self.close_button = QPushButton(DATA_FOLDER_CLOSE_TEXT, self)
        self.close_button.clicked.connect(self.reject)
        row = QHBoxLayout()
        for button in (
            self.move_button, self.use_button, self.reset_button,
            self.show_button, self.close_button,
        ):
            row.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(DATA_FOLDER_CURRENT_LABEL, self))
        layout.addWidget(self.path_label)
        layout.addLayout(row)

    def add_button(self, text: str, signal: pyqtSignal) -> QPushButton:
        """Return a button that emits ``signal`` when clicked."""
        button = QPushButton(text, self)
        button.clicked.connect(lambda _checked=False: signal.emit())
        return button
