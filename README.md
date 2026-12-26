# Plainpad

A small markdown notepad with a green CRT look. Notes save themselves four
seconds after you stop typing.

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
  that picture. Gmail in Firefox only accepts pictures copied this way
- Export a note, or a whole category, as a black and white PDF or a Word
  document from the File menu or by right-clicking it in the sidebar.
  Tables, links, pictures, and code blocks come along
- Every note starts with Hugo-ready YAML frontmatter (title, date,
  lastmod, draft, tags), so a note can be dropped into a Hugo `content/` folder
  later. The Edit tab shows it; the View tab, search, PDF, Word, and rich
  copy ignore it. `lastmod` is written into the file on every save, so
  Edit shows the new value after a restart. Notes made before this existed
  get a block once, after a backup to `data/trash/pre-frontmatter-<time>/`
- File > Import Markdown Folder... copies a folder of `.md` files (a Hugo
  `content/` folder, say) into Plainpad. Subfolders become categories,
  images are copied and their links rewritten, and importing the same
  folder again skips what is already in. Images on a network share (UNC)
  or with a drive-absolute path are not read, and web images are fetched
  only if you tick the checkbox. A summary window lists what happened
- Settings > Data Folder... moves the data folder (Move), points at an
  existing one (Use Existing), goes back to the default (Reset to
  Default), or opens it in Explorer. Plainpad restarts on the new folder;
  picking the folder already in use just says so, with no restart.
  If the folder is missing at startup it asks Retry, Use Default, or
  Choose
- Image formats: everything Qt can read, such as PNG, JPEG, GIF, WebP,
  SVG, BMP, TIFF, and ICO. Stored byte for byte; the View tab, Word, and
  rich copy use PNG copies where needed
- Arrow keys in the sidebar browse notes after a short pause
- Autosave, per-note undo and redo
- Themes under Settings > Theme: CRT green, Dark (Darkly), Light, and a
  frozen Default you can always fall back to. Add your own by dropping a
  folder into `plainpad/themes/`. Edit a theme's `preview.css` by hand to
  restyle the View tab

## Setup

Requires Python 3.13 on Windows.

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
| Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+Q | Exit |
| F1 | Show every keyboard shortcut |

## Where your notes live

```
data/
  notes/        your notes, one .md file each
  trash/        notes you deleted
  images/       pictures pasted or imported into notes
  index.json    categories
```

The folder can be moved with Settings > Data Folder.

Deleting a note moves it to `data/trash/`. Deleting a category moves its
notes to Uncategorized.

## Development

```powershell
pip install -r requirements-dev.txt
pytest
flake8 plainpad tests
```

The code is in three layers: storage (`crud.py`, `categories.py`,
`search.py`), one facade (`library.py`), and the widgets in `plainpad/gui/`.
`CLAUDE.md` lists every module by layer, with the coding rules.
