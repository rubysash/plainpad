"""Notes rendered as plain HTML for export to PDF and Word.

Both exports start from the same HTML the View tab shows, minus the
theme. Task list checkboxes are written out as box characters, because
Word has no form controls and a printed one shows nothing useful.
"""

from html import escape
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from plainpad.config import (
    EXPORT_NOTE_HEADING_TEMPLATE,
    EXPORT_NOTE_TEMPLATE,
    EXPORT_PAGE_TEMPLATE,
    EXPORT_TITLE_TEMPLATE,
    PRINT_CSS_FILE,
    TEXT_ENCODING,
)
from plainpad.image_sources import ImageSourceError, ImageSourceReader
from plainpad.models import ExportJob
from plainpad.render import MarkdownRenderer
from plainpad.rich_export import HTML_PARSER, write_out_checkboxes


class ExportHtmlBuilder:
    """Renders notes for export and reads the pictures they show."""

    def __init__(
        self,
        renderer: MarkdownRenderer,
        notes_folder: Path,
        sources: ImageSourceReader,
    ) -> None:
        """Remember the renderer, the notes folder, and the image reader.

        Relative links in a note are resolved against ``notes_folder``.
        ``sources`` reads pictures for the Word export; tests pass one
        that stays off the network.
        """
        self._renderer = renderer
        # The trailing slash makes it a folder, not a file, to urljoin.
        self._base = f"{notes_folder.resolve().as_uri()}/"
        self._sources = sources

    def note_soup(self, markdown_text: str) -> BeautifulSoup:
        """Return a note's rendered HTML, checkboxes written out."""
        soup = BeautifulSoup(
            self._renderer.body_html(markdown_text), HTML_PARSER
        )
        write_out_checkboxes(soup)
        return soup

    def print_page(self, job: ExportJob) -> str:
        """Return the whole job as one black on white HTML page.

        Each note is a ``section.note``; the stylesheet starts every one
        after the first on a new page.
        """
        sections = []
        for note in job.notes:
            heading = ""
            if job.show_names:
                heading = EXPORT_NOTE_HEADING_TEMPLATE.format(
                    name=escape(note.name)
                )
            sections.append(
                EXPORT_NOTE_TEMPLATE.format(
                    heading=heading, body=self.note_soup(note.markdown)
                )
            )
        title = escape(job.title)
        top = EXPORT_TITLE_TEMPLATE.format(title=title)
        return EXPORT_PAGE_TEMPLATE.format(
            base=escape(self._base),
            title=title,
            css=PRINT_CSS_FILE.read_text(encoding=TEXT_ENCODING),
            body=(top if job.show_names else "") + "".join(sections),
        )

    def address_of(self, link: str) -> str:
        """Return a link from a note as a full address.

        A relative link, such as a stored image's, becomes a ``file:``
        address in the data folder; a full address is returned as is.
        """
        return urljoin(self._base, link)

    def image_bytes(self, link: str) -> bytes | None:
        """Return the picture a note's image link shows, or None.

        Web pictures are downloaded. None means the picture could not
        be read, so the export shows a placeholder instead.
        """
        try:
            return self._sources.read(self.address_of(link))
        except ImageSourceError:
            return None
