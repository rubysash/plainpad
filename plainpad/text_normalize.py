"""Cleaning text pasted from office programs and AI tools.

TextNormalizer first converts smart quotes, odd dashes, the ellipsis, and
odd spaces to their plain forms. Then it keeps only an allowlist: plain
ASCII text, letters, digits, and accent marks in any language, and a few
common symbols. Everything else (emojis, hidden characters, bullets,
arrows) is removed. Every table lives in config.py.
"""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from plainpad.config import (
    NORMALIZE_DOUBLE_QUOTES,
    NORMALIZE_ELLIPSES,
    NORMALIZE_INVISIBLE_KEPT_CATEGORY,
    NORMALIZE_KEPT_CATEGORIES,
    NORMALIZE_KEPT_CONTROLS,
    NORMALIZE_KEPT_SYMBOLS,
    LINE_ENDS,
    NORMALIZE_KIND_LABELS,
    NORMALIZE_LINE_BREAKS,
    NORMALIZE_LINE_START_DASH,
    NORMALIZE_LONG_DASHES,
    NORMALIZE_NO_SPACE_AFTER,
    NORMALIZE_NO_SPACE_BEFORE,
    NORMALIZE_SHORT_DASHES,
    NORMALIZE_REMOVED_MARK,
    NORMALIZE_SINGLE_QUOTES,
)

MARK = NORMALIZE_REMOVED_MARK
# A list marker followed by nothing but removed characters and spaces.
# Markdown needs a space after the marker, so "3.X" is text, not an item.
EMPTIED_ITEM = rf"[ \t]*(?:[-*+]|\d+[.)])[ \t]+{MARK}[{MARK} \t]*"


@dataclass(frozen=True)
class NormalizeResult:
    """Cleaned text, and how many changes of each kind were made.

    ``counts`` holds only the kinds that changed, in the order of
    config.NORMALIZE_KIND_LABELS.
    """

    text: str
    counts: dict[str, int]

    @property
    def changed(self) -> bool:
        """Return True if anything was changed."""
        return bool(self.counts)

    def summary(self) -> str:
        """Return a status bar line saying what was changed."""
        if not self.changed:
            return "Nothing to normalize"
        parts = []
        for kind, count in self.counts.items():
            singular, plural = NORMALIZE_KIND_LABELS[kind]
            parts.append(f"{count} {singular if count == 1 else plural}")
        return "Normalized: " + ", ".join(parts)


def line_edges(match: re.Match[str]) -> tuple[bool, bool]:
    """Return whether a match starts a line and whether it ends one."""
    text = match.string
    at_start = match.start() == 0 or text[match.start() - 1] in LINE_ENDS
    at_end = match.end() == len(text) or text[match.end()] in LINE_ENDS
    return at_start, at_end


@lru_cache(maxsize=None)
def conversion(char: str) -> tuple[str, str] | None:
    """Return (kind, plain form) for a character to convert, or None."""
    if char in NORMALIZE_DOUBLE_QUOTES:
        return "quotes", '"'
    if char in NORMALIZE_SINGLE_QUOTES:
        return "quotes", "'"
    if char in NORMALIZE_ELLIPSES:
        return "ellipses", "..."
    if char in NORMALIZE_SHORT_DASHES:
        return "dashes", "-"
    if char in NORMALIZE_LINE_BREAKS:
        return "line_breaks", "\n"
    if char != " " and unicodedata.category(char) == "Zs":
        return "spaces", " "
    return None


@lru_cache(maxsize=None)
def is_kept(char: str) -> bool:
    """Return True if a character is on Normalize's allowlist."""
    if " " <= char <= "~" or char in NORMALIZE_KEPT_CONTROLS:
        return True
    if char in NORMALIZE_KEPT_SYMBOLS:
        return True
    point = ord(char)
    if any(low <= point <= high
           for low, high in NORMALIZE_INVISIBLE_KEPT_CATEGORY):
        return False
    return unicodedata.category(char) in NORMALIZE_KEPT_CATEGORIES


class TextNormalizer:
    """Cleans text; see SPEC.md section 4.5 for the rules."""

    def __init__(self) -> None:
        """Compile the long dash and removed-run patterns."""
        self._long_dash = re.compile(
            " *[" + re.escape(NORMALIZE_LONG_DASHES) + "]+ *"
        )
        self._removed_run = re.compile(
            f"(?P<before> *){MARK}(?: *{MARK})*(?P<after> *)"
        )
        # A list item that held only removed characters goes with its
        # line; left as a bare "-", markdown would read it as a heading
        # underline. On the last line, the newline before it goes too.
        self._emptied_item = re.compile(
            rf"\r?\n{EMPTIED_ITEM}\Z|^{EMPTIED_ITEM}(?:\r?\n|\Z)",
            re.MULTILINE,
        )

    def normalize(self, text: str) -> NormalizeResult:
        """Return ``text`` cleaned, with counts of what changed.

        Conversions come first, so a smart quote becomes a plain one
        rather than being removed, and no-break spaces around an em dash
        are plain spaces by the time the dash rule collapses them.
        """
        counts: Counter[str] = Counter()
        text = self.convert(text, counts)
        text, dashes = self._long_dash.subn(self.long_dash_form, text)
        counts["dashes"] += dashes
        marked = "".join(c if is_kept(c) else MARK for c in text)
        counts["removed"] += marked.count(MARK)
        marked = self._emptied_item.sub("", marked)
        text = self._removed_run.sub(self.gap_left, marked)
        ordered = {
            kind: counts[kind] for kind in NORMALIZE_KIND_LABELS
            if counts[kind]
        }
        return NormalizeResult(text, ordered)

    def convert(self, text: str, counts: Counter[str]) -> str:
        """Apply the one-character conversions, counting each one."""
        converted = []
        for char in text:
            rule = conversion(char)
            if rule is None:
                converted.append(char)
            else:
                counts[rule[0]] += 1
                converted.append(rule[1])
        return "".join(converted)

    def long_dash_form(self, match: re.Match[str]) -> str:
        """Return what a run of long dashes, with its spaces, becomes.

        Normally " - ". A line never ends in a space, and a line that
        starts with the dash does not get "- ", which markdown would read
        as a list item.
        """
        at_start, at_end = line_edges(match)
        if at_start:
            return NORMALIZE_LINE_START_DASH.rstrip() if at_end else (
                NORMALIZE_LINE_START_DASH
            )
        return " -" if at_end else " - "

    def gap_left(self, match: re.Match[str]) -> str:
        """Return the spacing to leave where removed characters were.

        One space stays between two words, but none at the start or end
        of a line or next to punctuation that hugs a word, so removing an
        emoji never leaves a stray space.
        """
        at_start, at_end = line_edges(match)
        if at_start or at_end or not (match["before"] or match["after"]):
            return ""
        text = match.string
        if text[match.end()] in NORMALIZE_NO_SPACE_BEFORE:
            return ""
        if text[match.start() - 1] in NORMALIZE_NO_SPACE_AFTER:
            return ""
        return " "
