"""Editing Hugo frontmatter: add missing fields, update single fields.

Blocks are worked on line by line. YAML and TOML are never parsed into
objects, so every line the user wrote is kept byte for byte.
"""

import json
from datetime import datetime

from plainpad import config
from plainpad.frontmatter import (
    BOM, FrontmatterKind, field_value, find_block, format_time, json_end,
    key_line_index, line_for, new_block, split_lines)


class _LineBlock:
    """A YAML or TOML block of a text, edited one line at a time."""

    def __init__(self, text: str, kind: FrontmatterKind, end: int) -> None:
        """Split text around the block that ends at offset end."""
        self.kind = kind
        self.prefix = BOM if text.startswith(BOM) else ""
        self.lines = split_lines(text[len(self.prefix):end])
        self.rest = text[end:]
        crlf = self.lines[0].endswith(config.CRLF)
        self.eol = config.CRLF if crlf else config.LF

    def index_of(self, key: str) -> int | None:
        """Index of the top-level line setting key, if any."""
        return key_line_index(self.lines, self.kind, key)

    def set_line(self, key: str, value: object) -> None:
        """Replace key's line, or add it after the opening delimiter."""
        text = line_for(self.kind, key, value)
        index = self.index_of(key)
        if index is None:
            self.lines.insert(1, text + self.eol)
            return
        bare = self.lines[index].rstrip(config.LINE_ENDS)
        ending = self.lines[index][len(bare):]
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
    start = len(BOM) if text.startswith(BOM) else 0
    data = json.JSONDecoder().raw_decode(text, start)[0]
    for key, value in changes.items():
        if not (only_new and key in data):
            data[key] = value
    dumped = json.dumps(
        data, indent=config.JSON_FRONTMATTER_INDENT, ensure_ascii=False)
    stop = json_end(text)[0]
    ending = text[len(text[:stop].rstrip(config.LINE_ENDS)):stop]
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


def with_fresh_block(
        text: str, title: str, date: datetime, lastmod: datetime) -> str:
    """The text under a new YAML block, a leading BOM kept first."""
    bom = BOM if text.startswith(BOM) else ""
    return bom + new_block(title, date, lastmod) + text[len(bom):]


def with_missing_fields(
        text: str, title: str, date: datetime, lastmod: datetime) -> str:
    """The text with any absent standard field added."""
    found = find_block(text)
    if found is None:
        return with_fresh_block(text, title, date, lastmod)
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


def with_title_renamed(text: str, old: str, new: str) -> str:
    """The text with title set to new, only if it is still old."""
    if field_value(text, config.FRONTMATTER_TITLE_KEY) != old:
        return text
    return _with_field(text, config.FRONTMATTER_TITLE_KEY, new)
