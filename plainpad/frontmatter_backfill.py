"""Give every existing note a frontmatter block, backing them up first."""

from datetime import datetime
from pathlib import Path

from plainpad.atomic_file import write_bytes_atomically
from plainpad.atomic_file import write_text_atomically
from plainpad.config import BACKFILL_BACKUP_TEMPLATE, TEXT_ENCODING
from plainpad.crud import NoteStore, first_unused_name, timestamp_name
from plainpad.file_times import (
    created_time, modified_time, time_from_timestamp_name)
from plainpad.frontmatter import has_standard_field
from plainpad.frontmatter_edit import with_fresh_block


def _notes_needing_a_block(store: NoteStore) -> dict[str, str]:
    """Name and text of each readable note that has no real block yet.

    Text is decoded from bytes so CRLF line endings survive.
    """
    found: dict[str, str] = {}
    for name in store.names():
        try:
            text = store.path_of(name).read_bytes().decode(TEXT_ENCODING)
        except (OSError, UnicodeDecodeError):
            continue
        if not has_standard_field(text):
            found[name] = text
    return found


def add_missing_frontmatter(
        notes: NoteStore, backup_root: Path, now: datetime) -> int:
    """Add a block to each note lacking one; return how many changed.

    The original bytes of each note are copied into a new folder in
    backup_root just before that note is written. Failures are per note
    and non-fatal; if the folder cannot be made, nothing is written.
    """
    pending = _notes_needing_a_block(notes)
    if not pending:
        return 0
    folder = _backup_folder(backup_root, now)
    if folder is None:
        return 0
    return sum(
        _backfill_note(notes, folder, name, text)
        for name, text in pending.items())


def _backup_folder(backup_root: Path, now: datetime) -> Path | None:
    """A new, empty backup folder, or None if it cannot be made."""
    name = first_unused_name(
        BACKFILL_BACKUP_TEMPLATE.format(stamp=timestamp_name(now)),
        lambda candidate: (backup_root / candidate).exists())
    folder = backup_root / name
    try:
        folder.mkdir(parents=True)
    except OSError:
        return None
    return folder


def _backfill_note(
        notes: NoteStore, folder: Path, name: str, text: str) -> int:
    """Back up then rewrite one note; 1 if changed, 0 if skipped.

    A failure leaves the note untouched: it is never written unless its
    backup succeeded, and the app must still start.
    """
    path = notes.path_of(name)
    try:
        write_bytes_atomically(folder / path.name, path.read_bytes())
        date = time_from_timestamp_name(name) or created_time(path)
        write_text_atomically(
            path, with_fresh_block(text, name, date, modified_time(path)))
    except OSError:
        return 0
    return 1
