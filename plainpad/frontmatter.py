"""Hugo frontmatter as text: find, add missing fields, update fields.

Blocks are worked on line by line. YAML and TOML are never parsed into
objects, so every line the user wrote is kept byte for byte.
"""

import json
import re
from datetime import datetime
from enum import Enum

from plainpad import config

BOM = config.TEXT_BOM
_LINE_RE = re.compile(config.FRONTMATTER_LINE_PATTERN)
_SIGN_RE = re.compile(config.FRONTMATTER_SIGN_PATTERN)
_DELIMITERS = (
    config.FRONTMATTER_YAML_DELIMITER,
    config.FRONTMATTER_TOML_DELIMITER,
)


class FrontmatterKind(Enum):
    """The three block syntaxes Hugo reads."""

    YAML = config.FRONTMATTER_YAML_DELIMITER
    TOML = config.FRONTMATTER_TOML_DELIMITER
    JSON = config.FRONTMATTER_JSON_OPENER


def split_lines(text: str) -> list[str]:
    """Split text into lines that keep their endings."""
    return _LINE_RE.findall(text)


def _bare(line: str) -> str:
    """A line without its ending or trailing spaces."""
    return line.rstrip(config.LINE_ENDS).rstrip(" \t")


def json_end(text: str) -> tuple[int, dict] | None:
    """Where a leading JSON object ends, and the object."""
    start = len(BOM) if text.startswith(BOM) else 0
    if not text.startswith(config.FRONTMATTER_JSON_OPENER, start):
        return None
    try:
        data, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    for ending in (config.CRLF, config.LF):
        if text.startswith(ending, end):
            return end + len(ending), data
    return end, data


def find_block(text: str) -> tuple[FrontmatterKind, int] | None:
    """The block's kind and the offset just past its closing line."""
    lines = split_lines(text.removeprefix(BOM))
    if lines and _bare(lines[0]) in _DELIMITERS:
        delimiter = _bare(lines[0])
        offset = len(text) - len(text.removeprefix(BOM)) + len(lines[0])
        for line in lines[1:]:
            offset += len(line)
            if _bare(line) == delimiter:
                return FrontmatterKind(delimiter), offset
        return None
    found = json_end(text)
    if found is None:
        return None
    return FrontmatterKind.JSON, found[0]


def has_frontmatter(text: str) -> bool:
    """Whether the text opens with a complete block."""
    return find_block(text) is not None


def has_standard_field(text: str) -> bool:
    """Whether the text opens with a block that sets a standard field.

    A rule line or a JSON-looking paragraph can pass for a block; only
    a block with a title, date, lastmod, draft or tags is trusted.
    """
    return any(field_value(text, key) is not None
               for key in config.FRONTMATTER_FIELDS)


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
        return config.FRONTMATTER_DRAFT_TEXT
    if key == config.FRONTMATTER_TAGS_KEY:
        return config.FRONTMATTER_TAGS_TEXT
    return str(value)


def line_for(kind: FrontmatterKind, key: str, value: object) -> str:
    """One YAML or TOML line, without an ending."""
    joiner = (config.FRONTMATTER_YAML_JOINER
              if kind is FrontmatterKind.YAML
              else config.FRONTMATTER_TOML_JOINER)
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
        line_for(FrontmatterKind.YAML, key, values.get(key)) + config.LF
        for key in config.FRONTMATTER_FIELDS)
    return f"{delimiter}{config.LF}{body}{delimiter}{config.LF}{config.LF}"


def key_line_index(
        lines: list[str], kind: FrontmatterKind, key: str) -> int | None:
    """Index of the top-level line setting key within a block's lines."""
    sign = (config.FRONTMATTER_YAML_SIGN
            if kind is FrontmatterKind.YAML
            else config.FRONTMATTER_TOML_SIGN)
    pattern = re.compile(rf"{re.escape(key)}\s*{sign}")
    for index in range(1, len(lines) - 1):
        if pattern.match(lines[index]):
            return index
    return None


def field_line(text: str, key: str) -> tuple[int, str] | None:
    """Line index and text (no ending) of key in a YAML or TOML block."""
    found = find_block(text)
    if found is None or found[0] is FrontmatterKind.JSON:
        return None
    unmarked = text.removeprefix(BOM)
    end = found[1] - (len(text) - len(unmarked))
    lines = split_lines(unmarked[:end])
    index = key_line_index(lines, found[0], key)
    if index is None:
        return None
    return index, lines[index].rstrip(config.LINE_ENDS)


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
        value = json_end(text)[1].get(key)
        return None if value is None else str(value)
    line = field_line(text, key)
    if line is None:
        return None
    return _unquote(_SIGN_RE.split(line[1], maxsplit=1)[1])
