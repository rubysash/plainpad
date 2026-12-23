# Frontmatter, folder import, data folder, and more image formats — design

Date: 2026-12-18. Size: project (four parts, built in the order below).

## Intent

The user keeps notes in Plainpad and may later publish some with Hugo.
They also have folders of markdown elsewhere, most likely a Hugo
`content/` folder, sometimes on another drive, that they want to manage
in Plainpad. And they want to choose where Plainpad keeps its data.

Plainpad stays a notepad. It does not become a Hugo editor. Outside
markdown comes in by a one-way copy into Plainpad's own data folder. A
separate tool, built later, will handle Hugo itself. Frontmatter goes on
every note now so that any note can be dropped into a Hugo content folder
later with its dates and metadata intact.

## Goals

1. Every note carries Hugo-compatible YAML frontmatter. Plainpad keeps
   `lastmod` current. View, search, and export ignore the frontmatter.
2. **File > Import Markdown Folder...** copies a folder of `.md` files,
   with their images, into the data folder as ordinary notes.
3. **Settings > Data Folder...** moves the data folder somewhere else,
   or switches to another existing Plainpad data folder.
4. Images: every format Qt can read, SVG included, can be pasted,
   dropped, imported, viewed, and exported.

## Non-goals

- Browsing or editing an outside folder in place, or several data
  sources at once. The user considered and rejected this.
- Writing anything back to an imported folder. Import is one-way.
- Hugo export. It is planned for later. The image link rewriting below is
  built so that export can run it in reverse.
- `categories` in frontmatter. `index.json` stays the only record of
  which category a note is in (the user chose this; see Approaches).

## Anti-goals (failures even if it works)

- Any change to the folder being imported.
- Losing or damaging a note during the frontmatter backfill or a data
  folder move. The rule stands: the app never erases user notes or
  images.
- Frontmatter showing in View, PDF, Word, or rich copy.
- An autosave loop, or an undo step the user did not make, caused by
  `lastmod` being stamped.
- An unplugged drive making Plainpad look as if every note were gone.

## Approaches considered

**Outside folders**

- *Live sources* (the first idea): each outside folder becomes a top-level
  tree row and is read and written in place. Rejected by the user. It
  makes Plainpad a Hugo editor, with Hugo's image paths, TOML,
  `_index.md`, and page bundles to deal with.
- *One-way import into the data folder* (chosen). Plainpad manages only
  its own folder. Hugo-specific work goes into a separate tool later.

**Where a note's category lives**

- *A: `index.json` is the master, frontmatter has no categories*
  (chosen). Renaming a category touches no note files. A later Hugo
  export can add `categories` when it copies notes out.
- *B: frontmatter is the master and `index.json` goes away.* Each file
  describes itself, but renaming a category rewrites every note in it,
  empty categories cannot exist, and the category code is rewritten.
- *C: both, kept in sync.* Two records of one fact, with B's rename cost.

## Part 1: Frontmatter

### Format

YAML between `---` lines at the very top of the file:

```yaml
---
title: "Chili"
date: 2026-11-29T17:27:46-06:00
lastmod: 2026-12-18T09:14:03-06:00
draft: false
tags: []
---
```

- Dates are local time with the UTC offset (ISO 8601), which Hugo reads.
- `title` starts as the note's name. After that it is the user's to edit.
- One blank line follows the closing `---` in a new note.

### Rules

- **New note:** created with this block. The cursor starts on the line
  after it.
- **Save:** Plainpad sets `lastmod` to now in the text it writes.
  - The open editor's frontmatter line is updated too. The cursor and
    scroll position stay where they are.
  - The update makes no undo step of its own. It may join the user's
    last edit block.
  - It must not restart autosave.
- **Rename:** if `title` still equals the old name, it becomes the new
  name, in the file and in an open editor. A title the user changed is
  left alone.
- **Imported notes and hand-written blocks:** an existing YAML (`---`),
  TOML (`+++`), or JSON (`{ ... }`) block is kept in its own syntax.
  YAML and TOML are edited line by line (below); JSON is parsed and
  written back with its keys in their original order. Plainpad adds only the
  fields from the list above that are missing; an existing `date` or
  `lastmod` is kept, so a page's real history survives (builder check,
  settled by Claude). `lastmod` changes only when the note is next saved
  in Plainpad. Every
  other line is kept as written, including unknown keys, comments, and
  order. Edits are made line by line. The block is never parsed and
  written back out.
- **Backfill (one time, at startup):** every note without a frontmatter
  block gets one.
  - `date` comes from a timestamp name (`2026-11-29_172746`) when the
    name is one. Otherwise it comes from the file's creation time.
  - `lastmod` comes from the file's modification time.
  - Before a backfill writes anything, the notes it is about to change
    are copied to `data/trash/pre-frontmatter-<timestamp>/` as a backup
    (builder's choice of exact name). The backfill runs on every launch.
    A note that already has a block is never touched, so usually there
    is nothing to do. A `.md` file dropped into `notes/` by hand gets
    its block on the next launch.
- **Ignored by:** View, PDF and Word export, rich copy, and search.
  Stripping it in `MarkdownRenderer.body_html` covers View, both exports,
  and rich copy, since they all render through it. Search strips it
  separately. The Edit tab shows the block so the user can edit tags,
  `draft`, and `title`.

## Part 2: Images in more formats

### Accepted formats

Every format Qt reads is accepted. Each is recognized by its content, as
today:

| Format | Stored as | Shown by View directly |
| --- | --- | --- |
| PNG, JPEG (incl. JFIF), GIF, WebP | as today | yes |
| SVG | `.svg` | yes |
| BMP | `.bmp` | yes |
| ICO, CUR | `.ico`, `.cur` | yes |
| SVGZ (gzipped SVG) | `.svgz` | no |
| TIFF | `.tif` | no |
| TGA | `.tga` | no |
| PBM, PGM, PPM | `.pbm` / `.pgm` / `.ppm` | no |
| XBM, XPM | `.xbm` / `.xpm` | no |
| WBMP | `.wbmp` | no |
| ICNS | `.icns` | no |

- **Detection.** Each format is checked against content rules in
  `config.py`. SVG: optional BOM and whitespace, then `<?xml`, `<!--`,
  `<!DOCTYPE svg`, or `<svg`, with `<svg` within the first few KB. SVGZ:
  the gzip signature, then the inflated start must pass the SVG rule.
  XBM/XPM: their C-source headers. TGA and WBMP have no reliable
  signature. They are accepted only when the source is a file with that
  extension and no other rule matched (the builder may tighten this).
- **Storage** is unchanged: byte for byte, named by hash. Animated GIFs
  stay animated.
- **Shown by View directly: no.** For these, the View tab displays a PNG
  made from the stored file. It is made in the GUI layer with Qt when the
  page is built and is never saved over the original. The builder chooses
  the mechanism, such as rewriting those `src` attributes to `data:`
  PNGs before the page is set. The "Shown by View" column should be
  confirmed with a test against the installed QtWebEngine.
- **Word export** keeps its existing fallback: anything Word refuses is
  given to `png_copy`. A small SVG may be rasterized at a larger scale so
  it is not tiny (builder's call).
- **Rich copy** embeds a PNG copy for anything other than PNG, JPEG, and
  GIF, because mail programs block SVG and most other formats. Rich
  export is layer 1, so the converter is passed in as a callable, as
  Word export does it.
- **Paste and drop** accept every extension above from Explorer.
- **Copy Image** and **Clean up unused images** work for every format
  with no special cases.
- SVG scripts never run: the View tab runs no JavaScript, and `<img>`
  never runs scripts inside an SVG.

## Part 3: Import Markdown Folder

**File > Import Markdown Folder...** opens a small window with:

- the folder to import (required),
- **Site static folder** (optional). Plainpad fills this in by itself
  when the imported folder sits inside a Hugo site, by finding `static/`
  or `assets/` beside the site's `content/`,
- a **Download web images** checkbox (off by default),
- **Import** and **Cancel**.

### What gets imported

**Every** markdown file is imported and every imported note ends up with
frontmatter (the user's requirement). Nothing is dropped silently; the
only files not imported are ones already imported before (below).

- Every `*.md` and `*.markdown` file in the folder and its subfolders.
  Each is stored as `.md`. The source folder is only read.
- A page bundle's `index.md` and a section's `_index.md` are named after
  their folder (`posts/trip/index.md` becomes `trip`, `posts/_index.md`
  becomes `posts`). The chosen folder's own `_index.md` is named after
  the chosen folder.
- Names are made valid with the existing rules: forbidden characters are
  replaced, and a name already taken (case-insensitive) gets `-2`, `-3`.
- **Category:** a file directly in the chosen folder goes to
  Uncategorized. A file anywhere under a subfolder goes to a category
  named after the top-level subfolder (`posts/2024/x.md` goes to
  `posts`). An existing category with the same name (case-insensitive)
  is reused.
- **Frontmatter:** applied as in Part 1. A missing `date` comes from
  the source file's creation time and a missing `lastmod` from its
  modification time; values already in the block are kept.
- **Encoding:** a file is read as UTF-8 (with or without a BOM). If that
  fails it is read as Windows-1252, and if that fails too, as Latin-1,
  which accepts any bytes. The note is saved as UTF-8 and the summary
  lists every file that was converted.
- After the import, every imported note is checked to start with a
  frontmatter block. A test asserts it for every case above.

### Importing the same folder again

The user chose to skip notes already imported (option B of three: allow
duplicates, skip, or ask each time).

- `index.json` gains a record of imports: each imported note's source
  file, as a resolved absolute path compared with `casefold()`, mapped to
  the note's name. It is kept out of frontmatter so no local path can end
  up in a published Hugo page.
- An import skips any source file already in the record and lists it in
  the summary as "already imported". A file changed at its source since
  is skipped too: Plainpad never overwrites a note.
- Renaming a note updates its record. Deleting a note keeps its record,
  so a note the user deleted does not come back on the next import
  (Claude's call). The record also stops the same file coming in twice
  when overlapping folders are imported.
- The index version (`config.INDEX_VERSION`) goes up and an index
  without the record loads as having imported nothing.
### Images in imported notes

Every image reference found is resolved, stored with `ImageStore.add`,
and rewritten to `../images/<hash>.<ext>`:

| Where | Form |
| --- | --- |
| Markdown | `![alt](path "title")`, keeping alt and title |
| Reference-style | the `[id]: path` definition line |
| Raw HTML | `src` on `<img>` |
| Hugo shortcodes | `src="..."` inside `{{< ... >}}` / `{{% ... %}}`; the shortcode itself stays |
| Frontmatter | any value ending in an accepted image extension that resolves to a file, such as `image:`, `featured_image:`, `images:` list items, or `cover.image` |

Paths are resolved as follows:

- **Relative** paths resolve from the note's own folder. This covers
  page bundles.
- **Root-relative** paths (`/images/x.png`) resolve from the site static
  folder when one is set, otherwise they are not found.
- **`data:`** addresses are decoded.
- **`http(s):`** addresses are downloaded only when the checkbox is on.
  This uses the existing `ImageSourceReader`, its timeouts, and the size
  limit. Otherwise they are left alone.
- **Not found, unreadable, or not an accepted image:** the link is left
  unchanged and counted.

References inside fenced code blocks and inline code are never touched.
The same picture is stored once, whoever links to it, because file names
come from content hashes.

The rewriting lives in one layer 1 module that takes a function mapping
an old address to a new address (or None to leave it). A later Hugo
export will call it with the reverse mapping.

### Summary

When the import finishes, a window shows how many notes were imported
(by category), how many images were copied, how many were left unchanged
(listed by note and address), which files were already imported, and
which were converted from another encoding. A
long import shows progress and can be cancelled. Notes already copied
stay.

## Part 4: Settings > Data Folder...

A small window shows the current data folder, with these buttons:

- **Move...** Pick an empty or new folder. Plainpad saves all open
  edits, then copies `notes/`, `images/`, `trash/`, and `index.json`
  there. It checks every copied file's size and hash against the
  original, then switches to the new folder and restarts itself. The old
  folder is left in place, and the window says so with a **Show in
  Explorer** link. If the check fails, Plainpad stays on the old folder
  and names the first file that differed. Anything partly copied is
  left for the user to inspect.
- **Use Existing...** Pick a folder that already holds Plainpad data
  (`notes/` or `index.json`). Plainpad saves open edits, switches, and
  restarts. An empty folder is allowed after a confirmation ("Start an
  empty data folder here?").
- **Reset to Default** switches back to `config.DATA_DIR`, under the same
  rules as Use Existing.
- **Show in Explorer** opens the current data folder.

Details:

- The chosen folder is kept in QSettings (`storage/data_dir`, a constant
  in `config.py`). When it is unset, `config.DATA_DIR` is used.
  `app.py` reads it before building `Library`.
- **Missing folder at startup** (such as an unplugged drive): Plainpad
  does not create an empty data folder in its place. It asks: **Retry**,
  **Use Default Folder** (for this run only), or **Choose Folder...**.
  The test for "missing" is that the folder or its `notes/` folder does
  not exist.
- Restarting means starting the same interpreter with the same arguments
  as a new process, then quitting.

## Constraints (from CLAUDE.md)

- Three layers. Frontmatter handling, image detection, the import walk,
  link rewriting, and the copy-and-check of a move are layer 1 (no Qt),
  with pytest unit tests on `tmp_path`. The GUI reaches them only
  through `Library`.
- PNG conversion and the data folder window are GUI. The conversion
  reaches layer 1 as a callable.
- Every write goes through `atomic_file`. Constants go in `config.py`.
  Files stay under about 200 lines, and functions under about 30.
- Tests never touch the network (`FakeWeb`) or the real `data/` folder.
- README.md is updated with the user-visible changes.

## Left to the builder

- Module names and boundaries. Likely candidates: `frontmatter.py`,
  `image_formats.py`, `image_references.py`, `folder_import.py`,
  `data_folder.py`, and GUI `import_commands.py` and
  `data_folder_dialog.py`.
- How the View tab swaps in PNGs for formats it cannot show.
- Exactly how the `lastmod` editor update avoids an undo step and the
  autosave restart.
- Whether the import runs on a worker thread or in the GUI thread with a
  progress dialog that processes events.
- The exact backup folder name for the backfill.
