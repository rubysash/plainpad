"""Find image addresses in a note and rewrite them in place.

Only the address text changes; every other byte of the note, including
line endings and the frontmatter block, is kept.
"""

import json
import re
from collections.abc import Callable, Iterator

from plainpad import config
from plainpad.frontmatter import BOM, FrontmatterKind, find_block

Span = tuple[int, int]
_FENCE_RE = re.compile(config.MD_FENCE_PATTERN)
_INLINE_CODE_RE = re.compile(config.MD_INLINE_CODE_PATTERN, re.DOTALL)
_IMAGE_RES = tuple(re.compile(pattern) for pattern in (
    config.MD_IMAGE_PATTERN, config.HTML_IMG_SRC_PATTERN,
    config.SHORTCODE_SRC_PATTERN))
_USE_RE = re.compile(config.MD_IMAGE_USE_PATTERN)
_DEFINITION_RE = re.compile(config.MD_DEFINITION_PATTERN, re.MULTILINE)
_SCALAR_RE = re.compile(config.FRONTMATTER_SCALAR_PATTERN)
_FLOW_RE = re.compile(config.FRONTMATTER_FLOW_PATTERN)
_FLOW_ITEM_RE = re.compile(config.FRONTMATTER_FLOW_ITEM_PATTERN)
_JSON_STRING_RE = re.compile(config.JSON_STRING_PATTERN)


def _prose_ranges(text: str, start: int) -> Iterator[Span]:
    """Ranges of text outside fenced code and inline code spans."""
    fence = ""
    run_start = offset = start
    for line in text[start:].splitlines(keepends=True):
        marker = _FENCE_RE.match(line)
        if fence and marker and marker[1][0] == fence[0] and (
                len(marker[1]) >= len(fence)):
            fence, run_start = "", offset + len(line)
        elif not fence and marker:
            yield run_start, offset
            fence = marker[1]
        offset += len(line)
    if not fence:
        yield run_start, offset


def _outside_inline_code(text: str, span: Span) -> Iterator[Span]:
    """Split a prose range around its inline code spans."""
    cursor = span[0]
    for found in _INLINE_CODE_RE.finditer(text, span[0], span[1]):
        yield cursor, found.start()
        cursor = found.end()
    yield cursor, span[1]


def _group_span(found: re.Match) -> Span:
    """The span of the address group that matched."""
    group = max(i for i in range(1, found.re.groups + 1)
                if found.start(i) >= 0)
    return found.span(group)


def _used_ids(text: str, spans: list[Span]) -> set[str]:
    """Reference ids that some image refers to, case folded."""
    ids = set()
    for start, end in spans:
        for found in _USE_RE.finditer(text, start, end):
            ids.add((found[2] or found[1]).casefold())
    return ids


def _body_addresses(text: str, start: int) -> list[Span]:
    """Address spans in the body, in document order."""
    spans = [part for prose in _prose_ranges(text, start)
             for part in _outside_inline_code(text, prose)]
    used = _used_ids(text, spans)
    found_spans = []
    for begin, end in spans:
        for pattern in _IMAGE_RES:
            found_spans += [
                _group_span(m) for m in pattern.finditer(text, begin, end)]
        for m in _DEFINITION_RE.finditer(text, begin, end):
            if m[1].casefold() in used:
                found_spans.append(_group_span(m))
    return sorted(found_spans)


def _is_image(address: str) -> bool:
    """Whether a frontmatter value names an image file."""
    return address.lower().endswith(tuple(config.IMAGE_FILE_EXTENSIONS))


def _flow_addresses(line: str, offset: int) -> list[Span]:
    """Image-file values inside a one-line flow array or map."""
    flow = _FLOW_RE.match(line)
    if flow is None:
        return []
    spans = []
    for item in _FLOW_ITEM_RE.finditer(line, *flow.span(1)):
        if item[4]:
            continue
        group = item.lastindex
        if _is_image(item[group]):
            begin, stop = item.span(group)
            spans.append((offset + begin, offset + stop))
    return spans


def _text_block_addresses(text: str, start: int, end: int) -> list[Span]:
    """Image-file scalar values in a YAML or TOML block's lines."""
    spans = []
    offset = start
    for line in text[start:end].splitlines(keepends=True):
        found = _SCALAR_RE.match(line)
        if found and _is_image(found[found.lastindex]):
            begin, stop = found.span(found.lastindex)
            spans.append((offset + begin, offset + stop))
        else:
            spans += _flow_addresses(line, offset)
        offset += len(line)
    return spans


def _json_addresses(text: str, start: int, end: int) -> list[Span]:
    """Image-file string values in a JSON block, keys excluded."""
    return [found.span(1)
            for found in _JSON_STRING_RE.finditer(text, start, end)
            if not found[2] and _is_image(json.loads(f'"{found[1]}"'))]


def _frontmatter_addresses(text: str) -> tuple[list[Span], int]:
    """Address spans in the frontmatter, and where the body starts."""
    block = find_block(text)
    if block is None:
        return [], 0
    start = len(BOM) if text.startswith(BOM) else 0
    if block[0] is FrontmatterKind.JSON:
        return _json_addresses(text, start, block[1]), block[1]
    first = text.index("\n", start) + 1
    return _text_block_addresses(text, first, block[1]), block[1]


def rewrite_image_addresses(
        text: str, replace: Callable[[str], str | None]) -> str:
    """Rewrite each image address with replace; None keeps it as is."""
    head, body_start = _frontmatter_addresses(text)
    spans = head + _body_addresses(text, body_start)
    in_json = bool(head) and text.lstrip(BOM).startswith("{")
    pieces, cursor = [], 0
    for start, end in spans:
        address = text[start:end]
        if in_json and start < body_start:
            address = json.loads(f'"{address}"')
        new = replace(address)
        if new is None:
            continue
        if in_json and start < body_start:
            new = json.dumps(new, ensure_ascii=False)[1:-1]
        pieces += [text[cursor:start], new]
        cursor = end
    return "".join(pieces) + text[cursor:]
