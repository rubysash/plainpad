# Images help page and Normalize polish — design

Date: 2026-12-01. Size: small change. Approved by the user as proposed.

## Intent

Users do not discover how images work (what Ctrl+V does with a
screenshot, a file, a browser picture, or a Word document). A Help page
should explain it. Separately, the final review of the Normalize work left
eight minor issues; the user asked for them fixed too.

## Goals

**Help > Images and Pasting** opens a scrollable, read-only page in the
app's theme. Its text is a markdown file, `plainpad/help/images.md`,
rendered with the app's `MarkdownRenderer` into a `QTextBrowser` dialog.
It explains, in user terms:

- How to paste: Ctrl+V for screenshots, files copied in Explorer or
  Finder, and a browser's "Copy image"; dragging files or web pictures
  in; Edit > Paste Formatted (Ctrl+Shift+V) for Word or web content
  with pictures.
- What is stored and where: an exact copy in `data/images/`, so GIFs
  stay animated; PNG, JPEG, GIF, WebP; 20 MB limit; the link the editor
  shows and the picture the View tab shows.
- Reusing a picture in several notes (copy the link), and File > Clean
  Up Unused Images.
- Copying pictures out: View tab right-click Copy image, Edit > Copy Note
  as Rich Text, and the Gmail limitation (pictures must be copied one at
  a time).

**Minor fixes:**

1. Removal absorbs every space around a removed run: `a  🎉  b` → `a b`.
2. A list item emptied by removal is dropped with its line, so
   `Tasks:\n- ✅\n- done` → `Tasks:\n- done` (never a bare `-`, which
   markdown reads as a heading underline).
3. If the cleaned selection is empty, the clipboard is left as it was;
   the status bar adds "; clipboard unchanged".
4. Menu text `Normali&ze Selection` (Z is free in the Edit menu).
5. Per-note document handling moves out of `editor_tab.py` into a
   `NoteDocuments` class in `plainpad/gui/note_documents.py`;
   `editor_tab.py` drops under 200 lines; its public API is unchanged.
6. `PARAGRAPH_SEPARATOR`, `LINE_ENDS`, `REMOVED_MARK` move to
   `config.py`.
7. CLAUDE.md's layer-1 list gains `text_normalize.py`; SPEC.md's size
   note is updated.
8. Line separators and vertical tab are counted as a new kind,
   "line breaks", not "odd spaces".

## Non-goals

No change to how images are pasted or stored. No help pages for other
topics. No images inside the help page.

## Approaches

- Help text as a markdown file rendered by the existing renderer
  (chosen): easy to edit, no new dependency, matches the app.
- Help text as a Python string in `config.py`: rejected, long prose in
  config is hard to edit.
- Opening a web page or README: rejected, needs a browser and goes
  stale.

## Left to the builder

Exact help wording (accurate to SPEC 4.3 and 4.4), dialog size constant.
