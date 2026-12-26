"""Make the README screenshots from demo notes, one per theme.

Run from the project folder with ``python -m scripts.make_screenshots``.
The notes, the data folder and the window's settings all live in a
temporary folder, so the real ``data/`` folder and the real settings
are never read or changed. The pictures go to ``docs/screenshots/``.
"""

import sys
import tempfile
from pathlib import Path

# WebEngine must be imported before the QApplication is created.
from PyQt6 import QtWebEngineWidgets  # noqa: F401
from PyQt6.QtCore import QEventLoop, QSettings, QTimer
from PyQt6.QtWidgets import QApplication

from plainpad.config import PROJECT_DIR, THEMES_DIR
from plainpad.desktop_launch import DesktopLauncher
from plainpad.gui.main_window import MainWindow
from plainpad.library import Library
from plainpad.theme_store import ThemeStore

OUTPUT_DIR = PROJECT_DIR / "docs" / "screenshots"
THEMES = ("crt", "dark", "light")
SHOWN_NOTE = "Weeknight chili"
WINDOW_SIZE = (1100, 780)
SPLITTER_SIZES = [260, 840]
# Long enough for the View tab to finish painting after it loads.
SETTLE_MS = 1500
# Category name, then each note in it as (name, markdown).
DEMO_NOTES = {
    "Recipes": [
        ("Weeknight chili", """# Weeknight chili

Feeds four. Better the **next day**.

## Shopping

- [x] 1 lb ground beef
- [x] 2 cans kidney beans
- [ ] 1 can crushed tomatoes
- [ ] Chili powder, cumin, ~~paprika~~ smoked paprika

## Steps

1. Brown the beef with one diced onion.
2. Add the spices and cook for a minute.
3. Add tomatoes and beans; simmer 30 minutes.

| Topping | Amount |
| --- | --- |
| Cheddar | 1 cup |
| Sour cream | 1/2 cup |
| Green onion | 2 stalks |

> Freeze leftovers flat in bags; they thaw in minutes.
"""),
        ("Pancakes", "# Pancakes\n\n2 eggs, 1 cup milk, 1 cup flour.\n"),
    ],
    "Work": [
        ("Standup notes", """# Standup notes

- Ship the export fix
- Review the import summary
"""),
        ("Backup script", """# Backup script

```python
from pathlib import Path


def newest(folder: Path) -> Path:
    return max(folder.iterdir(), key=lambda p: p.stat().st_mtime)
```
"""),
    ],
    "Ideas": [
        ("Garden plan", "# Garden plan\n\nTomatoes along the fence.\n"),
    ],
}


def wait(milliseconds: int) -> None:
    """Let Qt run for a while, so pages load and paint."""
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def demo_library(data_dir: Path) -> Library:
    """A Library over ``data_dir`` filled with the demo notes."""
    notes_dir = data_dir / "notes"
    notes_dir.mkdir(parents=True)
    for notes in DEMO_NOTES.values():
        for name, text in notes:
            (notes_dir / f"{name}.md").write_text(text, encoding="utf-8")
    library = Library(data_dir)
    for category_name, notes in DEMO_NOTES.items():
        category = library.create_category(category_name)
        for name, _text in notes:
            library.move_note(name, category.category_id)
    return library


def capture(window: MainWindow, theme: str) -> Path:
    """Show the demo note in ``theme`` and save the window as a PNG."""
    window._theme.switch(theme)
    window._tabs.show_view_tab()
    wait(SETTLE_MS)
    path = OUTPUT_DIR / f"{theme}.png"
    if not window.grab().save(str(path)):
        raise OSError(f"Could not save {path}")
    return path


def main() -> int:
    """Make every screenshot and print where each went."""
    application = QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as temp:
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(
            QSettings.Format.IniFormat,
            QSettings.Scope.UserScope,
            str(Path(temp) / "settings"),
        )
        library = demo_library(Path(temp) / "data")
        window = MainWindow(library, ThemeStore(THEMES_DIR), DesktopLauncher())
        window.resize(*WINDOW_SIZE)
        window._splitter.setSizes(SPLITTER_SIZES)
        window.show()
        window._sidebar.tree.expandAll()
        window._sidebar.tree.select_note(SHOWN_NOTE)
        window._notes.open_note(SHOWN_NOTE)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        for theme in THEMES:
            print(capture(window, theme))
        window.close()
        # A page that outlives the application crashes the process.
        del window
        application.processEvents()
    return 0


if __name__ == "__main__":
    sys.exit(main())
