"""Edit > Cut, Copy, Paste and Select All, sent to the focused text box.

The note editor, the search box and the View tab each handle these
themselves; the menu only has to find which of them has focus.
"""

from PyQt6.QtWidgets import QApplication

from plainpad.gui.preview_tab import PreviewTab


class FocusedEdit:
    """Runs an Edit menu command on whichever text box has focus."""

    def __init__(self, preview: PreviewTab) -> None:
        """Remember the View tab, whose focus sits on an inner widget."""
        self._preview = preview

    def run(self, method: str) -> None:
        """Call ``method`` on the focused box, if it has one by that name.

        The View tab counts as one for Copy and Select All. Focus there
        sits on a widget inside the web view, so the view stands in.
        """
        focus = QApplication.focusWidget()
        if focus is not None and self._preview.isAncestorOf(focus):
            focus = self._preview
        command = getattr(focus, method, None)
        if callable(command):
            command()
