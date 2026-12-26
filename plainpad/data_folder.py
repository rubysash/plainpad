"""Copying the data folder and choosing it at startup.

Plain file work with no Qt, so the dialogs are passed in as callables.
"""

import hashlib
from collections.abc import Callable
from enum import Enum
from pathlib import Path

from plainpad.atomic_file import write_bytes_atomically
from plainpad.config import (
    DATA_DIR,
    DATA_FOLDER_COPY_MISMATCH_TEMPLATE,
    DATA_FOLDER_HASH,
    DATA_FOLDER_INSIDE_SOURCE_TEXT,
    DATA_FOLDER_PARTS,
    DATA_FOLDER_READ_CHUNK,
    DATA_FOLDER_TARGET_NOT_EMPTY_TEXT,
    INDEX_FILE_NAME,
    NOTES_DIR_NAME,
)


class DataFolderError(Exception):
    """The data folder cannot be copied or used as asked."""


class StartupChoice(Enum):
    """What the user wants when the saved data folder is missing."""

    RETRY = "retry"
    USE_DEFAULT = "use_default"
    CHOOSE = "choose"
    QUIT = "quit"


def holds_plainpad_data(folder: Path) -> bool:
    """Return True if the folder looks like a Plainpad data folder."""
    return (folder / NOTES_DIR_NAME).is_dir() or (
        folder / INDEX_FILE_NAME
    ).is_file()


def is_empty_folder(folder: Path) -> bool:
    """Return True if the folder is missing or has no entries."""
    return not folder.is_dir() or next(folder.iterdir(), None) is None


def is_missing(folder: Path) -> bool:
    """Return True if the folder or its notes folder does not exist."""
    return not (folder / NOTES_DIR_NAME).is_dir()


def folder_key(folder: Path) -> Path:
    """The folder resolved and casefolded, for comparing as Windows does."""
    return Path(str(folder.resolve()).casefold())


def same_folder(first: Path, second: Path) -> bool:
    """Whether two paths name the same folder, however spelled."""
    return folder_key(first) == folder_key(second)


def _same_or_inside(target: Path, source: Path) -> bool:
    """Whether ``target`` is ``source`` or somewhere inside it."""
    target_key = folder_key(target)
    source_key = folder_key(source)
    return target_key == source_key or source_key in target_key.parents


def folders_overlap(first: Path, second: Path) -> bool:
    """Whether two folders are the same, or one is inside the other."""
    return _same_or_inside(first, second) or _same_or_inside(second, first)


def _digest(path: Path) -> str:
    """Return the hex digest of a file's bytes."""
    hasher = hashlib.new(DATA_FOLDER_HASH)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(DATA_FOLDER_READ_CHUNK), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _files_under(source: Path) -> list[Path]:
    """Return every file in the data parts that exist, sorted."""
    found: list[Path] = []
    for part in DATA_FOLDER_PARTS:
        path = source / part
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            found.extend(p for p in path.rglob("*") if p.is_file())
    return sorted(found)


def _make_folders_under(source: Path, target: Path) -> None:
    """Recreate every existing data part folder, empty ones included.

    Without this a copied but empty notes folder would be missing, and
    the next launch would call the new data folder not found.
    """
    for part in DATA_FOLDER_PARTS:
        path = source / part
        if path.is_dir():
            for folder in [path, *path.rglob("*")]:
                if folder.is_dir():
                    (target / folder.relative_to(source)).mkdir(
                        parents=True, exist_ok=True
                    )


def copy_data_folder(source: Path, target: Path) -> None:
    """Copy the data parts of ``source`` into an empty ``target``.

    Raises DataFolderError if the target is the source, inside it, or not
    empty, or naming the first file whose copy differs from its original.
    """
    if _same_or_inside(target, source):
        raise DataFolderError(DATA_FOLDER_INSIDE_SOURCE_TEXT)
    if not is_empty_folder(target):
        raise DataFolderError(DATA_FOLDER_TARGET_NOT_EMPTY_TEXT)
    files = _files_under(source)
    _make_folders_under(source, target)
    for original in files:
        copy = target / original.relative_to(source)
        write_bytes_atomically(copy, original.read_bytes())
    for original in files:
        relative = original.relative_to(source)
        copy = target / relative
        if (
            not copy.is_file()
            or copy.stat().st_size != original.stat().st_size
            or _digest(copy) != _digest(original)
        ):
            raise DataFolderError(
                DATA_FOLDER_COPY_MISMATCH_TEMPLATE.format(path=relative)
            )


def resolve_data_folder(
    saved: Path | None,
    ask: Callable[[Path], StartupChoice],
    pick: Callable[[], Path | None],
    remember: Callable[[Path], None],
) -> Path | None:
    """Return the data folder to open, or None to quit.

    Runs before Library exists, because Library creates missing folders
    and would silently replace a missing saved folder with an empty one.
    """
    if saved is None:
        return DATA_DIR
    while is_missing(saved):
        choice = ask(saved)
        if choice is StartupChoice.USE_DEFAULT:
            return DATA_DIR
        if choice is StartupChoice.QUIT:
            return None
        if choice is StartupChoice.CHOOSE:
            picked = pick()
            if picked and (
                holds_plainpad_data(picked) or is_empty_folder(picked)
            ):
                remember(picked)
                return picked
    return saved
