"""Everything Library sends out: rich copies, the View page, PDF and Word.

Stored images go along as ``data:`` addresses or PNG copies; the files
themselves are never changed.
"""

from collections.abc import Callable
from pathlib import Path

from plainpad.atomic_file import write_bytes_atomically
from plainpad.docx_export import DocxExporter
from plainpad.export_html import ExportHtmlBuilder
from plainpad.image_embedding import ImageEmbedder, PngCopy
from plainpad.image_sources import ImageSourceReader
from plainpad.models import CategoryListing, ExportedNote, ExportJob
from plainpad.render import MarkdownRenderer
from plainpad.rich_export import RichTextExporter


class LibraryExports:
    """Turns notes into clipboard HTML, View pages, PDFs and Word files."""

    def __init__(
        self,
        embedder: ImageEmbedder,
        notes_folder: Path,
        sources: ImageSourceReader,
    ) -> None:
        """Build the exporters over one renderer and image embedder."""
        renderer = MarkdownRenderer()
        self._embedder = embedder
        self._rich = RichTextExporter(renderer, embedder)
        self._html = ExportHtmlBuilder(renderer, notes_folder, sources)
        self._docx = DocxExporter(self._html)

    def note_html(self, markdown_text: str, png_copy: PngCopy) -> str:
        """Return a note as HTML with images embedded, for the clipboard."""
        return self._rich.note_html(markdown_text, png_copy)

    def selection_html(self, copied_html: str, png_copy: PngCopy) -> str:
        """Return the View tab's copied HTML, theme off, images embedded."""
        return self._rich.selection_html(copied_html, png_copy)

    def view_page(self, page_html: str, png_copy: PngCopy) -> str:
        """Return a rendered page with unshowable images as PNG copies."""
        return self._embedder.inline_for_view(page_html, png_copy)

    @staticmethod
    def note_job(name: str, text: str) -> ExportJob:
        """Return an export of one note, titled with its name."""
        return ExportJob(name, [ExportedNote(name, text)], show_names=False)

    @staticmethod
    def category_job(
        listing: CategoryListing, read: Callable[[str], str]
    ) -> ExportJob:
        """Return an export of a category's notes, in listing order."""
        notes = [ExportedNote(name, read(name)) for name in listing.note_names]
        return ExportJob(listing.category.name, notes, show_names=True)

    def pdf_page(self, job: ExportJob) -> str:
        """Return the black on white page a PDF is printed from."""
        return self._html.print_page(job)

    def write_docx(
        self, job: ExportJob, path: Path, png_copy: PngCopy
    ) -> None:
        """Write an export to ``path`` as a Word document."""
        write_bytes_atomically(
            path, self._docx.document_bytes(job, png_copy)
        )
