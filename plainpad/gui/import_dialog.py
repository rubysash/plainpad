"""The window that asks which folder of markdown to import."""

from pathlib import Path
from typing import Callable

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from plainpad.config import (
    IMPORT_BROWSE_FOLDER_TITLE,
    IMPORT_BROWSE_TEXT,
    IMPORT_BUTTON_TEXT,
    IMPORT_DIALOG_SIZE,
    IMPORT_DIALOG_TITLE,
    IMPORT_DOWNLOAD_TEXT,
    IMPORT_FOLDER_LABEL,
    IMPORT_STATIC_LABEL,
)
from plainpad.models import ImportOptions


class ImportDialog(QDialog):
    """Collects the folder, its static folder, and the image choice."""

    def __init__(
        self,
        parent: QWidget,
        find_static: Callable[[Path], Path | None],
    ) -> None:
        """Build the form; ``find_static`` guesses the static folder."""
        super().__init__(parent)
        self._find_static = find_static
        self.setWindowTitle(IMPORT_DIALOG_TITLE)
        self.resize(*IMPORT_DIALOG_SIZE)
        self.folder_field = QLineEdit(self)
        self.static_field = QLineEdit(self)
        self.download_box = QCheckBox(IMPORT_DOWNLOAD_TEXT, self)
        form = QFormLayout()
        form.addRow(IMPORT_FOLDER_LABEL, self.row_with_browse(
            self.folder_field, self.browse_folder))
        form.addRow(IMPORT_STATIC_LABEL, self.row_with_browse(
            self.static_field, self.browse_static))
        form.addRow(self.download_box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.import_button = buttons.addButton(
            IMPORT_BUTTON_TEXT, QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.import_button.setEnabled(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.folder_field.textChanged.connect(self.update_import_button)

    def row_with_browse(self, field: QLineEdit, slot: Callable) -> QHBoxLayout:
        """Return ``field`` beside a Browse button that calls ``slot``."""
        row = QHBoxLayout()
        button = QPushButton(IMPORT_BROWSE_TEXT, self)
        button.clicked.connect(lambda _checked=False: slot())
        row.addWidget(field)
        row.addWidget(button)
        return row

    def update_import_button(self) -> None:
        """Enable Import only while a folder is set."""
        self.import_button.setEnabled(bool(self.folder_field.text().strip()))

    def choose(self, start: str) -> str:
        """Ask for a folder and return it, or an empty string."""
        return QFileDialog.getExistingDirectory(
            self, IMPORT_BROWSE_FOLDER_TITLE, start
        )

    def browse_folder(self) -> None:
        """Pick the folder to import."""
        chosen = self.choose(self.folder_field.text())
        if chosen:
            self.set_folder(Path(chosen))

    def browse_static(self) -> None:
        """Pick the site's static folder."""
        chosen = self.choose(self.static_field.text())
        if chosen:
            self.static_field.setText(chosen)

    def set_folder(self, folder: Path) -> None:
        """Set the folder and fill the static field with the guess."""
        self.folder_field.setText(str(folder))
        found = self._find_static(folder)
        self.static_field.setText(str(found) if found else "")

    def options(self) -> ImportOptions:
        """Return what the user chose."""
        static = self.static_field.text().strip()
        return ImportOptions(
            Path(self.folder_field.text().strip()),
            Path(static) if static else None,
            self.download_box.isChecked(),
        )
