"""File > Import Markdown Folder: ask, import with progress, summarise."""

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QProgressDialog, QWidget

from plainpad.config import IMPORT_PROGRESS_LABEL, IMPORT_STATUS_TEMPLATE
from plainpad.gui.editor_tab import EditorTab
from plainpad.gui.import_dialog import ImportDialog
from plainpad.gui.import_summary import ImportSummaryDialog
from plainpad.library import Library
from plainpad.models import ImportOptions, ImportReport

# Kept here, not in config.py, only while another change is editing it.
IMPORT_FAILED_TEMPLATE = "Could not import {folder}: {error}"


class ImportCommands(QObject):
    """Runs an import and tells MainWindow what changed."""

    # The tree needs rebuilding.
    tree_changed = pyqtSignal()
    # A message for the status bar.
    status_message = pyqtSignal(str)

    def __init__(
        self, library: Library, editor: EditorTab, window: QWidget
    ) -> None:
        """Remember the collaborators; ``window`` parents the dialogs."""
        super().__init__(window)
        self._library = library
        self._editor = editor
        self._window = window

    def run(self) -> None:
        """Ask what to import, import it, and show the summary."""
        self._editor.flush()
        dialog = ImportDialog(self._window, self._library.static_folder_for)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        report = self.import_with_progress(dialog.options())
        if report is not None:
            ImportSummaryDialog(self._window, report).exec()
            count = sum(len(names) for names in report.imported.values())
            self.status_message.emit(IMPORT_STATUS_TEMPLATE.format(n=count))
        # Notes imported before a failure should show up too.
        self.tree_changed.emit()

    def import_with_progress(
        self, options: ImportOptions
    ) -> ImportReport | None:
        """Import under a modal progress box that can cancel.

        Returns None, after reporting the error in the status bar, when
        the import fails outside the importer's per-file handling.
        """
        progress = QProgressDialog(self._window)
        progress.setLabelText(IMPORT_PROGRESS_LABEL)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)

        def update(done: int, total: int) -> bool:
            """Show progress; False when the user cancelled."""
            progress.setMaximum(total)
            progress.setValue(done)
            QApplication.processEvents()
            return not progress.wasCanceled()

        try:
            return self._library.import_folder(options, update)
        except (OSError, ValueError) as error:
            self.status_message.emit(
                IMPORT_FAILED_TEMPLATE.format(
                    folder=options.folder, error=error
                )
            )
            return None
        finally:
            progress.close()
