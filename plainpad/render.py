"""Turn markdown text and a stylesheet into a complete HTML page."""

import markdown

from plainpad.code_blocks import add_copy_links
from plainpad.config import (
    INDENTED_CODE_PROCESSOR,
    MARKDOWN_EXTENSION_CONFIGS,
    MARKDOWN_EXTENSIONS,
    PREVIEW_PAGE_TEMPLATE,
)
from plainpad.frontmatter import body_of
from plainpad.models import RenderedPage


class MarkdownRenderer:
    """Converts markdown to an HTML document for the View tab.

    One instance is reused for every render so the markdown parser and its
    extensions are only set up once.
    """

    def __init__(self) -> None:
        """Create the markdown parser with config.MARKDOWN_EXTENSIONS.

        Indented code blocks are switched off, so only fenced blocks are
        code; see config.INDENTED_CODE_PROCESSOR.
        """
        self._markdown = markdown.Markdown(
            extensions=list(MARKDOWN_EXTENSIONS),
            extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        )
        self._markdown.parser.blockprocessors.deregister(
            INDENTED_CODE_PROCESSOR
        )

    def body_html(self, markdown_text: str) -> str:
        """Return the HTML fragment for the markdown, without a page.

        Any frontmatter block is left out.
        """
        # reset() clears state left over from the previous document.
        return self._markdown.reset().convert(body_of(markdown_text))

    def render_page(self, markdown_text: str, css: str) -> RenderedPage:
        """Return a full HTML document with the CSS in a style element.

        The page declares UTF-8 and contains no scripts. Each code block
        has a copy link; its text is returned with the page.
        """
        body, code_blocks = add_copy_links(self.body_html(markdown_text))
        page = PREVIEW_PAGE_TEMPLATE.format(css=css, body=body)
        return RenderedPage(page, code_blocks)
