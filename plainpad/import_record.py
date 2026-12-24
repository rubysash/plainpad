"""Remembers which source file each imported note came from.

Importing the same folder twice must not duplicate notes, so every
imported file's path is stored beside the note it became. The record keeps
its entry when the note is deleted, so a deleted note stays deleted.
"""

from pathlib import Path


class ImportRecord:
    """Maps a source file's path, ignoring case, to a note name."""

    def __init__(self, entries: dict[str, str] | None = None) -> None:
        """Start from stored entries, or empty."""
        self._entries: dict[str, str] = dict(entries or {})

    @classmethod
    def from_json(cls, data: object) -> "ImportRecord":
        """Build a record from stored JSON; anything odd gives an empty one."""
        if isinstance(data, dict) and all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in data.items()
        ):
            return cls(data)
        return cls()

    def to_json(self) -> dict[str, str]:
        """Return the entries in a form json.dumps accepts."""
        return dict(self._entries)

    def note_for(self, source: Path) -> str | None:
        """Return the note imported from ``source``, if any."""
        return self._entries.get(self._key(source))

    def add(self, source: Path, note_name: str) -> None:
        """Remember that ``source`` became the note ``note_name``."""
        self._entries[self._key(source)] = note_name

    def rename_note(self, old: str, new: str) -> None:
        """Point every entry for note ``old`` at ``new``."""
        for key, name in self._entries.items():
            if name == old:
                self._entries[key] = new

    @staticmethod
    def _key(source: Path) -> str:
        """Windows paths ignore case, so the key does too."""
        return str(source.resolve()).casefold()
