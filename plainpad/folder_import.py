"""Imports a folder of markdown files as notes with frontmatter."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from plainpad import config
from plainpad.categories import CategoryIndex
from plainpad.crud import NoteStore
from plainpad.file_times import created_time, modified_time
from plainpad.frontmatter import has_frontmatter
from plainpad.frontmatter_edit import with_missing_fields
from plainpad.image_import import ImportedImages
from plainpad.image_references import rewrite_image_addresses
from plainpad.image_sources import ImageSourceReader
from plainpad.images import ImageStore
from plainpad.models import Category, ImportOptions, ImportReport


@dataclass(frozen=True)
class ImportSource:
    """One markdown file to import: where, what to call it, which topic."""

    path: Path
    name: str
    category: str | None


def find_static_folder(folder: Path) -> Path | None:
    """The static folder of the Hugo site holding ``folder``, if any."""
    for ancestor in (folder, *folder.parents):
        if ancestor.name.casefold() == config.IMPORT_CONTENT_FOLDER:
            for name in config.IMPORT_STATIC_FOLDERS:
                if (ancestor.parent / name).is_dir():
                    return ancestor.parent / name
            return None
    return None


def import_sources(folder: Path) -> list[ImportSource]:
    """Every markdown file under ``folder``, with its note name."""
    paths = [
        path for path in folder.rglob("*")
        if path.suffix.lower() in config.IMPORT_SUFFIXES and path.is_file()
    ]
    paths.sort(key=lambda path: path.relative_to(folder).as_posix().casefold())
    sources = []
    for path in paths:
        parts = path.relative_to(folder).parts
        name = path.stem
        if name.casefold() in config.IMPORT_INDEX_STEMS:
            name = path.parent.name if len(parts) > 1 else folder.name
        sources.append(
            ImportSource(path, name, parts[0] if len(parts) > 1 else None))
    return sources


def read_source_text(path: Path) -> tuple[str, bool]:
    """A file's text, and whether it was not UTF-8 and so converted."""
    data = path.read_bytes()
    if data.startswith(config.IMPORT_UTF16_BOMS):
        try:
            return data.decode(config.IMPORT_UTF16_ENCODING), True
        except UnicodeDecodeError:
            pass
    for encoding in config.IMPORT_ENCODINGS:
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        return text, encoding != config.IMPORT_UTF8_ENCODING
    raise AssertionError("latin-1 decodes every byte")


class FolderImporter:
    """Copies markdown files into the library without touching the source."""

    def __init__(
        self,
        notes: NoteStore,
        index: CategoryIndex,
        images: ImageStore,
        sources: ImageSourceReader,
    ) -> None:
        """Remember the stores an import writes to."""
        self._notes = notes
        self._index = index
        self._images = images
        self._sources = sources

    def run(
        self,
        options: ImportOptions,
        progress: Callable[[int, int], bool],
    ) -> ImportReport:
        """Import every file; progress returning False cancels."""
        report = ImportReport()
        found = ImportedImages(
            self._images, self._sources, options.static_folder,
            options.download_web_images)
        todo = import_sources(options.folder)
        for done, source in enumerate(todo):
            if not progress(done, len(todo)):
                report.cancelled = True
                break
            self._import_one(source, found, report)
        else:
            progress(len(todo), len(todo))
        report.images_copied = len(found.copied)
        return report

    def _import_one(
        self, source: ImportSource, found: ImportedImages,
        report: ImportReport,
    ) -> None:
        """Import one file; a failure is recorded and the rest go on."""
        if self._index.imported_note(source.path):
            report.already_imported.append(source.path)
            return
        try:
            self._store(source, found, report)
        except (OSError, ValueError) as error:
            # CategoryNameError is a ValueError.
            report.failed.append((source.path, str(error)))

    def _store(
        self, source: ImportSource, found: ImportedImages,
        report: ImportReport,
    ) -> None:
        """Write one file as a note and record where it went."""
        text, converted = read_source_text(source.path)
        left: list[str] = []

        def replace(address: str) -> str | None:
            new = found.address_for(address, source.path.parent)
            if new is None:
                left.append(address)
            return new

        text = rewrite_image_addresses(text, replace)
        text = with_missing_fields(
            text, source.name, created_time(source.path),
            modified_time(source.path))
        name = self._notes.add(source.name, text)
        # Record first so a stored note is never imported a second time.
        self._index.record_import(source.path, name)
        category = (self._index.find_or_add(source.category)
                    if source.category else None)
        if category is not None:
            self._index.assign(name, category.category_id)
        self._report(source, name, category, converted, left, report)

    def _report(
        self, source: ImportSource, name: str, category: Category | None,
        converted: bool, left: list[str], report: ImportReport,
    ) -> None:
        """Add one imported note to the report."""
        label = category.name if category else config.UNCATEGORIZED_NAME
        report.imported.setdefault(label, []).append(name)
        if converted:
            report.converted.append(source.path)
        report.images_left += [(name, address) for address in left]
        if not has_frontmatter(self._notes.read(name)):
            report.without_frontmatter.append(name)
