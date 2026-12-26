"""Settings > Theme: which theme is in use, applied and remembered.

ThemeSwitcher styles the whole application with a theme and announces
the change, so the menu can tick it and the View tab can re-render with
the theme's preview stylesheet.
"""

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from plainpad.config import DEFAULT_THEME
from plainpad.gui.session import SessionMemory
from plainpad.theme import apply_theme
from plainpad.theme_store import ThemeStore


class ThemeSwitcher(QObject):
    """Holds the current theme and applies a new one on request."""

    # The name of the theme just applied.
    theme_changed = pyqtSignal(str)

    def __init__(
        self, themes: ThemeStore, session: SessionMemory, parent: QObject
    ) -> None:
        """Start on the default theme until ``switch`` is called."""
        super().__init__(parent)
        self._themes = themes
        self._session = session
        self._theme = DEFAULT_THEME

    def switch(self, name: str) -> None:
        """Apply and remember a theme; an unknown or broken one is Default."""
        self._theme = self._themes.resolve(name)
        apply_theme(QApplication.instance(), self._themes.qss(self._theme))
        self._session.save_theme(self._theme)
        self.theme_changed.emit(self._theme)

    def preview_css(self) -> str:
        """The View tab's stylesheet for the current theme."""
        return self._themes.preview_css(self._theme)
