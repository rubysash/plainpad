# Normalize and the button row — design

Date: 2026-12-01. Size: small project.

## Amendment (2026-12-01, during Task 1): keep list, not remove list

The user asked for a list of characters to **keep** rather than a list
to remove. This replaces the "Cleanup rules" table's emoji and hidden
rows and the emoji-ranges approach below:

- Conversions still run first (quotes, dashes, ellipsis, odd spaces,
  line separators), so `it’s` becomes `it's`, not `its`.
- Then only this survives: printable ASCII plus tab/newline/CR; letters,
  digits, and accent marks in **any** language (user's choice); and
  `© ® ™ € £ ¥ ¢ ° ± × ÷ § ¶ ¿ ¡ « »` (user's choice). Invisible
  letters/marks (Hangul fillers, variation selectors, CGJ) are excluded.
- Everything else is removed, counted as "removed characters". The
  emoji table and the separate hidden/emoji counts are dropped.
- The spacing rule now applies to any run of removed characters.

SPEC.md section 4.5 is the authoritative statement of the rules.

## Intent

Text pasted from Office products and AI tools carries smart quotes,
invisible characters, odd spaces, em dashes, and emojis that give away
where it came from or break other tools. The user wants one click that
cleans a selection in place and hands the clean text over on the
clipboard. They also want Undo, Redo, and Normalize as clickable buttons
next to the menus, not only as menu items.

## Goals

- A **Normalize** button: replaces the editor's selected text with a
  cleaned version as one undoable edit, and puts the cleaned text on the
  clipboard. The status bar reports what was changed, by kind, e.g.
  "Normalized: 3 smart quotes, 2 hidden characters".
- **Undo** and **Redo** buttons that do the same as Edit > Undo / Redo
  and grey out when there is nothing to undo or redo.
- Normalize greys out when nothing is selected. If triggered anyway with
  no selection, the note is unchanged and the status bar asks for a
  selection.
- Works on Windows, macOS, and Debian.

## Non-goals

- No change to the tree's right-click menu. The user had not seen it; it
  already shows the file browser and terminal per OS.
- No normalizing a whole note without a selection.
- No Normalize item on the View tab.

## Anti-goals

- Never touch real text: accented letters, non-Latin scripts, tabs, and
  line endings stay as they are.
- Never write the clipboard without the cleaned text actually going into
  the note too (they are one action).

## Cleanup rules

| Found | Becomes |
|---|---|
| “ ” „ ‟ ″ (double smart quotes) | `"` |
| ‘ ’ ‚ ‛ ′ (single smart quotes) | `'` |
| … | `...` |
| — (em dash) | ` - ` (spaces then collapsed to one each side) |
| – (en dash), ‐ ‑ ‒ − (other hyphens/minus) | `-` |
| No-break space, narrow no-break, thin, hair, figure, en/em spaces, ideographic space, other Unicode spaces | ` ` |
| Zero-width space/joiner/non-joiner, word joiner, soft hyphen, BOM, bidi controls (LRM, RLM, LRE..PDF, LRI..PDI), invisible tag characters U+E0000–E007F, interlinear annotation marks, other format (Cf) characters | removed |
| Emojis (Unicode Extended_Pictographic), skin-tone modifiers, variation selectors, regional indicators, combining keycap U+20E3 | removed |
| © ® ™ | kept (typography, even though Unicode lists them as emoji) |

Em dash rule detail: "a—b" becomes "a - b", and "a — b" also becomes
"a - b", never "a  -  b". Only spaces directly around the replaced dash
are collapsed; other spacing in the text is untouched.

Keycaps: in 1️⃣ the digit stays; U+FE0F and U+20E3 go.

## Approaches

1. **Emoji ranges table in `config.py`, generated from Unicode's
   `emoji-data.txt` Extended_Pictographic property.** Chosen. No new
   dependency; the property covers reserved future emoji blocks, so new
   emojis are caught. Cost: about 40 lines of ranges, with a comment
   saying how they were made.
2. `regex` package with `\p{Extended_Pictographic}`. Rejected: a new
   compiled dependency on three OSes for one feature.
3. `emoji` package. Rejected: dependency, and it only knows emojis that
   exist when it was released.

## Design

- **`plainpad/text_normalize.py`** (layer 1, no Qt): a `TextNormalizer`
  class with `normalize(text) -> NormalizeResult`, where the result holds
  the cleaned text and a count per kind of change (smart quotes, dashes,
  spaces, hidden characters, emojis, ellipses). Character tables and
  emoji ranges live in `config.py`. Unit tested with pytest.
- **Editor**: `EditorTab` gets a public method that replaces the current
  selection with given text as one undoable edit, and exposes the
  document's undo/redo availability and the selection state as signals
  (`QPlainTextEdit` already emits `undoAvailable`, `redoAvailable`,
  `copyAvailable`).
- **Actions**: a new `normalize` QAction in `actions.py`, also added to
  the Edit menu so it appears in the shortcuts table. Undo and Redo reuse
  the existing actions, so menu and button stay in step. Shortcut for
  Normalize: Ctrl+Shift+L (builder's call; must not clash with SPEC 8).
- **Button row**: a `QToolBar` holding Undo, Redo, and Normalize. On
  Windows and Linux it is set as the menu bar's top-right corner widget,
  so it shares the row with File..Help. On macOS (native menu bar) it is
  added as a slim window toolbar at the top instead. A new GUI module
  owns building it; `MainWindow` only wires it.
- **Wiring** (`MainWindow`): Normalize action -> ask the editor for its
  selection, run `TextNormalizer`, call the editor's replace method, put
  the text on the clipboard with `config.RICH_COPY_MARKER_FORMAT` (so
  `PreviewTab` does not rewrite it), show the status message. Enabled
  state of the three actions follows the editor's signals and whether a
  note is open.
- **Styling**: button-row rules in `app.qss` of `crt`, `dark`, and
  `light`. `themes/default/` is not edited.
- **SPEC.md**: new section for Normalize and the button row, rules
  table, shortcut added to section 8, module table updated.

## Left to the builder

- Exact status-message wording beyond the example above.
- Toolbar icons vs text labels (text labels are fine; no icon assets
  required).
- Whether the normalizer lives in one class or a class plus a small
  rules table, within the 200-line file limit.
