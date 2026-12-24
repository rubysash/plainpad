"""The single entry point the GUI uses for notes and categories.

Library keeps NoteStore and CategoryIndex consistent with each other. For
example, renaming a note must rename the file and carry its category over.
The GUI never touches NoteStore or CategoryIndex directly.
"""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from plainpad.categories import CategoryIndex, CategoryNameError
from plainpad.config import (
    IMAGES_DIR_NAME,
    IMPORT_OVERLAPS_DATA_TEXT,
    INDEX_FILE_NAME,
    NOTES_DIR_NAME,
    TRASH_DIR_NAME,
    UNCATEGORIZED_ID,
)
from plainpad.atomic_file import write_bytes_atomically
from plainpad.data_folder import copy_data_folder, folders_overlap
from plainpad.crud import NoteNameError, NoteStore
from plainpad.docx_export import DocxExporter
from plainpad.export_html import ExportHtmlBuilder
from plainpad.file_times import local_now
from plainpad.folder_import import FolderImporter, find_static_folder
from plainpad.frontmatter import body_of, has_standard_field, new_block
from plainpad.frontmatter_backfill import add_missing_frontmatter
from plainpad.frontmatter_edit import with_lastmod, with_title_renamed
from plainpad.image_embedding import ImageEmbedder, PngCopy
from plainpad.image_links import image_link_for, image_names_in
from plainpad.image_sources import ImageSourceError, ImageSourceReader
from plainpad.images import ImageFormatError, ImageStore
from plainpad.models import (
    Category,
    CategoryListing,
    ExportedNote,
    ExportJob,
    ImportedText,
    ImportOptions,
    ImportReport,
)
from plainpad.render import MarkdownRenderer
from plainpad.rich_export import RichTextExporter
from plainpad.rich_import import RichTextImporter
from plainpad.search import find_matching_notes

# Re-exported so the GUI can catch them without importing layer 1.
__all__ = [
    "Library",
    "NoteNameError",
    "CategoryNameError",
    "ImageFormatError",
    "ImageSourceError",
]


class Library:
    """Notes, categories, images, and search behind one interface."""

    def __init__(
        self,
        data_dir: Path,
        sources: ImageSourceReader | None = None,
        clock: Callable[[], datetime] = local_now,
    ) -> None:
        """Open the data folder, creating it and its contents if needed.

        Builds the NoteStore, ImageStore, and CategoryIndex, then
        reconciles the index with the note files actually present.
        ``sources`` fetches pasted images; tests pass one that stays off
        the network. ``clock`` supplies the time stamped into frontmatter.
        Notes without frontmatter get a block before anything else runs.
        """
        self._clock = clock
        self._data_dir = data_dir
        trash_dir = data_dir / TRASH_DIR_NAME
        self._notes = NoteStore(data_dir / NOTES_DIR_NAME, trash_dir)
        self._images = ImageStore(
            data_dir / IMAGES_DIR_NAME, trash_dir / IMAGES_DIR_NAME
        )
        self._sources = sources or ImageSourceReader()
        self._importer = RichTextImporter(self._images, self._sources)
        renderer = MarkdownRenderer()
        self._embedder = ImageEmbedder(self._images)
        self._exporter = RichTextExporter(renderer, self._embedder)
        self._export_html = ExportHtmlBuilder(
            renderer, self._notes.folder, self._sources
        )
        self._docx = DocxExporter(self._export_html)
        add_missing_frontmatter(self._notes, trash_dir, clock())
        self._index = CategoryIndex(data_dir / INDEX_FILE_NAME)
        self._index.reconcile(self._notes.names())
        self._folder_import = FolderImporter(
            self._notes, self._index, self._images, self._sources)

    # --- Reading ---------------------------------------------------------

    def listings(self) -> list[CategoryListing]:
        """Return every category with its notes, in display order."""
        listings = {
            category.category_id: CategoryListing(category)
            for category in self._index.categories()
        }
        fallback = listings[UNCATEGORIZED_ID]
        for name in self._notes.names():
            category_id = self._index.category_of(name)
            listings.get(category_id, fallback).note_names.append(name)
        return list(listings.values())

    def read_note(self, name: str) -> str:
        """Return a note's markdown text."""
        return self._notes.read(name)

    def note_exists(self, name: str) -> bool:
        """Return True if a note with this name exists."""
        return self._notes.exists(name)

    def note_path(self, name: str) -> Path:
        """Return the file a note is stored in."""
        return self._notes.path_of(name)

    def notes_folder(self) -> Path:
        """Return the folder that holds every note file."""
        return self._notes.folder

    def search(self, query: str) -> set[str]:
        """Return the names of notes matching a keyword."""
        return find_matching_notes(self._notes, query)

    # --- Notes -----------------------------------------------------------

    def create_note(self, category_id: str) -> str:
        """Create a timestamp-named note holding only frontmatter.

        Returns the new note's name.
        """
        now = self._clock()
        name = self._notes.create()
        self._notes.write(name, new_block(name, now, now))
        self._index.assign(name, category_id)
        return name

    def save_note(self, name: str, text: str) -> str:
        """Write a note's text to disk with lastmod set to now.

        Returns the text actually written.
        """
        written = text
        if has_standard_field(text):
            written = with_lastmod(text, self._clock())
        self._notes.write(name, written)
        return written

    def plain_text_of_note(self, text: str) -> str:
        """The note's text for another program: no frontmatter block.

        The single blank line that separates the block from the body goes
        with it.
        """
        body = body_of(text)
        if body is text:
            return text
        for ending in ("\r\n", "\n"):
            if body.startswith(ending):
                return body[len(ending):]
        return body

    def rename_note(self, old_name: str, new_name: str) -> bool:
        """Rename a note and keep it in the same category.

        The title in its frontmatter follows the name unless the user
        changed it; returns True if the title was rewritten. Raises
        NoteNameError if the new name is not allowed.
        """
        self._notes.rename(old_name, new_name)
        self._index.rename_note(old_name, new_name)
        try:
            text = self._notes.read(new_name)
        except UnicodeDecodeError:
            return False
        renamed = with_title_renamed(text, old_name, new_name)
        if renamed == text:
            return False
        try:
            self._notes.write(new_name, renamed)
        except OSError:
            return False
        return True

    def delete_note(self, name: str) -> None:
        """Move a note to the trash and remove it from its category."""
        self._notes.delete(name)
        self._index.forget_note(name)

    def move_note(self, name: str, category_id: str) -> None:
        """File a note under a different category."""
        self._index.assign(name, category_id)

    def data_folder(self) -> Path:
        """Return the folder that holds notes, images, trash and index."""
        return self._data_dir

    def copy_data_to(self, target: Path) -> None:
        """Copy the whole data folder into an empty ``target``, verified.

        Raises DataFolderError if the target is unsuitable or a copy
        differs from its original.
        """
        copy_data_folder(self._data_dir, target)

    # --- Images ----------------------------------------------------------

    def images_folder(self) -> Path:
        """Return the folder that holds every image file."""
        return self._images.folder

    def add_image(self, data: bytes, file_suffix: str = "") -> str:
        """Store image bytes and return the markdown link that shows them.

        Raises ImageFormatError if the bytes are not an accepted image.
        """
        return image_link_for(self._images.add(data, file_suffix))

    def add_image_from(self, address: str) -> str:
        """Store the image at a web, file, or data address; return its link.

        Raises ImageSourceError if the address cannot be read and
        ImageFormatError if what it holds is not an accepted image.
        """
        parts = urlsplit(address)
        suffix = ""
        if parts.scheme == "file":
            suffix = Path(url2pathname(parts.path)).suffix
        return self.add_image(self._sources.read(address), suffix)

    def stored_image_file(self, address: str) -> Path | None:
        """Return the stored image file an address names, if it exists.

        The address may be a note's relative link or the ``file:``
        address the View tab resolves it to. Anything else is None.
        """
        name = self._embedder.stored_name(address)
        if name is None or not self._images.exists(name):
            return None
        return self._images.path_of(name)

    def clean_up_unused_images(self) -> int:
        """Move images that no note links to into the trash.

        Trashed notes count as linking, so restoring one by hand never
        finds its pictures gone. Returns how many images were moved.
        """
        referenced: set[str] = set()
        for text in self._notes.texts_including_trash():
            referenced |= image_names_in(text)
        return self._images.trash_unused(referenced)

    # --- Rich copy and paste ---------------------------------------------

    def import_rich_text(self, html: str) -> ImportedText:
        """Convert clipboard HTML to markdown, storing its images."""
        return self._importer.markdown_from(html)

    def rich_html_of_note(self, markdown_text: str, png_copy: PngCopy) -> str:
        """Return a note as HTML with images embedded, for the clipboard."""
        return self._exporter.note_html(markdown_text, png_copy)

    def rich_html_of_selection(
        self, copied_html: str, png_copy: PngCopy
    ) -> str:
        """Return the View tab's copied HTML, theme off, images embedded."""
        return self._exporter.selection_html(copied_html, png_copy)

    def view_page(self, page_html: str, png_copy: PngCopy) -> str:
        """Return a rendered page with unshowable images as PNG copies."""
        return self._embedder.inline_for_view(page_html, png_copy)

    # --- Export to PDF and Word -----------------------------------------

    def note_export(self, name: str) -> ExportJob:
        """Return an export of one note, titled with its name."""
        note = ExportedNote(name, self.read_note(name))
        return ExportJob(name, [note], show_names=False)

    def category_export(self, category_id: str) -> ExportJob:
        """Return an export of every note in a category, in tree order."""
        listing = next(
            item for item in self.listings()
            if item.category.category_id == category_id
        )
        notes = [
            ExportedNote(name, self.read_note(name))
            for name in listing.note_names
        ]
        return ExportJob(listing.category.name, notes, show_names=True)

    def pdf_page(self, job: ExportJob) -> str:
        """Return an export as the black on white page a PDF is printed
        from."""
        return self._export_html.print_page(job)

    def write_docx(
        self,
        job: ExportJob,
        path: Path,
        png_copy: Callable[[bytes], bytes | None],
    ) -> None:
        """Write an export to ``path`` as a Word document.

        ``png_copy`` converts a picture Word cannot show to PNG, or
        returns None. The stored image itself is never changed.
        """
        write_bytes_atomically(
            path, self._docx.document_bytes(job, png_copy)
        )

    # --- Importing -------------------------------------------------------

    def import_folder(
        self,
        options: ImportOptions,
        progress: Callable[[int, int], bool],
    ) -> ImportReport:
        """Import a folder of markdown as notes; see FolderImporter.

        Raises ValueError if the folder overlaps the data folder.
        """
        if folders_overlap(options.folder, self._data_dir):
            raise ValueError(IMPORT_OVERLAPS_DATA_TEXT)
        return self._folder_import.run(options, progress)

    def static_folder_for(self, folder: Path) -> Path | None:
        """Return the Hugo static folder that goes with ``folder``."""
        return find_static_folder(folder)

    # --- Categories ------------------------------------------------------

    def create_category(self, name: str) -> Category:
        """Create a category. Raises CategoryNameError on a bad name."""
        return self._index.add(name)

    def rename_category(self, category_id: str, new_name: str) -> None:
        """Rename a category. Raises CategoryNameError on a bad name."""
        self._index.rename(category_id, new_name)

    def delete_category(self, category_id: str) -> None:
        """Delete a category; its notes move to Uncategorized."""
        self._index.remove(category_id)
