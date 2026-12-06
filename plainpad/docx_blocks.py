"""A note's HTML blocks laid out as Word paragraphs and tables.

BlockWriter walks headings, paragraphs, lists, quotes, code, tables, and
rules. Tables are TableWriter's job, and the text inside each block is
RunWriter's.
"""

from bs4 import Comment, PageElement, Tag
from docx.document import Document
from docx.shared import Emu, Pt
from docx.table import _Cell
from docx.text.paragraph import Paragraph

from plainpad.config import (
    DOCX_BULLET,
    DOCX_HEADING_LEVELS,
    DOCX_HEADING_STYLE,
    DOCX_LIST_INDENT_PT,
    DOCX_NUMBER_TEMPLATE,
    DOCX_QUOTE_INDENT_PT,
)
from plainpad.docx_borders import BOX_SIDES, add_border
from plainpad.docx_run_style import RunStyle, styled_run
from plainpad.docx_runs import RunWriter
from plainpad.docx_tables import TableWriter

HEADING_TAGS = {f"h{level}": level for level in DOCX_HEADING_LEVELS}
# Tags laid out as their own paragraphs or tables. Any other tag is
# inline and goes into the paragraph around it.
BLOCK_TAGS = frozenset(
    {"p", "ul", "ol", "pre", "blockquote", "table", "hr", "div",
     "section", "figure", "details", "dl", "dt", "dd"}
    | set(HEADING_TAGS)
)
TASK_ITEM_CLASS = "task-list-item"
# Something paragraphs and tables can be added to.
Container = Document | _Cell


def is_block(node: PageElement) -> bool:
    """Return True if a node is laid out on its own rather than inline."""
    return isinstance(node, Tag) and node.name in BLOCK_TAGS


class BlockWriter:
    """Adds a note's block-level HTML to a Word document."""

    def __init__(self, runs: RunWriter) -> None:
        """Remember the RunWriter that fills each paragraph."""
        self._runs = runs
        self._tables = TableWriter(runs)

    def add_blocks(
        self, container: Container, parent: Tag, indent: int = 0
    ) -> None:
        """Lay out a tag's children; loose inline ones share a paragraph.

        ``indent`` is the left indent in EMU, from enclosing lists and
        quotes.
        """
        loose: list[PageElement] = []
        for child in list(parent.children):
            if is_block(child):
                self.add_loose(container, loose, indent)
                loose = []
                self.add_block(container, child, indent)
            else:
                loose.append(child)
        self.add_loose(container, loose, indent)

    def add_loose(
        self, container: Container, nodes: list[PageElement], indent: int
    ) -> None:
        """Give inline nodes found beside blocks a paragraph of their own.

        Nodes that are only whitespace or comments, such as the line
        breaks between blocks, are dropped.
        """
        if any(
            isinstance(node, Tag)
            or (not isinstance(node, Comment) and str(node).strip())
            for node in nodes
        ):
            paragraph = self.new_paragraph(container, indent)
            self._runs.fill(paragraph, nodes)

    def add_block(self, container: Container, tag: Tag, indent: int) -> None:
        """Lay out one block tag as paragraphs or a table."""
        name = tag.name
        if name in HEADING_TAGS:
            paragraph = container.add_paragraph(
                style=DOCX_HEADING_STYLE.format(level=HEADING_TAGS[name])
            )
            self._runs.fill(paragraph, tag.children)
        elif name == "p":
            paragraph = self.new_paragraph(container, indent)
            self._runs.fill(paragraph, tag.children)
        elif name in ("ul", "ol"):
            self.add_list(container, tag, indent)
        elif name == "pre":
            self.add_code(container, tag, indent)
        elif name == "blockquote":
            self.add_quote(container, tag, indent)
        elif name == "table":
            self._tables.add_table(container, tag)
        elif name == "hr":
            add_border(self.new_paragraph(container, indent), ("bottom",))
        else:
            self.add_blocks(container, tag, indent)

    def add_list(self, container: Container, tag: Tag, indent: int) -> None:
        """Lay out a list, one hanging paragraph per item.

        Numbers and bullets are written as text rather than Word list
        numbering, so every list starts at its own first number. Task
        list items have no marker; their box character stands there.
        """
        start = str(tag.get("start", ""))
        # Raw HTML in a note may give any start at all.
        number = int(start) if start.isdigit() else 1
        item_indent = indent + Pt(DOCX_LIST_INDENT_PT)
        for item in tag.find_all("li", recursive=False):
            paragraph = self.new_paragraph(container, item_indent)
            if TASK_ITEM_CLASS not in item.get("class", []):
                marker = DOCX_BULLET
                if tag.name == "ol":
                    marker = DOCX_NUMBER_TEMPLATE.format(number=number)
                    number += 1
                paragraph.paragraph_format.first_line_indent = -Pt(
                    DOCX_LIST_INDENT_PT
                )
                paragraph.add_run(f"{marker}\t")
            self.add_list_item(container, paragraph, item, item_indent)

    def add_list_item(
        self, container: Container, paragraph: Paragraph, item: Tag,
        indent: int,
    ) -> None:
        """Fill an item's paragraph; its sublists and blocks follow it.

        In a loose list each item's text is wrapped in a ``p``. The
        first one joins the marker's paragraph instead of starting one.
        Text after a block gets a paragraph of its own.
        """
        seen_block = False
        after_block: list[PageElement] = []
        for child in list(item.children):
            if not is_block(child) and not seen_block:
                self._runs.add(paragraph, child, RunStyle(), None)
            elif not is_block(child):
                after_block.append(child)
            elif child.name == "p" and not seen_block:
                self._runs.add_all(paragraph, child.children)
                seen_block = True
            else:
                self.add_loose(container, after_block, indent)
                after_block = []
                self.add_block(container, child, indent)
                seen_block = True
        # Nothing joins the item's own paragraph after its first block.
        self._runs.trim_end(paragraph)
        self.add_loose(container, after_block, indent)

    def add_code(self, container: Container, tag: Tag, indent: int) -> None:
        """Lay out a code block in a box, every space and line kept."""
        paragraph = self.new_paragraph(container, indent)
        add_border(paragraph, BOX_SIDES)
        run = styled_run(paragraph, RunStyle(code=True), None)
        # Run.text turns each line break and tab into Word's own.
        run.text = tag.get_text().rstrip("\n")

    def add_quote(self, container: Container, tag: Tag, indent: int) -> None:
        """Lay out a quote indented, with a rule down its left side."""
        before = len(container.paragraphs)
        self.add_blocks(container, tag, indent + Pt(DOCX_QUOTE_INDENT_PT))
        for paragraph in container.paragraphs[before:]:
            add_border(paragraph, ("left",))

    @staticmethod
    def new_paragraph(container: Container, indent: int) -> Paragraph:
        """Add an empty paragraph with a left indent in EMU."""
        paragraph = container.add_paragraph()
        if indent:
            paragraph.paragraph_format.left_indent = Emu(indent)
        return paragraph
