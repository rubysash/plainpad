"""Hugo frontmatter as text: find, add missing fields, update fields.

Blocks are worked on line by line. YAML and TOML are never parsed into
objects, so every line the user wrote is kept byte for byte.
"""

import json
import re
from datetime import datetime
from enum import Enum

from plainpad import config

_BOM = "\ufeff"
_LINE_RE = re.compile(r"[^\n]*\n|[^\n]+")
_DELIMITERS = (
    config.FRONTMATTER_YAML_DELIMITER,
    config.FRONTMATTER_TOML_DELIMITER,
)


class FrontmatterKind(Enum):
    """The three block syntaxes Hugo reads."""

    YAML = "---"
    TOML = "+++"
    JSON = "{"


def _lines(text: str) -> list[str]:
    """Split text into lines that keep their endings."""
    return _LINE_RE.findall(text)


def _bare(line: str) -> str:
    """A line without its ending or trailing spaces."""
    return line.rstrip("\r\n").rstrip(" \t")


def _json_end(text: str) -> tuple[int, dict] | None:
    """Where a leading JSON object ends, and the object."""
    start = len(_BOM) if text.startswith(_BOM) else 0
    if not text.startswith("{", start):
        return None
    try:
        data, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    for ending in ("\r\n", "\n"):
        if text.startswith(ending, end):
            return end + len(ending), data
    return end, data


def find_block(text: str) -> tuple[FrontmatterKind, int] | None:
    """The block's kind and the offset just past its closing line."""
    lines = _lines(text.removeprefix(_BOM))
    if lines and _bare(lines[0]) in _DELIMITERS:
        delimiter = _bare(lines[0])
        offset = len(text) - len(text.removeprefix(_BOM)) + len(lines[0])
        for line in lines[1:]:
            offset += len(line)
            if _bare(line) == delimiter:
                return FrontmatterKind(delimiter), offset
        return None
    found = _json_end(text)
    if found is None:
        return None
    return FrontmatterKind.JSON, found[0]


def has_frontmatter(text: str) -> bool:
    """Whether the text opens with a complete block."""
    return find_block(text) is not None


def body_of(text: str) -> str:
    """The text with any frontmatter block removed."""
    block = find_block(text)
    return text if block is None else text[block[1]:]


def format_time(when: datetime) -> str:
    """An ISO 8601 time to the second; naive times are taken as local."""
    if when.tzinfo is None:
        when = when.astimezone()
    return when.isoformat(timespec="seconds")


def _value_text(key: str, value: object) -> str:
    """The right-hand side of a YAML or TOML line for a field."""
    if key == config.FRONTMATTER_TITLE_KEY:
        return json.dumps(value, ensure_ascii=False)
    if key == config.FRONTMATTER_DRAFT_KEY:
        return "false"
    if key == config.FRONTMATTER_TAGS_KEY:
        return "[]"
    return str(value)


def _line_for(kind: FrontmatterKind, key: str, value: object) -> str:
    """One YAML or TOML line, without an ending."""
    joiner = ": " if kind is FrontmatterKind.YAML else " = "
    return f"{key}{joiner}{_value_text(key, value)}"


def new_block(title: str, date: datetime, lastmod: datetime) -> str:
    """A fresh YAML block followed by a blank line."""
    values = {
        config.FRONTMATTER_TITLE_KEY: title,
        config.FRONTMATTER_DATE_KEY: format_time(date),
        config.FRONTMATTER_LASTMOD_KEY: format_time(lastmod),
    }
    delimiter = config.FRONTMATTER_YAML_DELIMITER
    body = "".join(
        _line_for(FrontmatterKind.YAML, key, values.get(key)) + "\n"
        for key in config.FRONTMATTER_FIELDS)
    return f"{delimiter}\n{body}{delimiter}\n\n"


class _LineBlock:
    """A YAML or TOML block of a text, edited one line at a time."""

    def __init__(self, text: str, kind: FrontmatterKind, end: int) -> None:
        """Split text around the block that ends at offset end."""
        self.kind = kind
        self.prefix = _BOM if text.startswith(_BOM) else ""
        self.lines = _lines(text[len(self.prefix):end])
        self.rest = text[end:]
        self.eol = "\r\n" if self.lines[0].endswith("\r\n") else "\n"

    def index_of(self, key: str) -> int | None:
        """Index of the top-level line setting key, if any."""
        sign = ":" if self.kind is FrontmatterKind.YAML else "="
        pattern = re.compile(rf"{re.escape(key)}\s*{sign}")
        for index in range(1, len(self.lines) - 1):
            if pattern.match(self.lines[index]):
                return index
        return None

    def set_line(self, key: str, value: object) -> None:
        """Replace key's line, or add it after the opening delimiter."""
        text = _line_for(self.kind, key, value)
        index = self.index_of(key)
        if index is None:
            self.lines.insert(1, text + self.eol)
            return
        ending = self.lines[index][len(self.lines[index].rstrip("\r\n")):]
        self.lines[index] = text + ending

    def text(self) -> str:
        """The whole text, edits included."""
        return self.prefix + "".join(self.lines) + self.rest


def _line_block(text: str) -> _LineBlock | None:
    """The text's YAML or TOML block, if it has one."""
    found = find_block(text)
    if found is None or found[0] is FrontmatterKind.JSON:
        return None
    return _LineBlock(text, found[0], found[1])


def _edit_json(text: str, changes: dict, only_new: bool) -> str:
    """Rewrite a JSON block with changes applied in key order."""
    start = len(_BOM) if text.startswith(_BOM) else 0
    data = json.JSONDecoder().raw_decode(text, start)[0]
    for key, value in changes.items():
        if not (only_new and key in data):
            data[key] = value
    dumped = json.dumps(
        data, indent=config.JSON_FRONTMATTER_INDENT, ensure_ascii=False)
    stop = _json_end(text)[0]
    ending = text[len(text[:stop].rstrip("\r\n")):stop]
    return text[:start] + dumped + ending + text[stop:]


def _field_values(title: str, date: datetime, lastmod: datetime) -> dict:
    """Every standard field's value, keyed by field name."""
    return {
        config.FRONTMATTER_TITLE_KEY: title,
        config.FRONTMATTER_DATE_KEY: format_time(date),
        config.FRONTMATTER_LASTMOD_KEY: format_time(lastmod),
        config.FRONTMATTER_DRAFT_KEY: False,
        config.FRONTMATTER_TAGS_KEY: [],
    }


def with_missing_fields(
        text: str, title: str, date: datetime, lastmod: datetime) -> str:
    """The text with any absent standard field added."""
    found = find_block(text)
    if found is None:
        return new_block(title, date, lastmod) + text
    values = _field_values(title, date, lastmod)
    if found[0] is FrontmatterKind.JSON:
        return _edit_json(text, values, True)
    block = _line_block(text)
    for key in reversed(config.FRONTMATTER_FIELDS):
        if block.index_of(key) is None:
            block.set_line(key, values[key])
    return block.text()


def _with_field(text: str, key: str, value: object) -> str:
    """The text with one field replaced or added; no block, unchanged."""
    found = find_block(text)
    if found is None:
        return text
    if found[0] is FrontmatterKind.JSON:
        return _edit_json(text, {key: value}, False)
    block = _line_block(text)
    block.set_line(key, value)
    return block.text()


def with_lastmod(text: str, when: datetime) -> str:
    """The text with its lastmod set to when."""
    return _with_field(
        text, config.FRONTMATTER_LASTMOD_KEY, format_time(when))


def field_line(text: str, key: str) -> tuple[int, str] | None:
    """Line index and text (no ending) of key in a YAML or TOML block."""
    block = _line_block(text)
    index = None if block is None else block.index_of(key)
    if index is None:
        return None
    return index, block.lines[index].rstrip("\r\n")


def _unquote(raw: str) -> str:
    """A YAML or TOML scalar without its quotes or trailing comment."""
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            return json.JSONDecoder().raw_decode(raw)[0]
        except ValueError:
            return raw.strip('"')
    if raw.startswith("'"):
        return raw.strip("'")
    return raw


def field_value(text: str, key: str) -> str | None:
    """The unquoted scalar value of key, or None when it is absent."""
    found = find_block(text)
    if found is None:
        return None
    if found[0] is FrontmatterKind.JSON:
        value = _json_end(text)[1].get(key)
        return None if value is None else str(value)
    line = field_line(text, key)
    if line is None:
        return None
    return _unquote(re.split(r"[:=]", line[1], maxsplit=1)[1])


def with_title_renamed(text: str, old: str, new: str) -> str:
    """The text with title set to new, only if it is still old."""
    if field_value(text, config.FRONTMATTER_TITLE_KEY) != old:
        return text
    return _with_field(text, config.FRONTMATTER_TITLE_KEY, new)
