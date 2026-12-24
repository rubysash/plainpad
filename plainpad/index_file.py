"""Reads and writes index.json for the category index."""

import json
from pathlib import Path

from plainpad.atomic_file import write_text_atomically
from plainpad.config import (
    CORRUPT_INDEX_SUFFIX,
    IMPORTS_KEY,
    INDEX_JSON_INDENT,
    INDEX_VERSION,
    TEXT_ENCODING,
)
from plainpad.crud import timestamp_name
from plainpad.import_record import ImportRecord


class IndexFile:
    """The JSON file on disk behind a CategoryIndex."""

    def __init__(self, path: Path) -> None:
        """Remember where the file lives."""
        self._path = path

    def load(
        self,
    ) -> tuple[dict[str, str], dict[str, str], ImportRecord]:
        """Return category names, assignments and the import record.

        A missing file loads as empty. An unreadable one is renamed aside,
        not overwritten, so the user can recover it by hand. A file from
        before imports existed has no imports key and loads with none.
        """
        try:
            data = json.loads(self._path.read_text(encoding=TEXT_ENCODING))
            names = {c["id"]: c["name"] for c in data["categories"]}
            assignments = dict(data["assignments"])
            record = ImportRecord.from_json(data.get(IMPORTS_KEY))
        except FileNotFoundError:
            return {}, {}, ImportRecord()
        except (ValueError, KeyError, TypeError, AttributeError):
            backup = f"{self._path.name}.{timestamp_name()}"
            self._path.rename(
                self._path.with_name(backup + CORRUPT_INDEX_SUFFIX)
            )
            return {}, {}, ImportRecord()
        return names, assignments, record

    def save(
        self,
        names: dict[str, str],
        assignments: dict[str, str],
        record: ImportRecord,
    ) -> None:
        """Write the whole index atomically."""
        data = {
            "version": INDEX_VERSION,
            "categories": [
                {"id": cid, "name": name} for cid, name in names.items()
            ],
            "assignments": assignments,
            IMPORTS_KEY: record.to_json(),
        }
        text = json.dumps(data, indent=INDEX_JSON_INDENT, ensure_ascii=False)
        write_text_atomically(self._path, text + "\n")
