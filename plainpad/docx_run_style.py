"""Character formatting for Word runs, and how HTML tags set it."""

from dataclasses import dataclass

from docx.enum.text import WD_UNDERLINE
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.shared import Pt
from docx.text.hyperlink import Hyperlink
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from plainpad.config import DOCX_CODE_FONT_PT, DOCX_MONOSPACE_FONT


@dataclass(frozen=True)
class RunStyle:
    """The character formatting in effect at a point in the HTML."""

    bold: bool = False
    italic: bool = False
    strike: bool = False
    code: bool = False
    underline: bool = False
    superscript: bool = False
    subscript: bool = False


# How each inline tag changes the formatting of the text inside it.
TAG_STYLES = {
    "strong": {"bold": True},
    "b": {"bold": True},
    "em": {"italic": True},
    "i": {"italic": True},
    "del": {"strike": True},
    "s": {"strike": True},
    "strike": {"strike": True},
    "code": {"code": True},
    "kbd": {"code": True},
    "samp": {"code": True},
    "u": {"underline": True},
    "ins": {"underline": True},
    "sup": {"superscript": True},
    "sub": {"subscript": True},
}


def styled_run(
    paragraph: Paragraph, style: RunStyle, link: BaseOxmlElement | None
) -> Run:
    """Return a new run at the end of a paragraph, formatted by ``style``.

    With ``link``, the run goes inside that ``w:hyperlink`` element.
    """
    run = paragraph.add_run()
    font = run.font
    font.bold = style.bold or None
    font.italic = style.italic or None
    font.strike = style.strike or None
    font.superscript = style.superscript or None
    font.subscript = style.subscript or None
    if style.underline:
        font.underline = WD_UNDERLINE.SINGLE
    if style.code:
        font.name = DOCX_MONOSPACE_FONT
        font.size = Pt(DOCX_CODE_FONT_PT)
    if link is not None:
        # A run is made in the paragraph, then moved into the link.
        link.append(run._r)
    return run


def last_run(paragraph: Paragraph) -> Run | None:
    """Return a paragraph's last run, even one inside a hyperlink.

    ``Paragraph.runs`` leaves out runs inside hyperlinks, so it cannot
    tell what a paragraph ends with.
    """
    content = list(paragraph.iter_inner_content())
    if not content:
        return None
    last = content[-1]
    if isinstance(last, Hyperlink):
        return last.runs[-1] if last.runs else None
    return last
