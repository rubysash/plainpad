"""Give every existing note a frontmatter block, backing them up first."""

from datetime import datetime
from pathlib import Path

from plainpad.atomic_file import write_bytes_atomically
from plainpad.atomic_file import write_text_atomically
from plainpad.config import BACKFILL_BACKUP_TEMPLATE, TEXT_ENCODING
from plainpad.crud import NoteStore, first_unused_name, timestamp_name
from plainpad.file_times import (
    created_time, modified_time, time_from_timestamp_name)
from plainpad.frontmatter import has_frontmatter
from plainpad.frontmatter_edit import with_missing_fields


def _notes_needing_a_block(store: NoteStore) -> dict[str, str]:
    """Name and text of each readable note that has no block yet.

    Text is decoded from bytes so CRLF line endings survive.
    """
    found: dict[str, str] = {}
    for name in store.names():
        try:
            text = store.path_of(name).read_bytes().decode(TEXT_ENCODING)
        except (OSError, UnicodeDecodeError):
            continue
        if not has_frontmatter(text):
            found[name] = text
    return found


def add_missing_frontmatter(
        notes: NoteStore, backup_root: Path, now: datetime) -> int:
    """Add a block to each note lacking one; return how many changed.

    The original bytes of every note to change are copied into a new
    folder in backup_root before any note is written.
    """
    pending = _notes_needing_a_block(notes)
    if not pending:
        return 0
    stamp = timestamp_name(now)
    folder_name = first_unused_name(
        BACKFILL_BACKUP_TEMPLATE.format(stamp=stamp),
        lambda candidate: (backup_root / candidate).exists())
    for name in pending:
        path = notes.path_of(name)
        write_bytes_atomically(
            backup_root / folder_name / path.name, path.read_bytes())
    for name, text in pending.items():
        path = notes.path_of(name)
        date = time_from_timestamp_name(name) or created_time(path)
        write_text_atomically(
            path, with_missing_fields(text, name, date, modified_time(path)))
    return len(pending)
