# Normalize and the Button Row Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Normalize command that cleans the selected text in place
and copies it, plus Undo / Redo / Normalize buttons beside the menus.

**Architecture:** The cleanup rules are a Qt-free `TextNormalizer` in
layer 1 (`plainpad/text_normalize.py`), with every character table in
`config.py`. In the GUI, `NormalizeCommands` runs it on the editor's
selection, `EditAvailability` keeps the three actions enabled correctly,
and `install_button_row()` places a `QToolBar` in the menu bar's corner
(or as a window toolbar when the menu bar is native, as on macOS).
`MainWindow` only constructs and connects them.

**Tech Stack:** Python 3, PyQt6, pytest, pytest-qt, flake8. Stdlib
`unicodedata` and `re` only; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-01-normalize-and-button-row-design.md`.
`SPEC.md` is the product source of truth and is updated in each task.

**Amendment:** Task 1 switched to a keep list (see the design doc's
Amendment and SPEC.md 4.5). Kind keys are now `quotes`, `dashes`,
`ellipses`, `spaces`, `removed`; there is no emoji table. Tasks 2 and 3
are unaffected.

## Global Constraints

- Follow `CLAUDE.md`: PEP 8, 79 columns, type hints on every signature,
  docstrings on every module/class/public method, functions ~30 lines.
- `text_normalize.py` imports no Qt. Constants (character tables, emoji
  ranges, kind labels) live in `config.py`.
- No `setStyleSheet` in widgets; styling goes in `themes/crt`, `dark`,
  `light` `app.qss`. Never edit `themes/default/`.
- Accented letters, non-Latin letters, tabs, `\n`, `\r`, backticks, and
  `« »` are never changed.
- Kept even though Unicode calls them emoji: `©` `®` `™`.
- Normalize shortcut: `Ctrl+Shift+L`. Menu text `&Normalize Selection`,
  button text `Normalize`.
- Anything the app puts on the clipboard carries
  `config.RICH_COPY_MARKER_FORMAT`.
- Tests never touch the network or the real `data/` folder.
- Always use `.venv`. `pytest` and `flake8 plainpad tests` must be clean
  at the end of every task. Commit straight to `main`.

## Review Focus

1. Multi-line selection: `QTextCursor.selectedText()` returns U+2029
   instead of `\n`; line breaks must survive Normalize. (Task 2 test.)
2. Switching notes: Undo/Redo enabled state must follow the newly shown
   note's history, not the previous note's. (Task 2 test.)
3. Emoji removal must not leave double spaces or trailing spaces:
   `"Great 🎉 job"` → `"Great job"`, `"Done ✅"` → `"Done"`. (Task 1 test.)
4. Normalize on already-clean text must not add an empty undo step or
   mark the note modified, but still copies. (Task 2 test.)
5. Undo button pressed while the tree has focus must undo the note, not
   do nothing. (Task 2 test.)

---

### Task 1: TextNormalizer (layer 1)

**Files:**
- Create: `plainpad/text_normalize.py`
- Modify: `plainpad/config.py` (new section `# --- Normalize ---`)
- Modify: `SPEC.md` (new section 4.5 Normalize: rules table from the
  design doc; add `text_normalize.py` row to the section 10 table)
- Test: `tests/test_text_normalize.py`

**Interfaces:**
- Produces:
  - `NormalizeResult` — frozen dataclass: `text: str`,
    `counts: dict[str, int]` (kind key → number of characters or
    sequences changed; only kinds with a nonzero count are present).
    Property `changed: bool` (any count > 0). Method
    `summary() -> str`.
  - `TextNormalizer` — `normalize(self, text: str) -> NormalizeResult`.
  - Kind keys, in this fixed order (also the summary order):
    `"quotes"`, `"dashes"`, `"ellipses"`, `"spaces"`, `"hidden"`,
    `"emojis"`.

- [ ] **Step 1: Add the config tables**

In `config.py`, new section with these names and contents:

- `NORMALIZE_DOUBLE_QUOTES = "“”„‟″＂"` → `"`
- `NORMALIZE_SINGLE_QUOTES = "‘’‚‛′＇"` → `'`
- `NORMALIZE_LONG_DASHES = "—―⸺⸻"` → em-dash rule
- `NORMALIZE_SHORT_DASHES = "‐‑‒–−﹘﹣－"` → `-`
- `NORMALIZE_ELLIPSES = "…"` → `...`
- `NORMALIZE_LINE_BREAKS = "\u000b  "` → `\n` (kind `spaces`;
  `\v` is Word's manual line break)
- `NORMALIZE_EXTRA_HIDDEN: tuple[tuple[int, int], ...]` — invisible
  characters that are not category Cf: `(0x034F, 0x034F)`,
  `(0x115F, 0x1160)`, `(0x17B4, 0x17B5)`, `(0x3164, 0x3164)`,
  `(0xFFA0, 0xFFA0)`, `(0xFE00, 0xFE0F)`, `(0xE0100, 0xE01EF)`.
- `NORMALIZE_KEPT_SYMBOLS = "©®™"`
- `EMOJI_PICTOGRAPHIC_RANGES: tuple[tuple[int, int], ...]` — every
  `Extended_Pictographic` range from
  `https://www.unicode.org/Public/UCD/latest/ucd/emoji/emoji-data.txt`,
  adjacent ranges merged, with `©`, `®`, `™` cut out. Generate it once
  with a throwaway script in the scratchpad (not committed); write hex
  literals, several pairs per line. Comment above it: source URL, the
  Unicode version from the file header, and "merged; © ® ™ removed".
- `EMOJI_START_RANGES` — regional indicators `(0x1F1E6, 0x1F1FF)`;
  these start an emoji run like pictographs do.
- `EMOJI_ATTACHED_RANGES` — characters that belong to the emoji before
  them: `(0x1F3FB, 0x1F3FF)` skin tones, `(0xFE0E, 0xFE0F)`,
  `(0x20E3, 0x20E3)` keycap, `(0xE0020, 0xE007F)` tags,
  `(0x200D, 0x200D)` joiner (only when followed by another pictograph).
- `NORMALIZE_KIND_LABELS: dict[str, tuple[str, str]]` (singular,
  plural), in the kind order above: quotes `("smart quote",
  "smart quotes")`, dashes `("dash", "dashes")`, ellipses
  `("ellipsis", "ellipses")`, spaces `("odd space", "odd spaces")`,
  hidden `("hidden character", "hidden characters")`, emojis
  `("emoji", "emojis")`.

- [ ] **Step 2: Write the failing tests**

`tests/test_text_normalize.py`, one test per row, using
`TextNormalizer().normalize(x)`:

```python
@pytest.mark.parametrize(("raw", "clean"), [
    ("“hi”", '"hi"'),
    ("it’s", "it's"),
    ("wait…", "wait..."),
    ("a—b", "a - b"),
    ("a — b", "a - b"),
    ("a — b", "a - b"),
    ("1–2", "1-2"),
    ("x−y", "x-y"),
    ("a b c d", "a b c d"),
    ("zero​width‌‍﻿", "zerowidth"),
    ("soft­hyphen", "softhyphen"),
    ("‮ltr‬⁦x⁩", "ltrx"),
    ("tag\U000e0041\U000e0042", "tag"),
    ("Great \U0001f389 job", "Great job"),
    ("Done ✅", "Done"),
    ("✅ Done", "Done"),
    ("a \U0001f389b", "a b"),
    ("x\U0001f468‍\U0001f469‍\U0001f467y", "xy"),
    ("hi \U0001f44d\U0001f3fd there", "hi there"),
    ("flag \U0001f1fa\U0001f1f8 here", "flag here"),
    ("1️⃣", "1"),
    ("© ® ™", "© ® ™"),
    ("café über жук 日本", "café über жук 日本"),
    ("tab\there\r\nnext", "tab\there\r\nnext"),
    ("«bonjour» `code`", "«bonjour» `code`"),
    ("line two\vthree", "line\ntwo\nthree"),
])
def test_normalize_cleans(raw: str, clean: str) -> None: ...
```

Plus:

- `test_counts_by_kind`: `normalize("“a”—\U0001f389​")`
  has `counts == {"quotes": 2, "dashes": 1, "hidden": 1, "emojis": 1}`.
- `test_summary_lists_kinds_in_order_with_plurals`: that result's
  `summary() == "Normalized: 2 smart quotes, 1 dash, 1 hidden character, 1 emoji"`.
- `test_clean_text_is_unchanged`: `normalize("plain")` →
  `text == "plain"`, `changed is False`, `counts == {}`,
  `summary() == "Nothing to normalize"`.
- `test_an_emoji_sequence_counts_once`: family emoji above counts
  `{"emojis": 1}`.

- [ ] **Step 3: Run the tests to see them fail**

Run: `pytest tests/test_text_normalize.py -v`
Expected: collection error, `ModuleNotFoundError: plainpad.text_normalize`.

- [ ] **Step 4: Implement `TextNormalizer` and `NormalizeResult` in `plainpad/text_normalize.py`**

Build the compiled regexes / translation tables once in `__init__` from
the config constants. Apply passes in this order so each sees the
previous one's output: emojis → hidden → spaces/line breaks → quotes →
ellipses → dashes.

- Emoji run: a start character (pictographic or regional indicator, not
  in `NORMALIZE_KEPT_SYMBOLS`) followed by any attached characters, where
  `U+200D` + another start continues the same run. One run counts as one
  emoji. Spacing: if a space sat on both sides, leave one space; if the
  run is at the start or end of a line (or the text), drop the adjacent
  space; otherwise keep whatever single space there was. The tests in
  step 2 pin this exactly.
- Hidden: `unicodedata.category(c) == "Cf"` or in
  `NORMALIZE_EXTRA_HIDDEN`, plus category `Cc` other than `\t`, `\n`,
  `\r`, `\v` (which is a line break). Standalone attached characters
  (e.g. a lone `U+FE0F` after `©`, or `U+20E3` after a digit) are removed
  here; `U+20E3` counts as `emojis`, the rest as `hidden`.
- Spaces: category `Zs` other than `" "` → `" "`.
- Long dash: `re.sub(r" *[<long dashes>] *", " - ", ...)` — runs after
  spaces, so no-break spaces around it already became plain spaces.

`summary()`: `"Normalized: "` + comma-joined `f"{n} {label}"` using the
singular label when `n == 1`; `"Nothing to normalize"` when unchanged.

- [ ] **Step 5: Run the tests to see them pass**

Run: `pytest tests/test_text_normalize.py -v`
Expected: all pass.

- [ ] **Step 6: Update SPEC.md**

Add `### 4.5 Normalize` with the rules (table from the design doc, the
em-dash spacing rule, the emoji spacing rule, © ® ™ kept, what is never
touched). Add the `text_normalize.py` row to the section 10 table:
`| plainpad/text_normalize.py | TextNormalizer, NormalizeResult | Clean smart quotes, odd dashes and spaces, hidden characters, and emojis out of text |`.

- [ ] **Step 7: Full check and commit**

Run: `pytest` and `flake8 plainpad tests` — both clean.

```bash
git add plainpad/text_normalize.py plainpad/config.py SPEC.md tests/test_text_normalize.py
git commit -m "Add TextNormalizer for cleaning pasted text"
```

---

### Task 2: Normalize command, editor support, and action state

**Files:**
- Modify: `plainpad/gui/editor_tab.py`
- Create: `plainpad/gui/normalize_commands.py`
- Create: `plainpad/gui/edit_availability.py`
- Modify: `plainpad/gui/actions.py` (new action, Edit menu)
- Modify: `plainpad/gui/main_window.py` (construct and connect only)
- Modify: `SPEC.md` (4.5 behavior, section 8 table and its notes,
  section 10 rows)
- Test: `tests/test_gui_normalize.py`

**Interfaces:**
- Consumes: `TextNormalizer.normalize(text) -> NormalizeResult`,
  `NormalizeResult.text`, `.changed`, `.summary()` (Task 1).
- Produces:
  - `EditorTab.document_swapped = pyqtSignal()` — emitted at the end of
    `open_note` (when the document actually changes) and `close_note`.
  - `EditorTab.selected_text(self) -> str` — selection with U+2029
    turned back into `\n`; `""` when nothing is selected.
  - `EditorTab.replace_selection(self, text: str) -> None` — one
    undoable edit; the inserted text is left selected.
  - `Actions.normalize` — `QAction`, text `&Normalize Selection`,
    shortcut `Ctrl+Shift+L`, `iconText` `Normalize`.
  - `NormalizeCommands(editor: EditorTab, normalizer: TextNormalizer,
    parent: QObject)` with `status_message = pyqtSignal(str)` and
    `normalize_selection(self) -> None`.
  - `EditAvailability(editor: EditorTab, actions: Actions)` (a
    `QObject` parented to the editor) with `refresh(self) -> None`.
  - `MainWindow._normalize: NormalizeCommands` (tests use it).

- [ ] **Step 1: Write the failing GUI tests**

`tests/test_gui_normalize.py`, using the `window` fixture and
`new_note`/`status` from `tests.gui_support`. Put text in with
`editor.insertPlainText(raw)` (keyClicks cannot type these characters).
Add a local helper `select_range(editor, start, end)` that sets a
`QTextCursor` selection.

- `test_normalize_replaces_selection_and_copies`: raw
  `"He said “hi”—ok"`, `editor.selectAll()`,
  `window._actions.normalize.trigger()` → `editor.toPlainText() ==
  'He said "hi" - ok'`; `QApplication.clipboard().text()` equals the
  same; clipboard `mimeData().hasFormat(RICH_COPY_MARKER_FORMAT)`;
  `status(window) == "Normalized: 2 smart quotes, 1 dash"`.
- `test_one_undo_restores_the_original`: after the above,
  `editor.undo()` → text is the raw string again.
- `test_only_the_selection_changes`: raw `"“a” “b”"`,
  select range 0–3 → text `'"a" “b”'`.
- `test_line_breaks_survive` (Review Focus 1): raw
  `"one’s\ntwo’s"`, select all → `"one's\ntwo's"`, clipboard
  text the same.
- `test_normalized_text_is_autosaved`: `qtbot.waitUntil(lambda:
  library.read_note(name) == expected)`.
- `test_clean_selection_adds_no_undo_step` (Review Focus 4): raw
  `"plain"`, let autosave finish, select all, trigger → text unchanged,
  `not editor.document().isModified()`, clipboard text `"plain"`,
  `status(window) == "Nothing to normalize"`.
- `test_no_selection_disables_normalize_and_does_nothing`: note with
  text, no selection → `not window._actions.normalize.isEnabled()`;
  calling `window._normalize.normalize_selection()` leaves the text and
  sets status `"Select text to normalize first"`.
- `test_undo_and_redo_follow_the_open_note` (Review Focus 2): note A
  typed into → `actions.undo.isEnabled()`; new empty note B →
  `not actions.undo.isEnabled()`; `window.open_note(A)` →
  `actions.undo.isEnabled()`; `editor.undo()` →
  `actions.redo.isEnabled()`.
- `test_everything_disabled_without_a_note`: fresh window → undo, redo,
  normalize all disabled.
- `test_undo_targets_the_note_when_the_tree_has_focus` (Review Focus 5):
  type into a note, `window._sidebar.tree.setFocus()`,
  `window._actions.undo.trigger()` → editor text changed back.
- `test_edit_menu_and_shortcuts_table_list_normalize`: the Edit menu's
  action texts include `"&Normalize Selection"` with shortcut
  `"Ctrl+Shift+L"`; `ShortcutsDialog` rows (helper copied from
  `test_gui_shortcuts.py` or imported) contain
  `("Edit", "Normalize Selection", "Ctrl+Shift+L")`.

- [ ] **Step 2: Run them to see them fail**

Run: `pytest tests/test_gui_normalize.py -v`
Expected: failures on `AttributeError` (`normalize`, `_normalize`) and
the enabled-state assertions.

- [ ] **Step 3: Editor support in `editor_tab.py`**

Add `document_swapped`, `selected_text()`, `replace_selection(text)`
per the Interfaces block. `replace_selection` inserts with the current
`textCursor()` (one undo step), then moves the anchor back by
`len(text)` so the new text is selected.

- [ ] **Step 4: `NormalizeCommands` in `normalize_commands.py`**

`normalize_selection()`: empty `selected_text()` → emit
`"Select text to normalize first"` and return. Otherwise normalize;
call `replace_selection` only if `result.changed`; put `result.text` on
the clipboard as a `QMimeData` with `setText` plus
`setData(RICH_COPY_MARKER_FORMAT, b"1")`; emit `result.summary()`.

- [ ] **Step 5: `EditAvailability` in `edit_availability.py`**

`refresh()` sets: `undo` enabled = editor enabled and
`document().isUndoAvailable()`; `redo` likewise with
`isRedoAvailable()`; `normalize` = editor enabled and
`textCursor().hasSelection()`. Connect `undoAvailable`,
`redoAvailable`, `copyAvailable`, and `document_swapped` to `refresh`;
call it once at construction. Docstring says why `document_swapped` is
needed: `setDocument` does not re-emit the availability signals.

- [ ] **Step 6: Action and menu in `actions.py`**

Add `self.normalize` after `select_all` with `setIconText("Normalize")`.
In `populate_menu_bar`, put it in the Edit menu after Select All, inside
its own separators (before Find). Update the class docstring's Edit
line.

- [ ] **Step 7: Wire in `main_window.py`**

Construct `self._normalize = NormalizeCommands(self._tabs.editor,
TextNormalizer(), self)` and `EditAvailability(self._tabs.editor,
self._actions)` next to `ClipboardCommands`. Remove `undo` and `redo`
from `edit_methods`; connect `actions.undo` / `actions.redo` straight to
`tabs.editor.undo` / `.redo` (the search box keeps its own Ctrl+Z,
because `QLineEdit` claims that shortcut while focused). Connect
`actions.normalize.triggered` to `normalize_selection` and its
`status_message` to the status bar. Add `NormalizeCommands` to the
module docstring's list of delegates.

- [ ] **Step 8: Run the tests to see them pass**

Run: `pytest tests/test_gui_normalize.py -v`
Expected: all pass.

- [ ] **Step 9: Update SPEC.md**

In 4.5, add the behavior: Edit > Normalize Selection (Ctrl+Shift+L)
and the button; replaces the selection as one undoable edit, leaves it
selected, copies the result; already clean → note untouched, still
copied, "Nothing to normalize"; no selection → disabled, status hint.
Section 8: add `| Edit | Normalize Selection | Ctrl+Shift+L |` after
Select All; change the note under the table so Undo and Redo always act
on the open note, and the remaining Edit items act on the focused text
box. Section 10: rows for `normalize_commands.py` and
`edit_availability.py`; add "normalize" to the `test_gui` row list or a
new `tests/test_gui_normalize.py` row.

- [ ] **Step 10: Full check and commit**

Run: `pytest` and `flake8 plainpad tests` — both clean.

```bash
git add plainpad/gui SPEC.md tests/test_gui_normalize.py
git commit -m "Add Normalize Selection and keep Undo/Redo state in step"
```

---

### Task 3: Button row

**Files:**
- Create: `plainpad/gui/button_row.py`
- Modify: `plainpad/gui/main_window.py` (one call in `__init__`)
- Modify: `plainpad/themes/crt/app.qss`, `dark/app.qss`, `light/app.qss`
- Modify: `SPEC.md` (section 2 window layout; section 10 row)
- Test: `tests/test_gui_normalize.py` (append)

**Interfaces:**
- Consumes: `Actions.undo`, `Actions.redo`, `Actions.normalize`
  (Task 2).
- Produces: `install_button_row(window: QMainWindow, actions: Actions,
  native_menu_bar: bool) -> QToolBar`. The toolbar's object name is
  `buttonRow` (put the string in `config.py` as
  `BUTTON_ROW_OBJECT_NAME`).

- [ ] **Step 1: Write the failing tests**

- `test_button_row_sits_in_the_menu_bar_corner`: on the `window`
  fixture, `window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)` is
  a `QToolBar` named `buttonRow` whose `actions()` are
  `[undo, redo, normalize]`.
- `test_native_menu_bar_gets_a_window_toolbar`: fresh `QMainWindow`
  (added to `qtbot`), `install_button_row(win, actions, True)` →
  `win.toolBarArea(bar) == Qt.ToolBarArea.TopToolBarArea`, `not
  bar.isMovable()`, `win.menuBar().cornerWidget(...) is None`. Build
  `actions` with `Actions(win, [], "Show")`.
- `test_buttons_follow_action_state`: in the fixture window with no note
  open, the toolbar's button for `undo`
  (`bar.widgetForAction(actions.undo)`) is disabled.
- `test_shipped_themes_style_the_button_row`: in
  `tests/test_theme_store.py` style, every shipped theme except
  `default` has `"QToolBar#buttonRow"` in its qss.

- [ ] **Step 2: Run them to see them fail**

Run: `pytest tests/test_gui_normalize.py tests/test_theme_store.py -v`
Expected: `ImportError` for `button_row` and the qss assertion failing.

- [ ] **Step 3: Implement `install_button_row` in `button_row.py`**

Create the `QToolBar`, set its object name, add the three actions with
`Qt.ToolButtonStyle.ToolButtonTextOnly`. `native_menu_bar` false →
`window.menuBar().setCornerWidget(bar, Qt.Corner.TopRightCorner)`; true
→ `bar.setMovable(False)` and `window.addToolBar(bar)`. Module docstring
says why: a native menu bar (macOS, some Linux desktops) lives outside
the window and cannot hold widgets.

- [ ] **Step 4: Call it from `MainWindow.__init__`**

Right after `populate_menu_bar`:
`install_button_row(self, self._actions,
self.menuBar().isNativeMenuBar())`.

- [ ] **Step 5: Theme styles**

In `crt`, `dark`, `light` `app.qss`, under the Menus section, add
`QToolBar#buttonRow` (no border, transparent background, no spacing
beyond 2px) and `QToolBar#buttonRow QToolButton` rules for normal,
`:hover`, `:pressed`, and `:disabled`, using each theme's existing
menu-bar colors (crt: hover `#33ff33` background with `#000000` text,
disabled `#1a8c1a`). Do not touch `themes/default/`.

- [ ] **Step 6: Run the tests to see them pass**

Run: `pytest tests/test_gui_normalize.py tests/test_theme_store.py -v`
Expected: all pass.

- [ ] **Step 7: Update SPEC.md**

Section 2: the menu bar row also holds Undo, Redo, and Normalize buttons
at its right end; with a native menu bar (macOS) they are a fixed
toolbar at the top of the window instead; buttons grey out exactly when
their menu items do. Section 10: `button_row.py` row. Remove nothing
from section 11 (undo across restarts stays out of scope).

- [ ] **Step 8: Full check, see it, and commit**

Run: `pytest` and `flake8 plainpad tests` — both clean.
Run `python -m plainpad` and screenshot the window with the CRT theme:
buttons sit at the right of the menu row, Normalize enables when text is
selected.

```bash
git add plainpad/gui/button_row.py plainpad/gui/main_window.py plainpad/themes SPEC.md tests
git commit -m "Add the Undo / Redo / Normalize button row"
```
