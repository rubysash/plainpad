"""Export as PDF and Export as Word Document, from the menu or the tree.

ExportCommands works out what to export (the selected category, the
selected note, or the open note), asks where to save it, and has the
Library or the PdfPrinter write it. It reports through a signal that
MainWindow connects.
"""

from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QObject, QStandardPaths
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QWidget

from plainpad.config import (
    DOCX_EXTENSION,
    DOCX_FALLBACK_IMAGE_FORMAT,
    DOCX_FILE_FILTER,
    EXPORT_FILE_NAME_FILLER,
    FORBIDDEN_NAME_CHARACTERS,
    PDF_EXTENSION,
    PDF_FILE_FILTER,
)
from plainpad.gui.dialogs import ask_for_save_path
from plainpad.gui.note_tree import NoteTree
from plainpad.gui.pdf_printer import PdfPrinter
from plainpad.gui.tab_area import TabArea
from plainpad.library import Library
from plainpad.models import ExportJob


class ExportCommands(QObject):
    """Exports the selected note or category to a PDF or Word file."""

    # A message for the status bar.
    status_message = pyqtSignal(str)

    def __init__(
        self,
        library: Library,
        tree: NoteTree,
        tabs: TabArea,
        window: QWidget,
    ) -> None:
        """Remember the collaborators; ``window`` parents the dialogs.

        The save dialog starts in the Documents folder, then wherever
        the last export went.
        """
        super().__init__(window)
        self._library = library
        self._tree = tree
        self._tabs = tabs
        self._window = window
        self._folder = Path(
            QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.DocumentsLocation
            )
        )
        self._printer = PdfPrinter(self)
        self._printer.finished.connect(
            lambda path: self.status_message.emit(f"Exported {path}")
        )
        self._printer.failed.connect(
            lambda path, reason: self.status_message.emit(
                f"Could not export {path}: {reason}"
            )
        )

    def export_pdf(self) -> None:
        """Export to a PDF file; the status bar says when it is done."""
        if self._printer.is_busy():
            self.status_message.emit("A PDF export is still running")
            return
        job = self.selected_job()
        if job is None:
            return
        path = self.ask_path(job, PDF_EXTENSION, PDF_FILE_FILTER)
        if path is None:
            return
        try:
            page = self._library.pdf_page(job)
        except OSError as error:
            self.status_message.emit(f"Could not export {path}: {error}")
            return
        self.status_message.emit(f"Exporting {path.name}...")
        self._printer.print_html(page, path)

    def export_docx(self) -> None:
        """Export to a Word document."""
        job = self.selected_job()
        if job is None:
            return
        path = self.ask_path(job, DOCX_EXTENSION, DOCX_FILE_FILTER)
        if path is None:
            return
        try:
            self._library.write_docx(job, path, self.png_copy)
        except OSError as error:
            self.status_message.emit(f"Could not export {path}: {error}")
            return
        self.status_message.emit(f"Exported {path}")

    def selected_job(self) -> ExportJob | None:
        """Return what to export, or None after saying why not.

        A selected category exports all its notes; otherwise the
        selected note, or failing that the open note. Pending edits are
        saved first so the export has the latest text.
        """
        self._tabs.flush_pending_saves()
        name = self._tree.selected_note_name()
        name = name or self._tabs.editor.current_note_name()
        try:
            if self._tree.category_is_selected():
                job = self._library.category_export(
                    self._tree.selected_category_id()
                )
            elif name:
                job = self._library.note_export(name)
            else:
                self.status_message.emit(
                    "Select a note or category to export"
                )
                return None
        except (OSError, UnicodeDecodeError) as error:
            self.status_message.emit(f"Could not export: {error}")
            return None
        if not job.notes:
            self.status_message.emit(f"{job.title} has no notes to export")
            return None
        return job

    def ask_path(
        self, job: ExportJob, extension: str, file_filter: str
    ) -> Path | None:
        """Ask where to save the export; None if the user cancelled.

        The suggested name is the note's or category's, made safe for a
        file name. The extension is added if the user left it off.
        """
        name = "".join(
            EXPORT_FILE_NAME_FILLER if char in FORBIDDEN_NAME_CHARACTERS
            else char
            for char in job.title
        )
        title = f"Export {job.title} as {extension.lstrip('.').upper()}"
        path = ask_for_save_path(
            self._window, title, self._folder / f"{name}{extension}",
            file_filter,
        )
        if path is None:
            return None
        if path.suffix.casefold() != extension:
            path = path.with_name(f"{path.name}{extension}")
        self._folder = path.parent
        return path

    @staticmethod
    def png_copy(data: bytes) -> bytes | None:
        """Return a PNG copy of a picture Word cannot show, or None.

        Only the copy in the Word file is converted; the stored image
        keeps its own bytes. An animated picture keeps its first frame.
        """
        image = QImage.fromData(data)
        if image.isNull():
            return None
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buffer, DOCX_FALLBACK_IMAGE_FORMAT):
            return None
        return bytes(buffer.data())
