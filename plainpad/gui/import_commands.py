"""File > Import Markdown Folder: ask, import with progress, summarise."""

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QProgressDialog, QWidget

from plainpad.config import IMPORT_PROGRESS_LABEL, IMPORT_STATUS_TEMPLATE
from plainpad.gui.editor_tab import EditorTab
from plainpad.gui.import_dialog import ImportDialog
from plainpad.gui.import_summary import ImportSummaryDialog
from plainpad.library import Library
from plainpad.models import ImportOptions, ImportReport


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
        ImportSummaryDialog(self._window, report).exec()
        count = sum(len(names) for names in report.imported.values())
        self.tree_changed.emit()
        self.status_message.emit(IMPORT_STATUS_TEMPLATE.format(n=count))

    def import_with_progress(self, options: ImportOptions) -> ImportReport:
        """Import under a modal progress box that can cancel."""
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

        report = self._library.import_folder(options, update)
        progress.close()
        return report
