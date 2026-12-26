# Plainpad

A small markdown notepad with a green CRT look. Notes save themselves four
seconds after you stop typing.

## Screenshots

The same demo note in three of the themes.

CRT green, the theme Plainpad starts with:

![Plainpad in the CRT green theme](docs/screenshots/crt.png)

Dark (Darkly):

![Plainpad in the Dark theme](docs/screenshots/dark.png)

Light:

![Plainpad in the Light theme](docs/screenshots/light.png)

## Features

- Notes are plain `.md` files you can open in any other editor
- Categories you define, collapsed by default, with drag and drop
- Keyword search over note names and text that filters the tree
- Edit tab for markdown, View tab for the rendered page
- Right-click the sidebar to open the notes folder in Explorer (Finder,
  or your Linux file manager), or a terminal there. On Windows you can
  pick Windows Terminal, Command Prompt, or PowerShell
- A copy button on every code block in the View tab
- Syntax highlighting for code fences that name a language, like
  ```` ```python ````
- Markdown extras: task list checkboxes (`- [ ]`, `- [x]`),
  `~~strikethrough~~`, bare links, footnotes, and lists that nest at 2
  spaces. Only fenced blocks are code; indenting never is
- Images: paste a screenshot, paste or drop image files, and the app keeps
  its own copy in `data/images/`. Animated GIFs stay animated
- Paste Formatted (Ctrl+Shift+V) turns text copied from a document or an
  email into markdown and brings its pictures along
- Copy Note as Rich Text (Ctrl+Shift+C), or Ctrl+C in the View tab, copies
  formatted text with the images embedded, for pasting into a document or
  an email
- Right-click a picture in the View tab and choose Copy image to copy just
  that picture. Gmail in Firefox only accepts pictures copied this way.
  Right-click a link there to copy its address
- Edit > Normalize Selection (Ctrl+Shift+L) cleans text pasted from office
  programs and AI tools: smart quotes, odd dashes, and odd spaces become
  plain ones, and emojis, bullets, arrows, and hidden characters go. The
  result replaces the selection as one undo step and is copied too
- Undo, Redo, and Normalize buttons sit at the right end of the menu bar
- Export a note, or a whole category, as a black and white PDF or a Word
  document from the File menu or by right-clicking it in the sidebar.
  Tables, links, pictures, and code blocks come along
- Every note starts with Hugo-ready YAML frontmatter (title, date,
  lastmod, draft, tags), so a note can be dropped into a Hugo `content/` folder
  later. The Edit tab shows it; the View tab, search, PDF, Word, and rich
  copy ignore it. `lastmod` is written into the file on every save, so
  Edit shows the new value after a restart. Renaming a note renames its
  `title` too, unless you changed the title yourself. Notes made before
  this existed get a block once, after a backup to
  `data/trash/pre-frontmatter-<time>/`; a note whose backup fails is left
  as it was
- File > Import Markdown Folder... copies a folder of `.md` files (a Hugo
  `content/` folder, say) into Plainpad. Subfolders become categories,
  images are copied and their links rewritten, and importing the same
  folder again skips what is already in. Images on a network share (UNC)
  or with a drive-absolute path are not read, and web images are fetched
  only if you tick the checkbox. Files in UTF-8, UTF-16 with a byte
  order mark, Windows-1252, or Latin-1 are read and saved as UTF-8; the
  summary lists the ones converted. The data folder itself, or a folder
  inside or around it, is refused. A progress box can cancel the import
  part way, and a summary window lists what happened
- Settings > Data Folder... moves the data folder (Move), points at an
  existing one (Use Existing), goes back to the default (Reset to
  Default), or opens it in Explorer. Plainpad restarts on the new folder.
  Move only copies into an empty folder outside the current one, checks
  every copied file against its original, and leaves the old folder where
  it was. Use Existing takes a Plainpad data folder, or an empty folder
  after asking. Picking the folder already in use just says so, and Reset
  does nothing when you are on the default; the same folder is recognized
  however its path is spelled. Nothing changes while an edit is unsaved.
  If the folder is missing at startup it asks Retry, Use Default, Choose,
  or Quit
- Images up to 20 MB: PNG, JPEG, GIF, WebP, SVG and SVGZ, BMP, ICO, CUR,
  TIFF, ICNS, PBM/PGM/PPM, XPM, and XBM, plus TGA and WBMP when the file
  name says so. The format is read from the content, not the file name.
  Files are stored byte for byte, and a picture pasted twice is kept once.
  The View tab, Word, and rich copy use a PNG copy of a format they cannot
  show. Recent copies are kept in memory, so the View tab does not convert
  the same picture on every render
- An SVG that points at anything outside itself (a file, a network share,
  a web address, a script) never gets a PNG copy, whatever text encoding
  it is saved in, so drawing it cannot read other files. Word shows its
  alt text in brackets instead, and rich copy keeps its link
- File > Clean Up Unused Images moves pictures that no note links to into
  `data/trash/images/`. Notes in the trash still count as linking
- Arrow keys in the sidebar browse notes after a short pause
- Autosave, per-note undo and redo
- Themes under Settings > Theme: CRT green, Dark (Darkly), Light, and a
  frozen Default you can always fall back to. Add your own by dropping a
  folder into `plainpad/themes/`. Edit a theme's `preview.css` by hand to
  restyle the View tab

## Setup

Tested with Python 3.13 on Windows. Other recent versions and systems
may work but have not been tried.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
python -m plainpad
```

Or double-click `plainpad.pyw` in the project folder. It opens no console
window and switches to the project's `.venv` by itself, so the venv does
not need to be activated. If the app fails to start, the error is shown in
a message box.

To pin Plainpad to the taskbar, make a shortcut once (`*.lnk` files are
not kept in git). Right-click the desktop, choose New > Shortcut, and set
the target to:

```
<repo>\.venv\Scripts\pythonw.exe "<repo>\plainpad.pyw"
```

where `<repo>` is the project folder. In the shortcut's Properties, choose
Change Icon and pick `plainpad.ico` from the project folder. Then
right-click the shortcut and choose Pin to taskbar (on Windows 11, under
Show more options).

## Keys

The main ones are below. Help > Keyboard Shortcuts (F1) lists them all.

| Key | Action |
| --- | --- |
| Ctrl+N | New note, named with the current date and time |
| Ctrl+Shift+N | New category |
| F2 | Rename the selected note or category |
| Del | Delete the selected note or category |
| Ctrl+F | Jump to search |
| Ctrl+E | Switch between Edit and View |
| Ctrl+1 / 2 | Edit / View tab |
| Ctrl+S | Save now |
| Ctrl+Shift+V | Paste Formatted |
| Ctrl+Shift+C | Copy Note as Rich Text |
| Ctrl+Shift+L | Normalize Selection |
| Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+Q | Exit |
| F1 | Show every keyboard shortcut |

## Where your notes live

```
data/
  notes/        your notes, one .md file each
  images/       pictures pasted or imported into notes
  trash/        notes you deleted
    images/     pictures Clean Up Unused Images moved
    pre-frontmatter-<time>/   notes as they were before frontmatter
  index.json    categories
```

Help > Images and Pasting explains where pictures go and how to copy
them out.

The folder can be moved with Settings > Data Folder.

Deleting a note moves it to `data/trash/`. Deleting a category moves its
notes to Uncategorized.

## Development

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt   # includes requirements.txt
pytest                                # every test, GUI ones offscreen
flake8 plainpad tests scripts         # PEP 8, must be clean
git ls-files --eol | Select-String crlf   # must print nothing
```

Tests never touch the network or the real `data/` folder: they run on
`tmp_path`, with web images served by a fake. The GUI tests
(`tests/test_gui*.py`) should pass several runs in a row.

`python -m scripts.make_screenshots` remakes the screenshots above in
`docs/screenshots/`. It builds the demo notes, the data folder, and the
window's settings in a temporary folder, so your `data/` folder and
settings are never touched. It opens a window for a few seconds, since
the View tab only draws on a real screen.

The code is in three layers: storage (`crud.py`, `categories.py`,
`search.py`), one facade (`library.py`), and the widgets in `plainpad/gui/`.
`CLAUDE.md` lists every module by layer, with the coding rules.
