"""Timezone-aware times for notes: now, file times, and timestamp names."""

import re
from datetime import datetime
from pathlib import Path

from plainpad.config import TIMESTAMP_FORMAT, TIMESTAMP_NAME_PATTERN

_NAME_RE = re.compile(TIMESTAMP_NAME_PATTERN)


def local_now() -> datetime:
    """The current time, aware, in the local zone."""
    return datetime.now().astimezone()


def _aware(seconds: float) -> datetime:
    """An aware local datetime for a POSIX timestamp."""
    return datetime.fromtimestamp(seconds).astimezone()


def created_time(path: Path) -> datetime:
    """When the file was created; its mtime where the OS has no birth."""
    info = path.stat()
    return _aware(getattr(info, "st_birthtime", info.st_mtime))


def modified_time(path: Path) -> datetime:
    """When the file was last modified."""
    return _aware(path.stat().st_mtime)


def time_from_timestamp_name(name: str) -> datetime | None:
    """The time a timestamp note name encodes, or None for other names."""
    match = _NAME_RE.fullmatch(name)
    if match is None:
        return None
    try:
        return datetime.strptime(
            match.group(1), TIMESTAMP_FORMAT).astimezone()
    except ValueError:
        return None
