"""Black rules around Word paragraphs: code boxes, quotes, and lines.

python-docx has no API for paragraph borders, so the XML is written
directly.
"""

from collections.abc import Iterable

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from plainpad.config import (
    DOCX_BLACK,
    DOCX_BORDER_EIGHTHS,
    DOCX_BORDER_SPACE_PT,
)

# All four sides, in the order Word's schema requires them.
BOX_SIDES = ("top", "left", "bottom", "right")
BORDERS_TAG = "w:pBdr"
# Word refuses a file whose paragraph properties are out of order, so
# the borders go before everything the schema puts after them.
# This is the tail of CT_PPr's sequence in python-docx (ECMA-376 17.3.1).
AFTER_BORDERS = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
    "w:pPrChange",
)


def add_border(paragraph: Paragraph, sides: Iterable[str]) -> None:
    """Draw a thin black line on the given sides of a paragraph.

    ``sides`` are names from BOX_SIDES, in that order. A paragraph that
    already has borders, such as a code box inside a quote, keeps them.
    """
    properties = paragraph._p.get_or_add_pPr()
    if properties.find(qn(BORDERS_TAG)) is not None:
        return
    borders = OxmlElement(BORDERS_TAG)
    for side in sides:
        line = OxmlElement(f"w:{side}")
        line.set(qn("w:val"), "single")
        line.set(qn("w:sz"), str(DOCX_BORDER_EIGHTHS))
        line.set(qn("w:space"), str(DOCX_BORDER_SPACE_PT))
        line.set(qn("w:color"), DOCX_BLACK)
        borders.append(line)
    properties.insert_element_before(borders, *AFTER_BORDERS)
