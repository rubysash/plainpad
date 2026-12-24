"""Turn a note into formatted text that other programs can paste.

A note's pictures are local files, which a browser or mail program cannot
read. Here they are packed into the HTML itself as ``data:`` addresses, so
the formatted text carries its images with it.
"""

from bs4 import BeautifulSoup, Comment

from plainpad.config import (
    CHECKED_BOX_TEXT,
    COPY_LINK_SCHEME,
    PASTE_DROPPED_TAGS,
    UNCHECKED_BOX_TEXT,
)
from plainpad.image_embedding import ImageEmbedder, PngCopy
from plainpad.render import MarkdownRenderer

HTML_PARSER = "html.parser"
# Wrappers the clipboard puts around a copied fragment. Left in, they
# would be nested inside the ones added when the copy is put back.
FRAGMENT_WRAPPER_TAGS = ("html", "body")
# Attributes through which the View tab's theme rides along on a copy.
THEME_ATTRIBUTES = ("style", "class")


class RichTextExporter:
    """Builds clipboard HTML with every stored image embedded."""

    def __init__(
        self, renderer: MarkdownRenderer, embedder: ImageEmbedder
    ) -> None:
        """Remember the markdown renderer and the image embedder."""
        self._renderer = renderer
        self._embedder = embedder

    def note_html(self, markdown_text: str, png_copy: PngCopy) -> str:
        """Return a whole note as HTML with its images embedded.

        No theme CSS is applied, so the receiving program uses its own
        fonts and colors.
        """
        soup = BeautifulSoup(
            self._renderer.body_html(markdown_text), HTML_PARSER
        )
        self._embedder.embed_for_mail(soup, png_copy)
        write_out_checkboxes(soup)
        return str(soup)

    def selection_html(self, copied_html: str, png_copy: PngCopy) -> str:
        """Return what the View tab copied, made fit for other programs.

        The browser engine writes the theme's colors and fonts into the
        copied HTML and names images by local file. This removes the
        theme, drops code block copy links, and embeds the images.
        """
        soup = BeautifulSoup(copied_html, HTML_PARSER)
        for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
            comment.extract()
        for tag in soup.find_all(FRAGMENT_WRAPPER_TAGS):
            tag.unwrap()
        for tag in soup.find_all(PASTE_DROPPED_TAGS):
            tag.decompose()
        for link in soup.find_all("a", href=True):
            if link["href"].startswith(f"{COPY_LINK_SCHEME}:"):
                link.decompose()
        for tag in soup.find_all(True):
            for attribute in THEME_ATTRIBUTES:
                del tag[attribute]
        self._embedder.embed_for_mail(soup, png_copy)
        write_out_checkboxes(soup)
        return str(soup).strip()


def write_out_checkboxes(soup: BeautifulSoup) -> None:
    """Replace each task list checkbox with a box character.

    Mail programs strip form controls from pasted HTML, and Word has
    none, which would lose whether each task is done.
    """
    for box in soup.find_all("input", attrs={"type": "checkbox"}):
        checked = box.has_attr("checked")
        box.replace_with(CHECKED_BOX_TEXT if checked else UNCHECKED_BOX_TEXT)
