"""The frontmatter Library keeps on notes as they are made and changed.

A new note gets a block, a save stamps lastmod, a rename carries the
title along, and at startup every older note is given a block. Other
programs get the text without it.
"""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from plainpad.config import CRLF, LF
from plainpad.crud import NoteStore
from plainpad.frontmatter import body_of, has_standard_field, new_block
from plainpad.frontmatter_backfill import add_missing_frontmatter
from plainpad.frontmatter_edit import with_lastmod, with_title_renamed


class NoteFrontmatter:
    """Writes and updates the frontmatter of the notes in one store."""

    def __init__(
        self, notes: NoteStore, clock: Callable[[], datetime]
    ) -> None:
        """Work on ``notes``; ``clock`` supplies the times stamped in."""
        self._notes = notes
        self._clock = clock

    def backfill(self, backup_root: Path) -> int:
        """Give each note without a block one, backed up in backup_root.

        Returns how many notes changed; see add_missing_frontmatter.
        """
        return add_missing_frontmatter(
            self._notes, backup_root, self._clock()
        )

    def new_note_text(self, name: str) -> str:
        """The text of a fresh note: a block and nothing else."""
        now = self._clock()
        return new_block(name, now, now)

    def stamped(self, text: str) -> str:
        """The text with lastmod set to now, if it has a real block."""
        if has_standard_field(text):
            return with_lastmod(text, self._clock())
        return text

    def follow_rename(self, old_name: str, new_name: str) -> bool:
        """Retitle a renamed note whose title still is its old name.

        Returns True if the title was rewritten. A note that cannot be
        read or written keeps its title; the rename itself stands.
        """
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

    @staticmethod
    def plain_text(text: str) -> str:
        """The note's text for another program: no frontmatter block.

        The single blank line that separates the block from the body goes
        with it.
        """
        body = body_of(text)
        if body is text:
            return text
        for ending in (CRLF, LF):
            if body.startswith(ending):
                return body[len(ending):]
        return body
