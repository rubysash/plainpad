"""Notes as a Word document, black on white like the PDF export.

Each note is rendered to HTML, the same as for the View tab, and that
HTML is laid out by BlockWriter and RunWriter.
"""

from collections.abc import Callable
from io import BytesIO

from docx import Document
from docx.shared import RGBColor

from plainpad.config import (
    DOCX_BLACK,
    DOCX_HEADING_LEVELS,
    DOCX_HEADING_STYLE,
    DOCX_TITLE_STYLE,
)
from plainpad.docx_blocks import BlockWriter
from plainpad.docx_runs import RunWriter
from plainpad.export_html import ExportHtmlBuilder
from plainpad.models import ExportJob

# The template's styles that are colored; the export makes them black.
COLORED_STYLES = (DOCX_TITLE_STYLE,) + tuple(
    DOCX_HEADING_STYLE.format(level=level) for level in DOCX_HEADING_LEVELS
)


class DocxExporter:
    """Builds a Word file from an ExportJob."""

    def __init__(self, html: ExportHtmlBuilder) -> None:
        """Remember how notes are rendered and their pictures read."""
        self._html = html

    def document_bytes(
        self, job: ExportJob, png_copy: Callable[[bytes], bytes | None]
    ) -> bytes:
        """Return the job as the bytes of a .docx file.

        A category job starts with its title, and each note after the
        first starts on a new page under its name. ``png_copy`` converts
        a picture Word cannot show to PNG, or returns None.
        """
        document = Document()
        black = RGBColor.from_string(DOCX_BLACK)
        for name in COLORED_STYLES:
            document.styles[name].font.color.rgb = black
        section = document.sections[0]
        text_width = (
            section.page_width - section.left_margin - section.right_margin
        )
        blocks = BlockWriter(RunWriter(self._html, png_copy, text_width))
        if job.show_names:
            document.add_paragraph(job.title, style=DOCX_TITLE_STYLE)
        for index, note in enumerate(job.notes):
            if index:
                document.add_page_break()
            if job.show_names:
                document.add_heading(note.name, level=1)
            blocks.add_blocks(document, self._html.note_soup(note.markdown))
        stream = BytesIO()
        document.save(stream)
        return stream.getvalue()
