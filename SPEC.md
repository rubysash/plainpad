# Plainpad specification

Plainpad is a single-user desktop notepad written in Python and PyQt6. Notes
are markdown files that save themselves. The window looks like an old green
CRT monitor.

Status: MVP implemented. Everything in this document works; layers 1 and 2
are covered by unit tests.

## 1. Decisions already made

| Topic | Decision |
| --- | --- |
| GUI toolkit | PyQt6 |
| Rendered view | `QWebEngineView` (full CSS support) |
| Storage | One flat folder of `.md` files plus a JSON index for categories |
| Images | One shared folder; files named by content hash, kept in their original format |
| Categories | One level deep; each note is in exactly one category |
| Search | Case-insensitive match on note name and note body |
| Python | 3.13, in a `.venv` in the project folder |

## 2. Window layout

```
+--------------------------------------------------------------+
| File  Edit  View  Settings  Help     Undo  Redo  Normalize   |
+--------------------+-----------------------------------------+
| [ search...      ] | [ Edit ] [ View ]                       |
|                    |                                         |
| > Work             |  markdown source or rendered page,      |
| v Recipes          |  depending on the tab                   |
|     2026-11-16...  |                                         |
|     Chili          |                                         |
| > Uncategorized    |                                         |
+--------------------+-----------------------------------------+
| Saved 14:30:05                                               |
+--------------------------------------------------------------+
```

The two sides are separated by a draggable splitter.

The right end of the menu bar holds three buttons: **Undo**, **Redo**,
and **Normalize**. They are the Edit menu's own items, so each greys out
exactly when its menu item does (see section 8 and 4.5). Where the menu
bar is native and lives outside the window (macOS, and some Linux
desktops), the buttons are a fixed toolbar at the top of the window
instead.

## 3. Sidebar

### 3.1 Category tree

- Top-level rows are categories. Child rows are notes.
- Categories are created, renamed, and deleted by the user only.
- `Uncategorized` is built in. It cannot be renamed or deleted, and it is
  always listed last. New notes start there unless a category is selected,
  in which case the new note goes into the selected category.
- Categories are listed alphabetically. Notes inside a category are listed
  alphabetically, which is chronological for timestamp names.
- Every category starts collapsed on launch. Clicking a category expands or
  collapses it.
- Clicking a note, or pressing Enter on it, opens it in the Edit tab.
- Moving through the tree with Up, Down, Page Up, Page Down, Home, or End
  loads the note the selection rests on after a 300 ms pause, without
  changing tabs. If the View tab is showing, it re-renders, so rendered
  notes can be browsed from the keyboard.
- Double-clicking does not rename; rename is F2 only.

### 3.2 Drag and drop

- A note can be dragged onto a category row, or onto a note inside that
  category, to move it there.
- Categories cannot be dragged, and nothing can be dropped onto empty space.
- A move only edits the index. The `.md` file does not move.

### 3.3 Search

- Typing filters the tree after a 200 ms pause.
- A note matches when the search text appears in its name or its body,
  ignoring case.
- While a search is active: categories with a match are expanded, notes that
  do not match are hidden, and categories with no match are hidden.
- Clearing the box (or pressing Esc in it) shows everything again and
  restores the expanded/collapsed state from before the search.
- The open note's unsaved text is flushed to disk before a search runs, so
  the search always sees current text.
- Creating a note clears an active search, so the new note is visible.
- A note whose file is not valid UTF-8 matches on its name only.

### 3.4 Right-click menu

Right-clicking the tree selects the row under the cursor (without opening
a note) and shows these items. Right-clicking empty space clears the
selection.

- **New Note** and **New Category**, the same as File > New Note and
  File > New Category. A new note goes into the right-clicked category,
  or the category of the right-clicked note, or `Uncategorized` when
  empty space was right-clicked.
- **Export as PDF...** and **Export as Word Document...**, the same as
  the File menu items (4.6). They export the right-clicked note or
  category; from empty space, the open note.
- **Show in Explorer** (Windows), **Show in Finder** (macOS), or **Open in
  File Manager** (Linux). On a note row it opens the notes folder with
  that note's file selected. Linux has no standard way to select a file,
  so there it only opens the folder. On a category row or empty space it
  opens the notes folder, since categories exist only in `index.json`.
- **Open Terminal Here** opens a terminal whose working folder is the
  notes folder. On Windows this is Windows Terminal (`wt`) with the
  user's default profile, which may be WSL; the item is hidden if
  Windows Terminal is not installed. On macOS it is Terminal. On Linux
  it is the first of `x-terminal-emulator`, `gnome-terminal`, `konsole`,
  `xfce4-terminal`, `kitty`, `alacritty`, `xterm` that is installed, and
  the item is hidden if none is.
- Windows only: **Open Command Prompt Here** (`cmd.exe`) and **Open
  PowerShell Here** (PowerShell 7, `pwsh`, if installed, otherwise
  Windows PowerShell), both in the notes folder. They start in a new
  console, which Windows shows in Windows Terminal or the classic console
  depending on the user's default terminal setting.

If the program cannot be started, the status bar says why. Only Windows
has been tried by hand; macOS and Linux are covered by unit tests of the
commands only.

## 4. Right side tabs

### 4.1 Edit

- Plain text markdown editor (`QPlainTextEdit`), monospace, word wrapped.
- Each opened note keeps its own `QTextDocument` for the session, so each
  note has its own undo and redo history. Switching notes does not lose it.
  Saving does not clear it. History is not kept across restarts.
- Disabled with a hint message when no note is open.
- Pasting (Ctrl+V) and dropping insert plain text, except for images;
  see 4.3.

### 4.3 Images

A note shows an image with an ordinary markdown link to a file in
`data/images/`: `![](../images/3fa9c2e17b04d6a1.png)`. The link is
relative to the notes folder, so it also works in other markdown viewers.
The editor shows the link; the picture shows in the View tab.

Pasting or dropping any of these into the editor stores a copy of the
image and inserts its link at the cursor:

| Paste or drop holds | What is stored |
| --- | --- |
| Local image files, from Explorer | An exact copy of each file |
| A picture copied in a browser ("Copy image"), or dragged from a web page | The original, downloaded from its address; the bitmap as PNG if that fails |
| A bitmap only, such as a screenshot | PNG |

- PNG, JPEG, GIF, and WebP are accepted, judged by how the file starts,
  not by its extension. Anything else is refused with a status bar
  message. The limit is 20 MB per image.
- Files are never converted. An animated GIF stays animated because its
  bytes are copied as they are. "Copy image" in a browser puts only one
  still frame on the clipboard, which is why the original is downloaded
  when its address is known.
- A bitmap that comes with text, as a spreadsheet's copied cells do, is
  pasted as the text.
- The file name is the first 16 hex digits of the content's SHA-256, so
  the same image pasted twice, or into two notes, is one file.
- An image belongs to no note. Sharing one between notes is copying the
  link; moving one is moving the link; removing the link removes the
  image from that note and leaves the file alone, so undo and other notes
  keep working.
- **File > Clean Up Unused Images** saves pending edits, then moves every
  image that no note links to into `data/trash/images/` and reports the
  count. Notes in the trash count as linking. Nothing is erased.

### 4.4 Rich copy and paste

Into a note:

- **Edit > Paste Formatted** (Ctrl+Shift+V) converts the clipboard's
  formatted text to markdown: headings, bold, italic, lists, links,
  tables, code. Each picture in it is copied into `data/images/` from
  wherever the source program left it: embedded in the HTML, a temporary
  file (Word, Outlook), or a web address (Google Docs).
- A picture that cannot be fetched, such as one behind a Gmail login or
  an email's `cid:` link, stays in the note as a link to its original
  address. The status bar says how many were missed.
- Downloads are limited to 5 seconds each and 15 seconds per paste.
- Ctrl+V never converts; it pastes plain text, so pasted code is never
  reformatted.

Out of a note:

- **Edit > Copy Note as Rich Text** (Ctrl+Shift+C) puts the whole open
  note on the clipboard as formatted text, from either tab.
- **Copy** (Ctrl+C) in the View tab copies the selection the same way.
  The theme's colors and fonts are removed, as are code block copy links.
- In both, stored images are embedded in the HTML as `data:` addresses,
  because other programs cannot read Plainpad's files. Task list
  checkboxes become the characters ☐ and ☑, because mail programs strip
  checkboxes from pasted HTML. The clipboard also carries a plain text
  version.
- Copy in the Edit tab is unchanged: it copies the markdown text.
- **Copy image** on the View tab's right-click menu, over a stored
  picture, copies that one picture with no HTML: the file itself, which
  keeps every byte so a GIF stays animated, plus a bitmap of it for
  programs that take no files. Over a picture on the web, the menu item
  is the browser engine's own.
- The View tab never rewrites a copy that holds a bitmap; that is a
  copied picture, not a selection.

Tried by hand: Gmail in Firefox on Windows. It drops every picture that
arrives inside pasted HTML, whether the picture is a `data:` address or
a `file:` address, and with or without a bitmap beside the HTML. It
takes a lone bitmap or a lone file. So text and pictures copied together
reach Gmail as text only; each picture has to be copied by itself with
Copy image, which works. Google Docs, Outlook, Word, Thunderbird, and LibreOffice are
not tried yet. The automated tests cover the conversions and the
clipboard contents, not how each program accepts them.

### 4.2 View

- The open note rendered from markdown to HTML with the current theme's
  `preview.css` (see 9).
- Relative links are resolved against the notes folder, which is how
  image links are found. Images are never drawn wider than the page; that
  one rule is part of the page itself, not of a theme, so it also holds
  in the frozen Default theme.
- Re-rendered each time the tab is shown. The theme's `preview.css` is
  read again on every render, so hand edits to it show up the next time
  View is shown.
- Every code block has a **copy** link in its top right corner. Clicking
  it puts the block's text on the clipboard, exactly as written in the
  note, and the status bar says so. The link is a plain
  `plainpad-copy:<n>` link caught by the app, since the page runs no
  JavaScript.
- JavaScript is disabled in the page. Links open in the system browser, not
  inside the app. Only `http`, `https`, and `mailto` links are opened;
  other link types do nothing. Links to an anchor in the same note scroll
  the page.
- Markdown beyond the basics (headings, emphasis, lists, links, quotes,
  rules, line breaks, raw HTML):
  - Fenced code blocks (```` ``` ````). Text indented 4 spaces is **not**
    code; it stays ordinary text. Only fences make code.
  - Syntax highlighting for a fence that names its language, such as
    ```` ```python ```` or ```` ```bash ````, by Pygments when the note is
    rendered, so the page still runs no script. A fence with no language,
    or one Pygments does not know, stays plain; the language is never
    guessed. The colors come from the theme's `preview.css`, keyed on
    Pygments' short token classes (`c` comment, `k` keyword, `s` string,
    and so on). The frozen Default theme has none, so its code is plain.
    The copy link copies the code without the coloring.
  - Tables, with column alignment.
  - Task lists: `- [ ]` and `- [x]` show a checkbox drawn in the
    theme's colors. It cannot be clicked, since the page runs no
    JavaScript; tick a task by editing the text.
  - `~~text~~` is struck through. `~text~` stays as typed.
  - Bare web and email addresses become links, as `<...>` ones do.
  - Footnotes: `text[^1]` and, anywhere below, `[^1]: the note`.
    Clicking the number scrolls to the note and back.
  - A list item indented 2 spaces under another is nested, as on GitHub.
- The right-click menu is short, not the browser engine's (no Back,
  Reload, or View page source): **Copy** and **Select all** always;
  **Copy link address** over a link, which copies the address as plain
  text; and **Copy image** over a picture (see 4.4).

### 4.5 Normalize

Normalize cleans text that came from office programs and AI tools. It
works in two steps.

First it converts look-alikes to their plain forms:

| Found | Becomes |
| --- | --- |
| Double smart quotes, double prime, fullwidth `"` (U+201C-201F, 2033, FF02) | `"` |
| Single smart quotes, prime, fullwidth `'` (U+2018-201B, 2032, FF07) | `'` |
| Ellipsis (U+2026) | `...` |
| Em dash, horizontal bar, two- and three-em dash (U+2014, 2015, 2E3A, 2E3B) | ` - ` |
| En dash, hyphen, non-breaking hyphen, figure dash, minus, small and fullwidth hyphen-minus (U+2010-2013, 2212, FE58, FE63, FF0D) | `-` |
| Any Unicode space other than the plain space (no-break, narrow, thin, em, ideographic, ...) | a plain space |
| Line and paragraph separators (U+2028, 2029) and vertical tab (Word's manual line break) | a new line |

Spaces directly around a long dash collapse, and a run of long dashes
counts as one, so "a—b", "a — b", and "a———b" all become "a - b". A
line never ends in the added space ("word—" becomes "word -"), and a
dash that starts a line becomes `-- `, so "— Mark Twain" becomes
"-- Mark Twain" rather than a markdown list item. Other spacing is
untouched.

Then it keeps only this allowlist and removes everything else:

- Printable ASCII, tab, new line, and carriage return.
- Letters, digits, and accent marks in any language (Unicode categories
  Lu, Ll, Lt, Lm, Lo, Nd, Mn, Mc), except ones that draw nothing: Hangul
  fillers, Khmer inherent vowels, the combining grapheme joiner, and
  variation selectors.
- `© ® ™ € £ ¥ ¢ ° ± × ÷ § ¶ ¿ ¡ « »`.

So emojis (with their skin tones, joiners, and flags), zero-width and
direction-control characters, soft hyphens, byte order marks, invisible
tag characters, bullets, arrows, fractions, and other symbols are
removed. Where removed characters sat between two words with a space on
either side, one space is left. No space is left at the start or end of
a line, before `, . ! ? ; : ) ] }`, or after `( [ {`. So "Great 🎉 job"
becomes "Great job", "Done ✅" becomes "Done", "Shipped 🚀." becomes
"Shipped.", and "(🎉 yay)" becomes "(yay)". All the spaces around
removed characters count, so "a  🎉  b" also becomes "a b".

A list item left with nothing in it (`- ✅`, `1. ✅`) is removed with its
line, because a bare `-` under a line of text would make that line a
markdown heading. The status bar reports converted line separators and
vertical tabs as "line breaks".

**Using it.** Select text in the Edit tab and choose **Edit > Normalize
Selection** (Ctrl+Shift+L) or the **Normalize** button (section 2). The
selection is replaced with the cleaned text as one undoable edit, so one
Ctrl+Z restores the original, and the new text is left selected. The
cleaned text is also put on the clipboard as plain text. Autosave saves
the change like any other edit. The status bar says what changed, for
example "Normalized: 2 smart quotes, 1 dash, 3 removed characters". If
the selection was already clean, the note is left alone (no undo step,
no save), the text is still copied, and the status bar says "Nothing to
normalize". If nothing is left after cleaning (the selection was all
emojis, say), the characters are still removed from the note but the
clipboard keeps what it had, and the status bar adds "; clipboard
unchanged". With nothing selected, or while the View tab is showing,
the command is greyed out; Undo and Redo are greyed out on the View tab
too, so none of them changes a note the user cannot see.

### 4.6 Export

**File > Export as PDF...** and **File > Export as Word Document...**,
also on the tree's right-click menu, save notes as a file to share or
print.

**What is exported.** If a category is selected, every note in it, in
tree order, whatever the search shows. Otherwise the selected note, or
with nothing selected, the open note. Pending edits are saved first. A
category export starts with the category's name as a title, and each
note starts on a new page under its own name. A single note shows no
extra title, since the note speaks for itself. An empty category, or
nothing to export at all, is reported in the status bar and no dialog
opens.

**Where it goes.** A save dialog suggests the note's or category's name
(characters a file name cannot hold become `_`), in Documents the first
time and then wherever the last export went. The extension is added if
left off, and the dialog asks before replacing a file. Writing is
atomic. The status bar says "Exported <path>", or why it failed.

**PDF.** The note is rendered to HTML as for the View tab, styled with
`plainpad/print/pdf.css` instead of the theme, and printed by the same
browser engine in a hidden page with JavaScript off. The look is black
text on white whatever the theme: syntax colors dropped, tables with
black grid lines and the header row repeated on each page, code in a
box with long lines wrapped, quotes with a rule down the left side.
Links are underlined and stay clickable. Pictures keep their colors and
are shrunk to the page width; web pictures are fetched. Paper is Letter
where the system uses US measurements and A4 elsewhere, portrait, with
18 mm margins. Printing runs in the background; while one PDF is being
made, another is refused with a status message. The page goes through a
temporary file, since one set from a string is limited to 2 MB.

**Word.** The same HTML is laid out with `python-docx`, also black on
white: headings use Word's Heading styles (recolored black), bold,
italic, strikethrough, inline code, superscript; links are real
hyperlinks, underlined; tables use the Table Grid style with header
cells bold and column alignment kept; lists are hanging paragraphs with
the bullet or number written as text, so each list counts from its own
start, and task items show their ☑ / ☐; code blocks are monospace in a
box with every space and line kept; quotes are indented with a left
rule; a rule is a bottom border. Pictures are embedded and scaled to fit
the page, or the cell's share of it in a table. A picture Word cannot
show, such as WebP, is embedded as a PNG copy (an animated one keeps
its first frame); the stored image is never changed. A picture that
cannot be read at all shows its alt text in brackets, or `[image]`.
Links within the page, such as footnote references, keep their text
only, and footnotes' jump-back arrows are left out.

## 5. Autosave

- A save happens 4 seconds after the last keystroke.
- A pending save is also flushed immediately when: another note is opened,
  the tab changes, a search runs, the note is renamed, File > Save Now is
  used, or the app closes.
- Writes are atomic: text goes to a temporary file that then replaces the
  real one, so a crash cannot leave a half-written note.
- The status bar shows the time of the last save, or the error if a save
  failed. A failed save keeps the text in the editor and retries on the
  next change, and on every flush listed above, even after switching to
  another note.
- If something still cannot be saved when the app closes, it asks before
  quitting. No is the default, so the window stays open.

## 6. Notes and categories

### 6.1 Names

- A note's name is its file name without `.md`. There is no separate title.
- A new note is named with the current local time: `2026-11-16_143005`
  (`%Y-%m-%d_%H%M%S`). No colons, so it is a valid Windows file name.
- If that name is taken, `-2`, `-3`, and so on is appended.
- Rename rejects empty names, names that differ only by case from an
  existing note, the characters `\ / : * ? " < > |`, control characters,
  and Windows reserved names such as `CON` and `NUL` (also with a dot
  suffix, such as `CON.old`). Changing only the case of a note's own name
  is allowed. Leading and trailing spaces are trimmed.
- Category names follow the same case-insensitive uniqueness rule, and
  `Uncategorized` cannot be used as a category name.

### 6.2 Deleting

- Deleting a note asks for confirmation, then moves the file to
  `data/trash/`. Nothing is erased by the app. If the trash already holds
  a note with that name, the trashed file gets `_<timestamp>` appended.
- Deleting a category asks for confirmation, then moves its notes to
  `Uncategorized`. Notes are never deleted with a category.

## 7. Storage

```
data/
  notes/        one .md file per note, UTF-8
  images/       pictures linked from notes; see 4.3
  trash/        deleted notes
    images/     images moved out by Clean Up Unused Images
  index.json    categories and which note is in which
```

`data/` sits in the project folder and is git-ignored. The location is one
constant in `config.py`.

`index.json`:

```json
{
  "version": 1,
  "categories": [
    {"id": "3f9a1c2e", "name": "Recipes"}
  ],
  "assignments": {
    "2026-11-16_143005": "3f9a1c2e"
  }
}
```

- Category ids are random and never change, so renaming a category does not
  touch `assignments`.
- A note with no entry in `assignments` is in `Uncategorized`.
- On launch the index is reconciled with the folder: entries for missing
  files are dropped, and files added by hand show up in `Uncategorized`.
- If `index.json` cannot be read, it is renamed to
  `index.json.<timestamp>.corrupt` (never overwritten) and the app starts
  with no categories.

Window size, splitter position, the last open note, and the chosen theme
are remembered with `QSettings`.

## 8. Menus and keys

| Menu | Item | Key |
| --- | --- | --- |
| File | New Note | Ctrl+N |
| File | New Category | Ctrl+Shift+N |
| File | Rename | F2 |
| File | Delete | Del (when the tree has focus) |
| File | Save Now | Ctrl+S |
| File | Export as PDF... | |
| File | Export as Word Document... | |
| File | Clean Up Unused Images | |
| File | Exit | Ctrl+Q |
| Edit | Undo | Ctrl+Z |
| Edit | Redo | Ctrl+Y |
| Edit | Cut / Copy / Paste | Ctrl+X / Ctrl+C / Ctrl+V |
| Edit | Copy Note as Rich Text | Ctrl+Shift+C |
| Edit | Paste Formatted | Ctrl+Shift+V |
| Edit | Select All | Ctrl+A |
| Edit | Normalize Selection | Ctrl+Shift+L |
| Edit | Find | Ctrl+F (focuses the search box) |
| View | Edit tab | Ctrl+1 |
| View | View tab | Ctrl+2 |
| View | Toggle Edit / View | Ctrl+E |
| Settings | Theme > (one item per theme, current one checked) | |
| Help | Keyboard Shortcuts | F1 |
| Help | Images and Pasting | |
| Help | About | |

Rename and Delete act on the selected tree row, whether it is a note or a
category. Rename edits the row in place.

Undo and Redo always act on the open note, whatever has focus; the search
box still undoes its own typing with Ctrl+Z while it has focus. They are
greyed out when the open note has nothing to undo or redo, when no note
is open, and while the View tab is showing. Cut, Copy, Paste, and Select All act on whichever text box
has focus: the note editor or the search box. Copy and Select All also
work in the View tab. Copy Note as Rich Text, Paste Formatted, and
Normalize Selection always act on the open note.

The tree's right-click menu is described in 3.4.

**Help > Keyboard Shortcuts** (F1) opens a read-only table with three
columns: Where, Command, Keys. It lists every menu item that has a key,
read from the menus when the window opens, so it always matches them.
Below those come the keys a widget handles itself, which no menu item
carries: Enter, Del, and the browse keys in the tree (3.1), and Esc in
the search box (3.3). Those rows are `WIDGET_SHORTCUTS` in `config.py`.
Close or Esc dismisses it.

**Help > Images and Pasting** opens a read-only, scrollable page in the
current theme that explains, in plain words, how to paste and drop
pictures (Ctrl+V, dragging, Paste Formatted), what is kept and where,
using one picture in several notes, Clean Up Unused Images, and copying
pictures out (Copy image, Copy Note as Rich Text, the Gmail limit). Its
text is the markdown file `plainpad/help/images.md`, rendered when the
page opens; edit that file to change the page, keeping it true to 4.3
and 4.4. If the file cannot be read, the status bar says so.

## 9. Themes

Themes live in `plainpad/themes/`, one folder each:

```
plainpad/themes/<name>/
  app.qss       the window chrome (menus, tree, tabs, editors)
  preview.css   the View tab CSS the theme ships with
  theme.json    {"label": "..."} for the menu; optional
```

Any folder with both stylesheets is a theme and appears in
Settings > Theme with no code change. Without `theme.json` the menu shows
the folder name. Default is listed first, the rest by label. Switching is
instant and remembered across restarts.

There is no style editor in the app. To change a theme, edit its files by
hand. Changes to `preview.css` show the next time the View tab renders;
changes to `app.qss` show after switching themes or restarting. The chrome is applied on top of
Qt's Fusion style, because the native Windows style ignores parts of a
stylesheet.

| Theme | Look |
| --- | --- |
| `default` | The original CRT green. Never changes; see below. |
| `crt` | The same CRT green, in files meant to be edited. Used on first launch. |
| `dark` | ttkbootstrap's "darkly" palette: `#222222` background, `#ffffff` text, `#375a7f` accent, `#00bc8c` links. |
| `light` | White background, `#1f2328` text (15.8:1), `#0969da` accent and links (5.2:1), `#57606a` muted text (6.4:1). WCAG AA or better throughout. |

Default is the safe fallback:

- Its files never change. A test checks their hashes, so bad CSS can
  never break it.
- An unknown, missing, or incomplete theme falls back to it.

CRT details: black `#000000`, phosphor green `#33ff33`, dim green
`#1a8c1a`. Font stack `VT323`, `Consolas`, `Courier New`, `monospace`; no
font is bundled, `VT323` is used if installed. Its View CSS has a text
glow; Qt widgets cannot draw one, so only the View tab glows. Dark and
Light use Segoe UI for the chrome and Cascadia Mono or Consolas for the
editors.

## 10. Code layout

Three layers. Lower layers never import higher ones.

1. Storage and logic. No Qt imports. Fully unit-testable.
2. `Library`, one facade over the storage layer. The GUI's only way in.
3. GUI widgets, which talk to each other through Qt signals and are wired
   together in `MainWindow`.

| File | Contains | Purpose |
| --- | --- | --- |
| `plainpad/app.py` | `main()` | Build the application and show the window |
| `plainpad/__main__.py` | | `python -m plainpad` |
| `plainpad.pyw` | | Double-click launcher; switches to `.venv`, shows startup errors in a message box |
| `plainpad/config.py` | constants | Paths, delays, name format |
| `plainpad/models.py` | `Category`, `CategoryListing`, `Theme`, `RenderedPage`, `ImportedText`, `ExportedNote`, `ExportJob` | Plain data classes |
| `plainpad/crud.py` | `NoteStore`, `timestamp_name()`, `NoteNameError` | Create, read, update, delete note files |
| `plainpad/atomic_file.py` | `write_text_atomically()`, `write_bytes_atomically()` | The one crash-safe write, used by notes, index, and images |
| `plainpad/images.py` | `ImageStore`, `ImageFormatError` | Keep image files by content hash; move unused ones to the trash |
| `plainpad/image_links.py` | `image_link_for()`, `image_names_in()` | Build and find the links notes use for images |
| `plainpad/image_sources.py` | `ImageSourceReader`, `ImageSourceError` | Image bytes from a `data:`, `file:`, or web address |
| `plainpad/rich_import.py` | `RichTextImporter`, `sole_image_address()` | Clipboard HTML to markdown, storing its images |
| `plainpad/rich_export.py` | `RichTextExporter`, `write_out_checkboxes()` | A note or a copied selection as HTML with images embedded |
| `plainpad/export_html.py` | `ExportHtmlBuilder` | Notes as plain HTML for export: the PDF's page, and pictures for Word |
| `plainpad/docx_export.py` | `DocxExporter` | An export as a Word file, black on white |
| `plainpad/docx_blocks.py` | `BlockWriter` | Headings, paragraphs, lists, quotes, code, rules in Word |
| `plainpad/docx_tables.py` | `TableWriter` | Tables in Word, with header cells bold and column alignment kept |
| `plainpad/docx_runs.py` | `RunWriter` | Inline text, hyperlinks, and pictures in a Word paragraph |
| `plainpad/docx_run_style.py` | `RunStyle`, `styled_run()`, `last_run()` | Character formatting for Word runs, and how HTML tags set it |
| `plainpad/docx_borders.py` | `add_border()` | Black rules around Word paragraphs |
| `plainpad/print/pdf.css` | | The black on white stylesheet of every PDF export |
| `plainpad/categories.py` | `CategoryIndex` | Load, change, and save `index.json` |
| `plainpad/search.py` | `find_matching_notes()` | Keyword search |
| `plainpad/library.py` | `Library` | Facade over notes, categories, images, search |
| `plainpad/render.py` | `MarkdownRenderer` | Markdown and CSS to an HTML page |
| `plainpad/code_blocks.py` | `add_copy_links()` | Copy links on code blocks, and each block's text |
| `plainpad/theme_store.py` | `ThemeStore` | Find themes and read their stylesheets |
| `plainpad/text_normalize.py` | `TextNormalizer`, `NormalizeResult` | Convert look-alike characters to plain ones and remove anything not on the keep list |
| `plainpad/desktop_launch.py` | `DesktopLauncher` | Open the file browser, a terminal, Command Prompt, or PowerShell, per OS |
| `plainpad/theme.py` | `apply_theme()` | Put a theme's `app.qss` on the application |
| `plainpad/autosave.py` | `AutosaveTimer` | The 4 second idle timer |
| `plainpad/gui/main_window.py` | `MainWindow` | Layout and signal wiring |
| `plainpad/gui/tree_commands.py` | `TreeCommands` | Create, rename, move, delete notes and categories |
| `plainpad/gui/location_commands.py` | `LocationCommands` | The tree's right-click menu: file browser and terminals |
| `plainpad/gui/clipboard_commands.py` | `ClipboardCommands` | Paste images and formatted text; copy a note out as rich text, or one image as a picture |
| `plainpad/gui/export_commands.py` | `ExportCommands` | Export as PDF and Word: what to export, where, and the PNG copy of pictures Word cannot show |
| `plainpad/gui/pdf_printer.py` | `PdfPrinter` | Print an HTML page to a PDF file with a hidden browser page |
| `plainpad/gui/normalize_commands.py` | `NormalizeCommands` | Normalize Selection: clean the selection in place and copy it |
| `plainpad/gui/edit_availability.py` | `EditAvailability` | Enable Undo, Redo, and Normalize only when they can act |
| `plainpad/gui/button_row.py` | `install_button_row()` | The Undo / Redo / Normalize buttons in the menu bar's corner, or a toolbar under a native menu bar |
| `plainpad/gui/pasted_content.py` | `PastedContent` | Which images a paste or drop offers |
| `plainpad/gui/session.py` | `SessionMemory` | Window size, splitter, last note via `QSettings` |
| `plainpad/gui/actions.py` | `Actions`, `populate_menu_bar()`, `build_tree_menu()` | Menu items and key bindings |
| `plainpad/gui/sidebar.py` | `Sidebar` | Search box above the tree |
| `plainpad/gui/note_tree.py` | `NoteTree` | Collapsible tree, drag and drop |
| `plainpad/gui/tree_filter.py` | `TreeFilter` | Search filtering and restoring expanded state |
| `plainpad/gui/tree_items.py` | `make_item()`, `identity_of()` | What a tree row is and how to read it |
| `plainpad/gui/tab_area.py` | `TabArea` | The two tabs; flush and render on tab change |
| `plainpad/gui/editor_tab.py` | `EditorTab` | Markdown editor, per-note undo |
| `plainpad/gui/note_documents.py` | `NoteDocuments` | Each open note's document and failed-save mark, kept for the session |
| `plainpad/gui/preview_tab.py` | `PreviewTab`, `ExternalLinkPage` | Rendered view |
| `plainpad/gui/view_menu.py` | `build_view_menu()` | The View tab's right-click menu |
| `plainpad/gui/dialogs.py` | `ask_for_name()`, `confirm()`, `ask_for_save_path()`, `show_about()` | The modal prompts |
| `plainpad/gui/shortcuts_dialog.py` | `ShortcutsDialog`, `menu_shortcuts()` | Help > Keyboard Shortcuts |
| `plainpad/gui/help_dialog.py` | `HelpDialog` | A read-only Help page, such as Help > Images and Pasting |
| `plainpad/help/images.md` | | The text of Help > Images and Pasting |
| `plainpad/themes/<name>/` | `app.qss`, `preview.css`, `theme.json` | One theme; see 9 |
| `tests/test_*.py` | | Unit tests for layer 1 and 2 |
| `tests/test_gui.py` | | pytest-qt tests of the window: autosave, undo, search, rename, delete, failed saves, keyboard browsing, copy links, themes, right-click menu |
| `tests/test_gui_images.py` | | pytest-qt tests of image paste and drop, Paste Formatted, rich copy from both tabs, cleanup |
| `tests/test_gui_shortcuts.py` | | pytest-qt tests of the Keyboard Shortcuts menu item and table |
| `tests/test_gui_help.py` | | pytest-qt tests of Help > Images and Pasting |
| `tests/test_note_documents.py` | | Tests of the per-note documents and failed-save marks |
| `tests/test_gui_view_menu.py` | | pytest-qt tests of the View tab's right-click menu and Copy image |
| `tests/test_gui_normalize.py` | | pytest-qt tests of Normalize Selection, the Undo / Redo / Normalize enabled state, and the button row |
| `tests/test_export.py` | | Unit tests of the PDF page and the Word document an export produces |
| `tests/test_gui_export.py` | | pytest-qt tests of the export menu items, what gets exported, and a real PDF print |
| `tests/test_text_normalize.py` | | Unit tests of what Normalize converts, keeps, and removes |
| `tests/conftest.py`, `tests/gui_support.py`, `tests/image_samples.py` | | The shared window fixture, GUI stand-ins, sample images and a network stand-in |

Size: about 5,700 lines of Python (half of it docstrings and comments)
across 54 source files. `main_window.py`, `note_tree.py`, `library.py`
(a facade of one-line delegations), and `config.py` (constants only)
run over the 200 line guideline.

Dependencies beyond PyQt6: `Markdown` renders notes, with
`pymdown-extensions` for task lists, strikethrough, and bare links,
`mdx_truly_sane_lists` for 2 space nesting, and `Pygments` for syntax
highlighting; `markdownify` (with
`beautifulsoup4`) converts pasted HTML to markdown; `python-docx`
writes Word exports.

## 11. Out of scope

- Multiple notes open at once, or multiple windows
- Nested categories, tags, or a note in more than one category
- Sync, encryption, printing straight to a printer (export a PDF
  instead), export formats other than PDF and Word
- Resizing, cropping, or converting images; images shown in the editor
- Rich copy formats other than HTML (no RTF)
- Syntax highlighting in the editor or in rendered code blocks
- Find and replace inside a note
- Undo history that survives a restart
