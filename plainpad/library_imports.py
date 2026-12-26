"""Everything Library brings in: clipboard HTML, image addresses, folders.

Pictures that come in are stored byte for byte; markdown folders become
notes filed under categories named after their subfolders.
"""

from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from plainpad.categories import CategoryIndex
from plainpad.config import IMPORT_OVERLAPS_DATA_TEXT
from plainpad.crud import NoteStore
from plainpad.data_folder import folders_overlap
from plainpad.folder_import import FolderImporter, find_static_folder
from plainpad.image_sources import FILE_SCHEME, ImageSourceReader
from plainpad.images import ImageStore
from plainpad.models import ImportedText, ImportOptions, ImportReport
from plainpad.rich_import import RichTextImporter


class LibraryImports:
    """Brings outside text and pictures into one data folder."""

    def __init__(
        self,
        data_dir: Path,
        notes: NoteStore,
        index: CategoryIndex,
        images: ImageStore,
        sources: ImageSourceReader,
    ) -> None:
        """Build the importers over the data folder's stores."""
        self._data_dir = data_dir
        self._images = images
        self._sources = sources
        self._rich = RichTextImporter(images, sources)
        self._folders = FolderImporter(notes, index, images, sources)

    def rich_text(self, html: str) -> ImportedText:
        """Convert clipboard HTML to markdown, storing its images."""
        return self._rich.markdown_from(html)

    def image_from(self, address: str) -> str:
        """Store the image at a web, file, or data address; return its name.

        A file's own suffix is passed on for the formats that cannot be
        told by content. Raises ImageSourceError or ImageFormatError.
        """
        parts = urlsplit(address)
        suffix = ""
        if parts.scheme == FILE_SCHEME:
            suffix = Path(url2pathname(parts.path)).suffix
        return self._images.add(self._sources.read(address), suffix)

    def folder(
        self,
        options: ImportOptions,
        progress: Callable[[int, int], bool],
    ) -> ImportReport:
        """Import a folder of markdown as notes; see FolderImporter.

        Raises ValueError if the folder overlaps the data folder.
        """
        if folders_overlap(options.folder, self._data_dir):
            raise ValueError(IMPORT_OVERLAPS_DATA_TEXT)
        return self._folders.run(options, progress)

    @staticmethod
    def static_folder_for(folder: Path) -> Path | None:
        """Return the Hugo static folder that goes with ``folder``."""
        return find_static_folder(folder)
