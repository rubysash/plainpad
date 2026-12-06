"""Print an HTML page to a PDF file with an offscreen browser page.

The page is laid out by the same engine as the View tab, so tables,
pictures, and links come out as they look there; links stay clickable
in the PDF. Printing is asynchronous: the result arrives as a signal.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from PyQt6.QtCore import QLocale, QMarginsF, QObject, QUrl, pyqtSignal
from PyQt6.QtGui import QPageLayout, QPageSize
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings

from plainpad.atomic_file import write_bytes_atomically, write_text_atomically
from plainpad.config import EXPORT_PAGE_FILE_NAME, EXPORT_PAGE_MARGIN_MM


class PdfPrinter(QObject):
    """Prints one page at a time to a PDF file."""

    # The PDF was written: its path.
    finished = pyqtSignal(str)
    # The PDF could not be written: its path and the reason.
    failed = pyqtSignal(str, str)

    def __init__(self, parent: QObject) -> None:
        """Create the hidden page, with JavaScript off as in the View tab.

        The page is a child of ``parent`` so it is deleted with the
        window, before the application goes away.
        """
        super().__init__(parent)
        self._page = QWebEnginePage(self)
        self._page.settings().setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptEnabled, False
        )
        self._page.loadFinished.connect(self.on_loaded)
        self._target: Path | None = None
        self._folder: TemporaryDirectory[str] | None = None

    def is_busy(self) -> bool:
        """Return True while a PDF is still being made."""
        return self._target is not None

    def print_html(self, html: str, target: Path) -> None:
        """Start printing ``html`` to the PDF file ``target``.

        The page goes through a temporary file, since one set from a
        string may be at most 2 MB.
        """
        self._target = target
        self._folder = TemporaryDirectory(ignore_cleanup_errors=True)
        page_file = Path(self._folder.name) / EXPORT_PAGE_FILE_NAME
        try:
            write_text_atomically(page_file, html)
        except OSError as error:
            self.end_job()
            self.failed.emit(str(target), str(error))
            return
        self._page.load(QUrl.fromLocalFile(str(page_file)))

    def on_loaded(self, ok: bool) -> None:
        """Print the page once it and its pictures have loaded."""
        if self._target is None:
            return
        if not ok:
            target = self.end_job()
            self.failed.emit(str(target), "the page could not be laid out")
            return
        self._page.printToPdf(self.on_printed, self.page_layout())

    def on_printed(self, data: bytes) -> None:
        """Write the printed bytes to the target file and report."""
        target = self.end_job()
        if not data:
            self.failed.emit(str(target), "nothing was printed")
            return
        try:
            write_bytes_atomically(target, bytes(data))
        except OSError as error:
            self.failed.emit(str(target), str(error))
            return
        self.finished.emit(str(target))

    def end_job(self) -> Path:
        """Forget the current job, remove its temporary file, and return
        the target it had."""
        target = self._target
        self._target = None
        if self._folder is not None:
            self._folder.cleanup()
            self._folder = None
        return target

    @staticmethod
    def page_layout() -> QPageLayout:
        """Return Letter paper in the US and A4 elsewhere, portrait."""
        us = QLocale.MeasurementSystem.ImperialUSSystem
        size = QPageSize.PageSizeId.A4
        if QLocale.system().measurementSystem() == us:
            size = QPageSize.PageSizeId.Letter
        margin = EXPORT_PAGE_MARGIN_MM
        return QPageLayout(
            QPageSize(size),
            QPageLayout.Orientation.Portrait,
            QMarginsF(margin, margin, margin, margin),
            QPageLayout.Unit.Millimeter,
        )
