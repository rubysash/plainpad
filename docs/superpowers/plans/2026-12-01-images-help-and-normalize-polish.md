# Images Help Page and Normalize Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Help > Images and Pasting, and fix the eight minor review
findings left from the Normalize work.

**Architecture:** Normalizer rule fixes stay in layer 1
(`text_normalize.py`, tables in `config.py`). The editor's per-note
document bookkeeping moves into a `NoteDocuments` class. The help page is
a markdown file rendered by the existing `MarkdownRenderer.body_html` into
a `QTextBrowser` dialog.

**Tech Stack:** Python 3, PyQt6, pytest, pytest-qt, flake8.

**Spec:** `docs/superpowers/specs/2026-12-01-images-help-and-normalize-polish-design.md`
(and `SPEC.md` 4.3, 4.4, 4.5 for the facts the help page states).

## Global Constraints

- Follow `CLAUDE.md`: PEP 8, 79 columns, type hints, docstrings, no
  magic constants outside `config.py`, no inline `setStyleSheet`, never
  edit `themes/default/`.
- Write non-ASCII characters in `.py` files as `\uXXXX` escapes.
- `EditorTab`'s public API (methods and signals) does not change.
- `pytest` and `flake8 plainpad tests` clean at the end of every task.
  Commit straight to `main`; push only at the end.

## Review Focus

1. Dropping an emptied list item must not eat a neighbouring line or a
   list item that still has text. (Task 1 test.)
2. The `NoteDocuments` split must keep failed-save retries and rename
   working; the existing GUI tests are the guard. (Task 3: full suite.)
3. The help page must state only what the app really does (SPEC 4.3/4.4
   are the source). (Task 4 test checks key facts.)
4. The help dialog must open with the theme applied and not crash at exit
   (QTextBrowser has no WebEngine, so no exit-order issue). (Task 4 test.)
5. An all-removed selection still removes the characters from the note.
   (Task 2 test.)

---

### Task 1: Normalizer rule fixes

**Files:**
- Modify: `plainpad/text_normalize.py`, `plainpad/config.py`, `SPEC.md`
  (4.5)
- Test: `tests/test_text_normalize.py`

**Interfaces:**
- Produces: kind key `"line_breaks"` placed after `"spaces"` in
  `NORMALIZE_KIND_LABELS`, labels `("line break", "line breaks")`.
  `config.LINE_ENDS = "\r\n"`, `config.NORMALIZE_REMOVED_MARK = "\x00"`
  (moved from `text_normalize.py`).

- [ ] **Step 1: Write the failing tests**

Add to `test_removes_everything_else` rows:
`("a  \U0001f389  b", "a b")`, `("a \U0001f389   b", "a b")`.
New test `test_emptied_list_item_is_dropped`, parametrized:
- `"Tasks:\n- \u2705\n- done"` → `"Tasks:\n- done"`
- `"Tasks:\n* \u2705"` → `"Tasks:"`
- `"- \u2705\nnext"` → `"next"`
- `"1. \u2705\n2. ok"` → `"2. ok"`
- `"- keep \u2705\n- x"` → `"- keep\n- x"` (item with text stays)
- `"a - \u2705 b"` → `"a - b"` (a dash mid-line is not a list marker)
New test `test_line_breaks_are_their_own_kind`:
`normalize("a\u2028b\vc").counts == {"line_breaks": 2}` and
`summary() == "Normalized: 2 line breaks"`.
Update `test_converts_to_plain_forms` expectations only if needed.

- [ ] **Step 2: Run to see them fail**

Run: `pytest tests/test_text_normalize.py -q`
Expected: the new rows and tests fail (three spaces left, bare `-`
left, `{"spaces": 2}`).

- [ ] **Step 3: Implement**

- Removed-run pattern: `before`/`after` groups become ` *` (any run of
  spaces), same gap rule.
- After removal, drop each line that the removal left as only a list
  marker: regex, multiline, `^[ \t]*(?:[-*+]|\d+[.)])[ \t]*(?:\r?\n|$)`,
  applied only to lines that held removed characters (match lines in
  the marked text before gaps are resolved, or compare line-by-line).
  If dropping the last line leaves a trailing `\n` from the previous
  line, remove that newline too (`"Tasks:\n* \u2705"` → `"Tasks:"`).
- `conversion()`: line breaks return kind `"line_breaks"`.
- Move `LINE_ENDS` and `REMOVED_MARK` to `config.py` (rename the latter
  `NORMALIZE_REMOVED_MARK`), keeping their comments.

- [ ] **Step 4: Run to see them pass**

Run: `pytest tests/test_text_normalize.py -q` — all pass.

- [ ] **Step 5: SPEC.md 4.5**

Spacing rule: "any spaces around removed characters collapse to one";
list items left empty are removed with their line; Word line breaks are
reported as "line breaks".

- [ ] **Step 6: Full check and commit**

`pytest`, `flake8 plainpad tests` clean.
Commit: "Normalize: collapse spaces, drop emptied list items, count line breaks"

---

### Task 2: Normalize command polish

**Files:**
- Modify: `plainpad/gui/normalize_commands.py`, `plainpad/gui/actions.py`,
  `plainpad/gui/editor_tab.py` (constant only), `plainpad/config.py`,
  `SPEC.md` (4.5, section 8)
- Test: `tests/test_gui_normalize.py`

**Interfaces:**
- Produces: `config.PARAGRAPH_SEPARATOR = "\u2029"` (moved).
  Menu text `Normali&ze Selection`.

- [ ] **Step 1: Write the failing tests**

- `test_all_removed_selection_keeps_the_clipboard` (Review Focus 5):
  put `"before"` on the clipboard; note `"a\U0001f389b"`; select range
  1–3 (the emoji is two UTF-16 units); trigger → note `"ab"`, clipboard
  text still `"before"`, status
  `"Normalized: 1 removed character; clipboard unchanged"`.
- Update `test_edit_menu_and_shortcuts_table_list_normalize`: menu text
  `"Normali&ze Selection"`; table row unchanged.
- `test_edit_menu_mnemonics_are_unique`: the letters after `&` in the
  Edit menu's action texts are all different (case-insensitive).

- [ ] **Step 2: Run to see them fail**

Run: `pytest tests/test_gui_normalize.py -q` — the three fail.

- [ ] **Step 3: Implement**

`normalize_selection`: when `result.text == ""`, skip the clipboard and
emit `result.summary() + "; clipboard unchanged"`. Change the action
text. Move `PARAGRAPH_SEPARATOR` to `config.py` and import it.

- [ ] **Step 4: Run to see them pass; SPEC; commit**

SPEC 4.5: the empty-result clipboard rule; section 8 row text unchanged
("Normalize Selection"). `pytest`, `flake8` clean.
Commit: "Normalize: keep the clipboard when nothing is left; unique mnemonic"

---

### Task 3: Move per-note documents out of EditorTab

**Files:**
- Create: `plainpad/gui/note_documents.py`
- Modify: `plainpad/gui/editor_tab.py`, `SPEC.md` (section 10 row and
  size note), `CLAUDE.md` (layer-1 list gains `text_normalize.py`)
- Test: `tests/test_note_documents.py`

**Interfaces:**
- Produces: `NoteDocuments(QObject)` with
  - `__init__(self, parent: QObject) -> None` — it is also the Qt owner
    of every document (QPlainTextEdit deletes a replaced document it
    owns, so documents must not belong to the editor).
  - `blank(self) -> QTextDocument` — an unmodified empty document, made
    once.
  - `document_for(self, name: str, text: str) -> QTextDocument` — the
    note's existing document, or a new unmodified one holding `text`.
  - `get(self, name: str) -> QTextDocument | None`
  - `rename(self, old: str, new: str) -> None` — moves the document and
    any failed mark.
  - `discard(self, name: str) -> None` — forgets the note, schedules its
    document for deletion, clears its failed mark.
  - `mark_failed(self, name: str) -> None` (only if it has a document),
    `forget_failure(self, name: str) -> None`,
    `take_failed(self) -> set[str]` (returns and clears),
    `has_failures(self) -> bool`.

- [ ] **Step 1: Write the failing tests** (`tests/test_note_documents.py`,
  use the `qtbot` fixture so a QApplication exists, `QObject()` parent)

- `test_document_for_reuses_and_ignores_new_text`: first call with
  `"a"` returns a doc with `"a"`, unmodified, with a
  `QPlainTextDocumentLayout`; second call with `"b"` returns the same
  object, still `"a"`.
- `test_rename_moves_document_and_failure`.
- `test_discard_forgets_document_and_failure`.
- `test_mark_failed_needs_a_document`: marking an unknown name leaves
  `has_failures()` False.
- `test_take_failed_clears`.
- `test_blank_is_empty_and_reused`.

- [ ] **Step 2: Run to see them fail** — `ModuleNotFoundError`.

- [ ] **Step 3: Implement `NoteDocuments`; switch `EditorTab` to it**

`EditorTab` keeps every public method and signal; `new_document` goes
(it was only used internally). `editor_tab.py` must end under 200 lines.

- [ ] **Step 4: Run all tests** — `pytest` full suite passes (Review
  Focus 2), `flake8` clean, `wc -l plainpad/gui/editor_tab.py` < 200.

- [ ] **Step 5: Docs and commit**

SPEC section 10: `note_documents.py` row. CLAUDE.md layer-1 list: add
`text_normalize.py`. Commit: "Move per-note documents out of EditorTab"

---

### Task 4: Help > Images and Pasting

**Files:**
- Create: `plainpad/help/images.md`, `plainpad/gui/help_dialog.py`
- Modify: `plainpad/config.py`, `plainpad/gui/actions.py`,
  `plainpad/gui/main_window.py`, `SPEC.md` (section 8 table, a Help
  note, section 10 rows, size note)
- Test: `tests/test_gui_help.py`

**Interfaces:**
- Consumes: `MarkdownRenderer.body_html(markdown_text: str) -> str`.
- Produces:
  - `config.HELP_DIR = Path(__file__).resolve().parent / "help"`,
    `config.IMAGES_HELP_FILE = HELP_DIR / "images.md"`,
    `config.IMAGES_HELP_TITLE = "Images and Pasting"`,
    `config.HELP_DIALOG_SIZE = (720, 640)`.
  - `Actions.images_help` — text `&Images and Pasting`, no shortcut.
    Help menu order: Keyboard Shortcuts, Images and Pasting, separator,
    About.
  - `HelpDialog(parent: QWidget, title: str, html: str)` — a `QDialog`
    with a read-only `QTextBrowser` (`self.browser`, external links
    open in the system browser) and a Close button.

- [ ] **Step 1: Write the failing tests** (`tests/test_gui_help.py`)

- `test_help_menu_lists_images_help`: Help menu labels (non-separator)
  are `["&Keyboard Shortcuts", "&Images and Pasting", "&About Plainpad"]`.
  Update `tests/test_gui_shortcuts.py::test_help_menu_offers_keyboard_shortcuts_on_f1`
  to the same list.
- `test_images_help_opens_a_dialog_with_the_page`: monkeypatch
  `HelpDialog.exec` to record `self.browser.toPlainText()`; trigger
  `window._actions.images_help` → recorded text contains `"Ctrl+V"`,
  `"Ctrl+Shift+V"`, `"Copy image"`, `"Clean Up Unused Images"`,
  `"20 MB"`, `"GIF"`.
- `test_images_help_file_covers_the_facts`: read `IMAGES_HELP_FILE`; it
  mentions `data/images`, `PNG`, `JPEG`, `WebP`, `Paste Formatted`,
  `Copy Note as Rich Text`, `Gmail`.

- [ ] **Step 2: Run to see them fail** — `AttributeError` / missing file.

- [ ] **Step 3: Write `plainpad/help/images.md`**

Short sections, plain words, accurate to SPEC 4.3/4.4: Pasting a
picture (Ctrl+V: screenshots, files copied in Explorer or Finder, a
browser's Copy image; dragging in files or web pictures; what you see:
a link in Edit, the picture in View); Pasting from Word, Outlook, or a
web page (Paste Formatted; pictures fetched; ones behind a login stay as
links; Ctrl+V gives plain text); What is kept (exact copy in
`data/images/`, GIFs stay animated, PNG/JPEG/GIF/WebP, 20 MB each, same
picture twice is one file); Using a picture in more than one note (copy
the link; deleting a link never deletes the file); Cleaning up (File >
Clean Up Unused Images moves unused files to `data/trash/images/`;
nothing is erased); Copying pictures out (View tab right-click Copy
image; Edit > Copy Note as Rich Text; Gmail takes pictures only one at
a time via Copy image).

- [ ] **Step 4: Implement `HelpDialog` and wire it**

`help_dialog.py` mirrors `ShortcutsDialog`'s layout. `MainWindow`
connects `images_help.triggered` to a lambda that reads
`IMAGES_HELP_FILE` (UTF-8), renders with a `MarkdownRenderer`, and opens
`HelpDialog(self, IMAGES_HELP_TITLE, html).exec()`. If the file cannot
be read, show the error in the status bar instead.

- [ ] **Step 5: Run to see them pass; see it**

`pytest tests/test_gui_help.py tests/test_gui_shortcuts.py -q` pass.
Render the dialog offscreen with `QT_QPA_FONTDIR=C:/Windows/Fonts` and
look at it in the CRT theme: readable, scrolls, Close works.

- [ ] **Step 6: Docs and commit**

SPEC section 8: row `| Help | Images and Pasting | |` between Keyboard
Shortcuts and About, plus a sentence on what it shows and that its text
is `plainpad/help/images.md`. Section 10 rows: `help_dialog.py`,
`help/images.md`, `tests/test_gui_help.py`, `tests/test_note_documents.py`.
Update the size note (count with `wc -l`). `pytest`, `flake8` clean.
Commit: "Add Help > Images and Pasting"; then `git push origin main`.
