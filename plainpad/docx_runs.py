"""Inline HTML (bold, links, code, pictures) as runs in a Word paragraph.

BlockWriter lays out the blocks of a note; RunWriter fills each block's
paragraph with its text. Links become real Word hyperlinks and pictures
are embedded, scaled down to fit the page.
"""

import re
import struct
from collections.abc import Callable, Iterable
from dataclasses import replace
from io import BytesIO

from bs4 import Comment, NavigableString, PageElement, Tag
from docx.image.exceptions import (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
)
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from plainpad.config import DOCX_IMAGE_DEFAULT_ALT, DOCX_IMAGE_PLACEHOLDER
from plainpad.docx_run_style import (
    TAG_STYLES,
    RunStyle,
    last_run,
    styled_run,
)
from plainpad.export_html import ExportHtmlBuilder

# What python-docx raises for a picture it cannot read or size.
IMAGE_ERRORS = (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
    ValueError,
    struct.error,
)
# HTML collapses any run of spaces and line breaks into one space.
WHITESPACE = re.compile(r"\s+")
# A link that jumps within the page, such as a footnote's.
PAGE_ANCHOR_PREFIX = "#"
# The arrow after a footnote that jumps back to the text. Word has no
# page to jump within, so it is left out.
FOOTNOTE_BACKREF_CLASS = "footnote-backref"


class RunWriter:
    """Adds inline HTML to Word paragraphs as formatted runs."""

    def __init__(
        self,
        html: ExportHtmlBuilder,
        png_copy: Callable[[bytes], bytes | None],
        max_width: int,
    ) -> None:
        """Remember where links and pictures come from.

        ``png_copy`` converts a picture Word cannot show, such as WebP,
        or returns None. ``max_width`` is the widest a picture may be,
        in EMU; TableWriter narrows it inside table cells.
        """
        self._html = html
        self._png_copy = png_copy
        self.max_width = max_width

    def fill(
        self,
        paragraph: Paragraph,
        nodes: Iterable[PageElement],
        style: RunStyle = RunStyle(),
    ) -> None:
        """Add the whole inline content of a paragraph, then drop the
        space HTML leaves at its end."""
        self.add_all(paragraph, nodes, style)
        self.trim_end(paragraph)

    def add_all(
        self,
        paragraph: Paragraph,
        nodes: Iterable[PageElement],
        style: RunStyle = RunStyle(),
        link: BaseOxmlElement | None = None,
    ) -> None:
        """Add each node in turn; ``link`` is the hyperlink they sit in."""
        for node in list(nodes):
            self.add(paragraph, node, style, link)

    def add(
        self,
        paragraph: Paragraph,
        node: PageElement,
        style: RunStyle,
        link: BaseOxmlElement | None,
    ) -> None:
        """Add one piece of inline HTML, recursing into its children."""
        if isinstance(node, Comment):
            return
        if isinstance(node, NavigableString):
            text = WHITESPACE.sub(" ", str(node))
            # As in HTML, space at a line's start or after a space, or
            # after a list marker's tab, does not show.
            if not paragraph.text or paragraph.text[-1].isspace():
                text = text.lstrip()
            if text:
                styled_run(paragraph, style, link).text = text
        elif isinstance(node, Tag):
            if node.name == "br":
                styled_run(paragraph, style, link).add_break()
            elif node.name == "img":
                self.add_image(paragraph, node, style, link)
            elif node.name == "a" and link is None:
                self.add_link(paragraph, node, style)
            else:
                changes = TAG_STYLES.get(node.name, {})
                self.add_all(
                    paragraph, node.children, replace(style, **changes), link
                )

    def add_link(
        self, paragraph: Paragraph, tag: Tag, style: RunStyle
    ) -> None:
        """Add a link as a clickable Word hyperlink.

        Links within the page keep only their text, since the exported
        file has no anchors to jump to.
        """
        if FOOTNOTE_BACKREF_CLASS in tag.get("class", []):
            return
        href = str(tag.get("href", ""))
        if not href or href.startswith(PAGE_ANCHOR_PREFIX):
            self.add_all(paragraph, tag.children, style)
            return
        relation = paragraph.part.relate_to(
            self._html.address_of(href),
            RELATIONSHIP_TYPE.HYPERLINK,
            is_external=True,
        )
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), relation)
        paragraph._p.append(hyperlink)
        self.add_all(
            paragraph, tag.children, replace(style, underline=True), hyperlink
        )

    def add_image(
        self, paragraph: Paragraph, tag: Tag, style: RunStyle,
        link: BaseOxmlElement | None,
    ) -> None:
        """Embed a picture, or show its alt text if it cannot be."""
        run = styled_run(paragraph, style, link)
        data = self._html.image_bytes(str(tag.get("src", "")))
        if data is not None and self.place_picture(run, data):
            return
        alt = str(tag.get("alt", "")) or DOCX_IMAGE_DEFAULT_ALT
        run.text = DOCX_IMAGE_PLACEHOLDER.format(alt=alt)

    def place_picture(self, run: Run, data: bytes) -> bool:
        """Put a picture in a run, scaled to fit; return success.

        Word cannot show every format the app keeps, so a picture it
        refuses is tried once more as a PNG copy. The stored file is
        never changed.
        """
        try:
            shape = run.add_picture(BytesIO(data))
        except IMAGE_ERRORS:
            converted = self._png_copy(data)
            if converted is None:
                return False
            try:
                shape = run.add_picture(BytesIO(converted))
            except IMAGE_ERRORS:
                return False
        if shape.width > self.max_width:
            shape.height = int(shape.height * self.max_width / shape.width)
            shape.width = self.max_width
        return True

    @staticmethod
    def trim_end(paragraph: Paragraph) -> None:
        """Drop trailing spaces, such as the one before a block that
        ends a line."""
        last = last_run(paragraph)
        if last is not None and last.text.endswith(" "):
            last.text = last.text.rstrip(" ")
