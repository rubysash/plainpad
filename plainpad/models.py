"""Plain data classes passed between the storage layer and the GUI."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Category:
    """A user-defined topic that notes can be filed under.

    The id never changes. The name is what the user sees and may be
    renamed freely.
    """

    category_id: str
    name: str


@dataclass(frozen=True)
class Theme:
    """A look for the app: a folder name and the label shown in the menu."""

    name: str
    label: str


@dataclass(frozen=True)
class RenderedPage:
    """A note rendered for the View tab.

    ``code_blocks`` holds the plain text of each code block in page order;
    the page's Nth copy link refers to the Nth entry.
    """

    html: str
    code_blocks: list[str]


@dataclass(frozen=True)
class ImportedText:
    """Formatted clipboard content turned into markdown for a note.

    ``images_missed`` counts pictures that could not be copied into the
    image folder; those still point at their original address.
    """

    markdown: str
    images_missed: int


@dataclass
class CategoryListing:
    """One category together with the names of the notes inside it.

    This is the shape the sidebar tree is built from.
    """

    category: Category
    note_names: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ExportedNote:
    """One note going into an exported file: its name and markdown."""

    name: str
    markdown: str


@dataclass(frozen=True)
class ExportJob:
    """What goes into one exported PDF or Word file.

    ``title`` names the file's contents. A category export shows it at
    the top and each note's name above that note (``show_names``); a
    single note shows neither, since the note speaks for itself.
    """

    title: str
    notes: list[ExportedNote]
    show_names: bool


@dataclass(frozen=True)
class ImportOptions:
    """What the user chose for importing a folder of markdown."""

    folder: Path
    static_folder: Path | None
    download_web_images: bool


@dataclass
class ImportReport:
    """What an import did, for the summary shown afterwards.

    ``failed`` holds each file that could not be imported and why; the
    rest of the import carried on without it.
    """

    imported: dict[str, list[str]] = field(default_factory=dict)
    images_copied: int = 0
    images_left: list[tuple[str, str]] = field(default_factory=list)
    already_imported: list[Path] = field(default_factory=list)
    converted: list[Path] = field(default_factory=list)
    without_frontmatter: list[str] = field(default_factory=list)
    failed: list[tuple[Path, str]] = field(default_factory=list)
    cancelled: bool = False
