"""A Help page: a read-only, scrollable window showing rendered text.

The page's text is a markdown file in ``plainpad/help/``; MainWindow
renders it and hands this dialog the HTML.
"""

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from plainpad.config import HELP_DIALOG_SIZE


class HelpDialog(QDialog):
    """Shows one Help page."""

    def __init__(self, parent: QWidget, title: str, html: str) -> None:
        """Build the window around ``html``; links open in the browser."""
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(*HELP_DIALOG_SIZE)
        self.browser = QTextBrowser(self)
        self.browser.setOpenExternalLinks(True)
        self.browser.setHtml(html)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.browser)
        layout.addWidget(buttons)
