"""A markdown table laid out as a Word table with a black grid."""

from bs4 import Tag
from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.table import _Cell
from docx.text.paragraph import Paragraph

from plainpad.config import DOCX_TABLE_STYLE
from plainpad.docx_run_style import RunStyle
from plainpad.docx_runs import RunWriter

ALIGNMENTS = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
}
ALIGN_PROPERTY = "text-align"


class TableWriter:
    """Adds HTML tables to a Word document."""

    def __init__(self, runs: RunWriter) -> None:
        """Remember the RunWriter that fills each cell."""
        self._runs = runs

    def add_table(self, container: Document | _Cell, tag: Tag) -> None:
        """Lay out a table with a grid, header cells in bold.

        Rows of nested tables are left to those tables. Pictures in a
        cell are limited to the cell's share of the page.
        """
        rows = [
            row.find_all(("th", "td"), recursive=False)
            for row in tag.find_all("tr")
            if row.find_parent("table") is tag
        ]
        columns = max((len(cells) for cells in rows), default=0)
        if not columns:
            return
        table = container.add_table(rows=len(rows), cols=columns)
        table.style = DOCX_TABLE_STYLE
        page_width = self._runs.max_width
        self._runs.max_width = page_width // columns
        try:
            for row_index, cells in enumerate(rows):
                for column, cell in enumerate(cells):
                    paragraph = table.cell(row_index, column).paragraphs[0]
                    self.align(paragraph, cell)
                    style = RunStyle(bold=cell.name == "th")
                    self._runs.fill(paragraph, cell.children, style)
        finally:
            self._runs.max_width = page_width

    @staticmethod
    def align(paragraph: Paragraph, cell: Tag) -> None:
        """Align a cell's paragraph as the markdown table's column says.

        The markdown renderer writes a column's alignment as an inline
        ``text-align`` style on each cell.
        """
        for rule in str(cell.get("style", "")).split(";"):
            name, _, value = rule.partition(":")
            if name.strip() == ALIGN_PROPERTY and value.strip() in ALIGNMENTS:
                paragraph.alignment = ALIGNMENTS[value.strip()]
