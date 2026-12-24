# Frontmatter, Folder Import, Data Folder, and Image Formats Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every note carries Hugo-ready YAML frontmatter; folders of
markdown can be imported (with their images) into the data folder; the
data folder can be moved or switched; every image format Qt reads is
accepted.

**Architecture:** New layer 1 modules hold all text and file logic
(`frontmatter.py`, `file_times.py`, `frontmatter_backfill.py`,
`image_formats.py`, `image_embedding.py`, `image_references.py`,
`image_import.py`, `import_record.py`, `folder_import.py`,
`data_folder.py`), reached by the GUI only through new `Library` methods.
New GUI command objects (`ImportCommands`, `DataFolderCommands`) follow
the existing `ExportCommands` pattern: MainWindow creates them and
connects their signals.

**Tech Stack:** Python 3.13, PyQt6 + PyQt6-WebEngine, python-markdown,
BeautifulSoup, python-docx, pytest + pytest-qt.

**Spec:** `docs/superpowers/specs/2026-12-18-frontmatter-import-data-folder-design.md`
(read it alongside this plan; it is the authority on behavior).

## Global Constraints

- Follow `CLAUDE.md`: three layers, no Qt in layer 1, GUI touches notes,
  categories and images only through `Library`; widgets do not call each
  other.
- PEP 8, 79 columns, type hints on every signature, docstrings on every
  module, class and public method; comments say why.
- Files under about 200 lines, functions under about 30. No `utils.py`
  or `_helper` names.
- Every constant (strings, keys, sizes, templates, extension sets) goes in
  `config.py`.
- Every file write goes through `atomic_file.write_text_atomically` /
  `write_bytes_atomically`. The app never erases notes or images.
- Images are stored byte for byte; conversions to PNG are copies made for
  display or export only.
- Tests: layer 1 and 2 on `tmp_path`, never the network (`FakeWeb`),
  never the real `data/`.
- Run `pytest` and `flake8 plainpad tests` clean before every commit.
- Commit to `main` (user preference); end each commit message with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- `plainpad/gui/main_window.py` is already 365 lines. Add only wiring
  there; put any new logic in the new command classes.

## Review Focus

1. **Typing through an autosave.** The `lastmod` stamp lands in the open
   editor while the user keeps typing. Expected: the cursor does not
   move, autosave is not restarted, and the document is not left
   modified. Test in Task 2.
2. **CRLF files.** Notes and imported files with `\r\n` line endings.
   Expected: frontmatter is detected, and inserted lines use `\r\n`.
   Test in Task 1.
3. **A note whose first line is `---` used as a horizontal rule, with no
   closing `---`.** Expected: it is not treated as frontmatter, and the
   backfill adds a block above it. Test in Task 1.
4. **Two page bundles with the same folder name** (`posts/trip/index.md`
   and `travel/trip/index.md`), plus a name that clashes in case only
   with an existing note. Expected: `trip`, `trip-2`, and a `-2` suffix
   on the clash. Test in Task 7.
5. **Data Folder > Move... to a folder inside the current data folder,
   or to the same folder.** Expected: refused with a message, and
   nothing is copied. Test in Task 9.

---

### Task 1: Frontmatter text functions

**Files:**
- Create: `plainpad/file_times.py`, `plainpad/frontmatter.py`
- Modify: `plainpad/config.py`
- Test: `tests/test_frontmatter.py`

**Interfaces:**
- Produces (`file_times.py`):
  - `local_now() -> datetime` (aware, local zone)
  - `created_time(path: Path) -> datetime` (`st_birthtime` when present, else `st_mtime`; aware)
  - `modified_time(path: Path) -> datetime`
  - `time_from_timestamp_name(name: str) -> datetime | None`: parses `config.TIMESTAMP_FORMAT` (17 characters) when the name is exactly that, or that plus `-<digits>`; aware local
- Produces (`frontmatter.py`):
  - `class FrontmatterKind(Enum)`: `YAML`, `TOML`, `JSON`
  - `find_block(text: str) -> tuple[FrontmatterKind, int] | None`: the kind, and the offset just past the closing delimiter's line ending
  - `has_frontmatter(text: str) -> bool`
  - `body_of(text: str) -> str`
  - `format_time(when: datetime) -> str`: naive input is made local with `.astimezone()`; then `isoformat(timespec="seconds")`
  - `new_block(title: str, date: datetime, lastmod: datetime) -> str`
  - `with_missing_fields(text: str, title: str, date: datetime, lastmod: datetime) -> str`
  - `with_lastmod(text: str, when: datetime) -> str`: replaces or adds `lastmod`; text with no block is returned unchanged
  - `field_value(text: str, key: str) -> str | None`: unquoted scalar
  - `with_title_renamed(text: str, old: str, new: str) -> str`: changes `title` only when its value equals `old`
  - `field_line(text: str, key: str) -> tuple[int, str] | None`: 0-based line index and the line without its ending; YAML and TOML only
- Config constants: `FRONTMATTER_YAML_DELIMITER = "---"`,
  `FRONTMATTER_TOML_DELIMITER = "+++"`, `FRONTMATTER_TITLE_KEY = "title"`,
  `FRONTMATTER_DATE_KEY = "date"`, `FRONTMATTER_LASTMOD_KEY = "lastmod"`,
  `FRONTMATTER_DRAFT_KEY = "draft"`, `FRONTMATTER_TAGS_KEY = "tags"`,
  `FRONTMATTER_FIELDS` (those five, in that order), `JSON_FRONTMATTER_INDENT = 2`.

Rules the tests pin:
- A YAML block is a first line `---`, after an optional BOM and with
  trailing spaces allowed, followed by a later line `---`. TOML is the
  same with `+++`. JSON is text starting with `{` where
  `json.JSONDecoder().raw_decode` succeeds and gives a dict.
- Missing fields go directly after the opening delimiter, in
  `FRONTMATTER_FIELDS` order. A missing `lastmod` goes in the same place.
- YAML values: `title: "<json.dumps(title, ensure_ascii=False)>"`,
  `date: <format_time>`, `draft: false`, `tags: []`. TOML uses
  `key = value` with the same literals; TOML datetimes are bare. JSON:
  parse the object, add the missing keys (title as a string, dates as
  strings, `draft` as `False`, `tags` as `[]`), and write it back with
  `JSON_FRONTMATTER_INDENT` and the original key order.
- A key counts as present only as a top-level line (`^key\s*:` with no
  indent in YAML, `^key\s*=` in TOML). All other lines are kept byte for
  byte.
- Inserted lines use `\r\n` when the block's first line ends with
  `\r\n`.

- [ ] **Step 1: Write the failing tests** in `tests/test_frontmatter.py`.
  Use `TZ = timezone(timedelta(hours=-6))`,
  `WHEN = datetime(2026, 11, 29, 17, 27, 46, tzinfo=TZ)` and
  `LATER = datetime(2026, 12, 18, 9, 14, 3, tzinfo=TZ)`.

```python
def test_new_block_is_hugo_yaml() -> None:
    assert new_block("Chili", WHEN, LATER) == (
        '---\ntitle: "Chili"\ndate: 2026-11-29T17:27:46-06:00\n'
        "lastmod: 2026-12-18T09:14:03-06:00\ndraft: false\ntags: []\n"
        "---\n\n"
    )

def test_body_of_strips_block() -> None:
    assert body_of(new_block("A", WHEN, WHEN) + "# Hi\n") == "\n# Hi\n"

def test_horizontal_rule_is_not_frontmatter() -> None:   # Review Focus 3
    text = "---\n\nJust a rule above.\n"
    assert not has_frontmatter(text)
    assert with_missing_fields(text, "n", WHEN, WHEN).endswith(text)

def test_crlf_block_is_found_and_kept_crlf() -> None:     # Review Focus 2
    text = '---\r\ntitle: "x"\r\n---\r\nbody\r\n'
    assert has_frontmatter(text)
    out = with_lastmod(text, LATER)
    assert "lastmod: 2026-12-18T09:14:03-06:00\r\n" in out
    assert "\n" not in out.replace("\r\n", "")

def test_missing_fields_keep_existing_lines_and_values() -> None:
    text = ("---\ntitle: Mine\n# a comment\nlastmod: 2020-01-01\n"
            "tags:\n  - a\ncustom: 1\n---\nbody\n")
    out = with_missing_fields(text, "ignored", WHEN, LATER)
    assert "title: Mine\n# a comment\nlastmod: 2020-01-01\n" in out
    assert "tags:\n  - a\ncustom: 1\n" in out
    assert "date: 2026-11-29T17:27:46-06:00\n" in out
    assert "draft: false\n" in out and out.count("tags") == 1

def test_toml_block_gets_toml_lines() -> None:
    text = '+++\ntitle = "T"\n[params]\nx = 1\n+++\nbody\n'
    out = with_missing_fields(text, "T", WHEN, WHEN)
    assert out.startswith('+++\ndate = 2026-11-29T17:27:46-06:00\n')
    assert "draft = false\n" in out and '[params]\nx = 1\n' in out

def test_json_block_gets_missing_keys_in_order() -> None:
    text = '{\n  "title": "J",\n  "z": 1\n}\nbody\n'
    out = with_missing_fields(text, "J", WHEN, WHEN)
    block = json.loads(out[: find_block(out)[1]])
    assert list(block)[:2] == ["title", "z"] and block["draft"] is False
    assert out.endswith("body\n")

def test_with_lastmod_replaces_existing() -> None:
    out = with_lastmod(new_block("A", WHEN, WHEN), LATER)
    assert out.count("lastmod:") == 1 and "09:14:03" in out

def test_with_lastmod_leaves_blockless_text() -> None:
    assert with_lastmod("plain\n", LATER) == "plain\n"

def test_title_renamed_only_when_unchanged() -> None:
    text = new_block("Old", WHEN, WHEN)
    assert field_value(with_title_renamed(text, "Old", "New"), "title") == "New"
    mine = text.replace('"Old"', '"Mine"')
    assert with_title_renamed(mine, "Old", "New") == mine

def test_field_line_reports_index() -> None:
    assert field_line(new_block("A", WHEN, LATER), "lastmod") == (
        3, "lastmod: 2026-12-18T09:14:03-06:00")

def test_timestamp_names_parse() -> None:
    assert time_from_timestamp_name("2026-11-29_172746-2").hour == 17
    assert time_from_timestamp_name("Chili") is None

def test_format_time_makes_naive_local() -> None:
    assert format_time(datetime(2026, 1, 2, 3, 4, 5))[:19] == "2026-01-02T03:04:05"
```

- [ ] **Step 2: Run** `pytest tests/test_frontmatter.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** `file_times.py` and `frontmatter.py` as specified above. Work line by line on the block; never parse YAML or TOML into objects.
- [ ] **Step 4: Run** `pytest tests/test_frontmatter.py -v`. Expected: PASS. Then run `flake8 plainpad tests`.
- [ ] **Step 5: Commit** with message `Add frontmatter text functions`.

---

### Task 2: Frontmatter in the app

**Files:**
- Create: `plainpad/frontmatter_backfill.py`, `plainpad/gui/frontmatter_sync.py`
- Modify: `plainpad/library.py`, `plainpad/render.py`, `plainpad/search.py`,
  `plainpad/gui/editor_tab.py`, `plainpad/gui/main_window.py`,
  `plainpad/gui/tree_commands.py`, `plainpad/config.py`
- Test: `tests/test_library.py`, `tests/test_frontmatter_backfill.py`, `tests/test_gui_frontmatter.py`

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - `add_missing_frontmatter(notes: NoteStore, backup_root: Path, now: datetime) -> int`: returns how many notes were changed
  - `Library.__init__(data_dir: Path, sources: ImageSourceReader | None = None, clock: Callable[[], datetime] = local_now)`
  - `Library.save_note(name: str, text: str) -> str`: returns the text actually written
  - `Library.rename_note(old_name: str, new_name: str) -> bool`: True if `title` was rewritten in the file
  - `EditorTab.sync_frontmatter(name: str, saved_text: str, keys: tuple[str, ...]) -> None`
  - `EditorTab.move_cursor_to_end() -> None`
  - `copy_frontmatter_lines(document: QTextDocument, saved_text: str, keys: tuple[str, ...]) -> None` (in `gui/frontmatter_sync.py`)
- Config: `BACKFILL_BACKUP_TEMPLATE = "pre-frontmatter-{stamp}"`, created inside `data/trash/`; `{stamp}` is `crud.timestamp_name(now)`.

Behavior:
- **Backfill.** `Library.__init__` calls `add_missing_frontmatter(notes, trash_dir, clock())` before `reconcile`.
  - It skips notes that can't be read as UTF-8, and notes that already have a block.
  - Before writing anything, it copies the original bytes of each note it will change into the backup folder.
  - For each changed note, `date` is `time_from_timestamp_name(name)` if that gives a time, otherwise `created_time`. `lastmod` is `modified_time`. `title` is the note's name.
- **New notes.** `create_note` writes `new_block(name, now, now)`. MainWindow's `open_new_note` calls `editor.move_cursor_to_end()`.
- **Save.** `save_note` writes `with_lastmod(text, clock())` and returns it. `MainWindow.save_note` passes the result to `editor.sync_frontmatter(name, written, (FRONTMATTER_LASTMOD_KEY,))`.
- **Rename.** `rename_note` re-reads the renamed note and writes `with_title_renamed(...)` when that changes the text. When it returns True, `TreeCommands.apply_note_rename` calls `editor.sync_frontmatter(new, library.read_note(new), (FRONTMATTER_TITLE_KEY,))` after `note_was_renamed`.
- **Editor sync.** `copy_frontmatter_lines` finds each key's line with `field_line` in `saved_text` and in the document's text. When both exist and differ, it replaces the document line using a `QTextCursor` with `joinPreviousEditBlock()` and `endEditBlock()`.
  - Before the edit it records `isModified()`, and afterwards restores it.
  - `EditorTab` sets a guard flag around the call, so `on_text_changed` does not restart autosave.
  - If the document has no undo history, the change becomes an undo step of its own. This only happens when renaming before any edit, and the plan accepts it.
- **Render and search.** `MarkdownRenderer.body_html` converts `body_of(markdown_text)`. `find_matching_notes` matches against `body_of(text)`.

- [ ] **Step 1: Write the failing layer 1 tests**:

```python
# tests/test_frontmatter_backfill.py
def test_backfill_adds_block_and_backs_up(tmp_path): ...
    # notes/2026-11-29_172746.md = "body\n", notes/Chili.md = "x\n",
    # notes/Done.md = new_block(...)+"y\n"
    # assert add_missing_frontmatter(store, tmp_path/"trash", LATER) == 2
    # Chili.md starts with '---\ntitle: "Chili"\n'; timestamp note's date
    #   line is "date: 2026-11-29T17:27:46" + local offset
    # backup folder holds byte-identical Chili.md and 2026-11-29_172746.md,
    #   and not Done.md
def test_backfill_second_run_changes_nothing(tmp_path): ...  # returns 0, no new backup folder
def test_backfill_skips_undecodable_note(tmp_path): ...       # b"\xff\xfe" file left byte-identical

# tests/test_library.py (clock=lambda: LATER)
def test_new_note_has_frontmatter(library): ...   # read_note(name) == new_block(name, LATER, LATER)
def test_save_stamps_lastmod_and_returns_text(library): ...
def test_rename_updates_untouched_title(library): ...   # returns True; field_value(...) == new name
def test_rename_keeps_custom_title(library): ...         # returns False
def test_view_and_search_ignore_frontmatter(library): ...
    # library.search("draft") == set(); "title" not in MarkdownRenderer().body_html(text)
```

- [ ] **Step 2: Write the failing GUI tests** in `tests/test_gui_frontmatter.py`, using the `window` fixture:

```python
def test_autosave_updates_lastmod_without_moving_cursor(window, qtbot):  # Review Focus 1
    # create a note, type "abc" at the end, record textCursor().position()
    # wait until the saved file contains "abc"
    # assert the editor's lastmod line equals the file's lastmod line
    # assert the cursor position is unchanged,
    #   editor.document().isModified() is False,
    #   and editor.has_unsaved_changes() is False after one more autosave interval
def test_new_note_cursor_after_frontmatter(window): ...  # cursor at document end
def test_rename_syncs_title_in_open_editor(window): ...
```

- [ ] **Step 3: Run** `pytest tests/test_frontmatter_backfill.py tests/test_library.py tests/test_gui_frontmatter.py -v`. Expected: the new tests FAIL.
- [ ] **Step 4: Implement** the behavior above. Fix the existing tests that expected empty new notes or a `None` result from `rename_note`/`save_note`, by comparing against `body_of` or the new return values.
- [ ] **Step 5: Run** `pytest` and `flake8 plainpad tests`. Expected: all PASS.
- [ ] **Step 6: Commit** with message `Give every note Hugo frontmatter and keep lastmod current`.

---

### Task 3: Every image format Qt reads

**Files:**
- Create: `plainpad/image_formats.py`
- Modify: `plainpad/images.py`, `plainpad/library.py`, `plainpad/config.py`,
  `plainpad/gui/clipboard_commands.py`, `plainpad/help/images.md`
- Test: `tests/test_image_formats.py`, `tests/test_images.py`, `tests/image_samples.py`

**Interfaces:**
- Produces:
  - `image_extension(data: bytes, file_suffix: str = "") -> str` in `image_formats.py`. It raises `ImageFormatError`, which moves there; `images.py` re-imports both names so existing imports keep working
  - `ImageStore.add(data: bytes, file_suffix: str = "") -> str`
  - `Library.add_image(data: bytes, file_suffix: str = "") -> str`
  - `Library.add_image_from(address)` passes the address path's suffix for `file:` addresses
- Config:
  - `IMAGE_SIGNATURES` gains `(0, b"BM", ".bmp")` (only when the DIB header size `int.from_bytes(data[14:18], "little")` is in `BMP_HEADER_SIZES = {12, 40, 52, 56, 108, 124}`), plus:
    - `(0, b"II*\x00", ".tif")` and `(0, b"MM\x00*", ".tif")`
    - `(0, b"icns", ".icns")`
  - `ICON_MAGIC = {b"\x00\x00\x01\x00": ".ico", b"\x00\x00\x02\x00": ".cur"}`. These match only when the image count `int.from_bytes(data[4:6], "little")` is at least 1 and `len(data) >= 6 + 16 * count`. Most uncompressed TGA files also begin `00 00 02 00`, but with a count of 0.
  - `PNM_MAGIC = {b"P1": ".pbm", b"P4": ".pbm", b"P2": ".pgm", b"P5": ".pgm", b"P3": ".ppm", b"P6": ".ppm"}`. Whitespace must follow the magic.
  - `XPM_HEADER = b"/* XPM */"`. XBM matches when `b"#define"` and `b"_width"` both appear in the first `XBM_SNIFF_BYTES = 256`.
  - `SVG_SNIFF_BYTES = 4096`. `SVG_STARTS = (b"<?xml", b"<!--", b"<!DOCTYPE svg", b"<svg")` is checked after stripping a UTF-8 BOM and whitespace, and `b"<svg"` must also appear within `SVG_SNIFF_BYTES`.
  - `GZIP_MAGIC = b"\x1f\x8b"`. SVGZ matches when the first `SVG_SNIFF_BYTES` inflated with `zlib.decompressobj(31)` pass the SVG rule.
  - `SUFFIX_ONLY_FORMATS`:
    - `.tga` when `len >= 18` and `data[2] in {1, 2, 3, 9, 10, 11}`
    - `.wbmp` when `len >= 4` and `data[0] == 0 == data[1]`
  - `IMAGE_MIME_TYPES` gets an entry for every stored extension: `.svg`/`.svgz` → `image/svg+xml`, `.bmp` → `image/bmp`, `.ico`/`.cur` → `image/x-icon`, `.tif` → `image/tiff`, and so on.
  - `IMAGE_FILE_EXTENSIONS` holds every extension above plus `.jpeg`, `.jfif` and `.tiff`.
  - `BROWSER_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".cur"})`
  - `MAIL_SAFE_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".gif"})`
- Check order: `IMAGE_SIGNATURES`, then ICON, PNM, XPM, XBM, SVG, SVGZ, and the suffix-only rules last.
- The error message becomes `"Not an image format Plainpad accepts."`

- [ ] **Step 1: Add samples to `tests/image_samples.py`:**
  - `SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="red"/></svg>'`
  - `SVG_XML` (the same with an `<?xml ...?>` line and a BOM)
  - `SVGZ = gzip.compress(SVG)`
  - `BMP`: 26 bytes, `b"BM" + 12 zero bytes + (40).to_bytes(4, "little") + 8 zero bytes`
  - `ICO = b"\x00\x00\x01\x00\x01\x00" + bytes(16)` and `CUR` (the same with `\x02` as the third byte)
  - `TIFF_LE`, `TIFF_BE`, `ICNS`, `PPM = b"P6\n1 1\n255\n\x00\x00\x00"`, `XPM`, `XBM`
  - `TGA = bytes([0, 0, 2]) + bytes(15)`, `WBMP = bytes([0, 0, 1, 1, 0])`
- [ ] **Step 2: Write the failing tests:**

```python
@pytest.mark.parametrize(("data", "suffix", "extension"), [
    (SVG, "", ".svg"), (SVG_XML, "", ".svg"), (SVGZ, "", ".svgz"),
    (BMP, "", ".bmp"), (ICO, "", ".ico"), (CUR, "", ".cur"),
    (TIFF_LE, "", ".tif"), (TIFF_BE, "", ".tif"), (ICNS, "", ".icns"),
    (PPM, "", ".ppm"), (XPM, "", ".xpm"), (XBM, "", ".xbm"),
    (TGA, ".TGA", ".tga"), (WBMP, ".wbmp", ".wbmp"), (PNG, ".tga", ".png"),
])
def test_format_comes_from_content(data, suffix, extension): ...
def test_tga_without_suffix_is_refused(): ...      # ImageFormatError, not .cur
def test_text_starting_bm_is_not_bmp(): ...        # b"BMW owners\n" * 3 refused
def test_html_is_not_svg(): ...                    # b"<html><body>svg</body></html>" refused
def test_svg_stored_byte_for_byte(store): ...      # name ends .svg; read() == SVG
def test_library_add_image_from_file_uses_suffix(tmp_path): ...  # file.tga via file: URI → .tga
```

- [ ] **Step 3: Run** `pytest tests/test_image_formats.py tests/test_images.py -v`. Expected: the new tests FAIL.
- [ ] **Step 4: Implement** the changes. In `ClipboardCommands.insert_images`, pass `path.suffix` to `library.add_image`. Update `plainpad/help/images.md`: list the accepted formats and say that View, Word and rich copy show some of them through a PNG copy.
- [ ] **Step 5: Run** `pytest` and `flake8 plainpad tests`. Expected: PASS.
- [ ] **Step 6: Commit** with message `Accept every image format Qt reads, SVG included`.

---

### Task 4: PNG copies for View, rich copy and Word

**Files:**
- Create: `plainpad/image_embedding.py`, `plainpad/gui/png_copies.py`
- Modify: `plainpad/rich_export.py`, `plainpad/library.py`,
  `plainpad/gui/export_commands.py`, `plainpad/gui/clipboard_commands.py`,
  `plainpad/gui/preview_tab.py`, `plainpad/gui/tab_area.py`, `plainpad/gui/main_window.py`
- Test: `tests/test_image_embedding.py`, `tests/test_gui_images.py`, `tests/test_gui_export.py`

**Interfaces:**
- Consumes: Task 3's `BROWSER_IMAGE_EXTENSIONS`, `MAIL_SAFE_IMAGE_EXTENSIONS` and `IMAGE_MIME_TYPES`.
- Produces:
  - `PngCopy = Callable[[bytes], bytes | None]`, defined in `image_embedding.py`
  - `class ImageEmbedder` in `image_embedding.py`:
    - `__init__(self, images: ImageStore)`
    - `stored_name(self, address: str) -> str | None`: moved from `RichTextExporter`, which now uses this one
    - `embed_for_mail(self, soup: BeautifulSoup, png_copy: PngCopy) -> None`: stored images in `MAIL_SAFE_IMAGE_EXTENSIONS` become `data:` addresses of their own bytes. Other stored images become `data:image/png` addresses of `png_copy(bytes)`, and are left unchanged if that returns None
    - `inline_for_view(self, page_html: str, png_copy: PngCopy) -> str`: only stored images whose extension is not in `BROWSER_IMAGE_EXTENSIONS` become `data:image/png`. The page is returned unchanged when it holds no such image
  - `png_copy(data: bytes) -> bytes | None` in `gui/png_copies.py`: the body moves from `ExportCommands.png_copy`, which is removed
  - Library changes:
    - `Library.rich_html_of_note(markdown_text: str, png_copy: PngCopy) -> str`
    - `Library.rich_html_of_selection(copied_html: str, png_copy: PngCopy) -> str`
    - new `Library.view_page(page_html: str, png_copy: PngCopy) -> str`
  - `PreviewTab.__init__(renderer, notes_folder, prepare_page: Callable[[str], str], parent=None)`: `show_markdown` passes the rendered HTML through `prepare_page` before `setHtml`
  - `TabArea` takes and passes on `prepare_page`. MainWindow passes `lambda page: self._library.view_page(page, png_copy)`

- [ ] **Step 1: Write the failing tests:**

```python
# tests/test_image_embedding.py, with fake = lambda data: b"PNGCOPY"
def test_view_inlines_only_unshowable(tmp_path): ...
    # store TIFF_LE and SVG; page with <img src="../images/<tif>"> and the svg
    # inline_for_view: tif src == "data:image/png;base64," + b64("PNGCOPY"); svg src unchanged
def test_view_page_without_such_images_is_identical(tmp_path): ...
def test_mail_embeds_png_copy_for_svg_and_original_for_gif(tmp_path): ...
def test_mail_leaves_src_when_conversion_fails(tmp_path): ...  # png_copy returns None

# tests/test_gui_images.py
def test_png_copy_converts_svg_and_tiff(qtbot): ...
    # png_copy(SVG) starts with PNG signature; a QImage-made TIFF → PNG
# tests/test_gui_export.py
def test_word_export_places_svg_picture(window, tmp_path): ...
    # note linking a stored SVG → the docx zip has a word/media/ entry
```

- [ ] **Step 2: Run** the new tests. Expected: FAIL.
- [ ] **Step 3: Implement** the changes. Update the existing callers and tests of `rich_html_of_*` and `ExportCommands.png_copy`.
- [ ] **Step 4: Run** `pytest` and `flake8 plainpad tests`. Expected: PASS.
- [ ] **Step 5: Commit** with message `Show and export images browsers and mail cannot read as PNG copies`.

---

### Task 5: Image reference rewriting

**Files:**
- Create: `plainpad/image_references.py`
- Modify: `plainpad/config.py`
- Test: `tests/test_image_references.py`

**Interfaces:**
- Consumes: `frontmatter.find_block`, and `IMAGE_FILE_EXTENSIONS` (Task 3).
- Produces: `rewrite_image_addresses(text: str, replace: Callable[[str], str | None]) -> str`. It calls `replace` once for each address found. A None result leaves that address exactly as written. Everything except the addresses is kept byte for byte. A later Hugo export reuses this function with the reverse mapping.

What it finds:
- In the body, outside fenced code (``` or ~~~ fences) and outside inline code spans:
  - `![alt](addr "title")`, also with `<addr>` angle brackets
  - `[id]: addr` definition lines that an `![...][id]` or `![id]` refers to (case-insensitive id)
  - `src="addr"` / `src='addr'` on `<img ...>`
  - `src="addr"` inside `{{< ... >}}` and `{{% ... %}}`
- In the frontmatter block: any scalar value, quoted or bare (including `- item` list entries and nested keys), whose text ends in an `IMAGE_FILE_EXTENSIONS` extension (case-insensitive).

- [ ] **Step 1: Write the failing tests.** Use `swap = lambda a: "NEW/" + a if a.endswith((".png", ".svg")) else None`:

```python
def test_markdown_image_keeps_alt_and_title(): ...
    # '![A cat](cat.png "Kitty")' -> '![A cat](NEW/cat.png "Kitty")'
def test_angle_bracket_address(): ...
def test_reference_definition_used_by_image(): ...
    # "![x][pic]\n\n[pic]: a.png\n[other]: b.png\n" -> only a.png rewritten
def test_img_tag_and_shortcode(): ...
    # '<img src="a.svg" alt="">' and '{{< figure src="b.png" caption="c" >}}'
def test_code_is_never_touched(): ...
    # "```\n![](a.png)\n```\nand `![](b.png)`\n" unchanged
def test_frontmatter_values(): ...
    # 'image: x.png\nimages:\n  - "y.png"\ncover:\n  image: z.png\ntitle: a.png-ish\n'
    # -> x, y, z rewritten; title untouched
def test_none_leaves_original(): ...        # replace=lambda a: None -> identical text
def test_each_address_offered_once_per_occurrence(): ...  # recorded calls list
```

- [ ] **Step 2: Run** `pytest tests/test_image_references.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Split the body into code and non-code segments first, then apply the regexes (stored in `config.py`) to the non-code segments only.
- [ ] **Step 4: Run** the tests and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Add image reference rewriting for imports`.

---

### Task 6: Import record, named notes, category lookup

**Files:**
- Create: `plainpad/import_record.py`
- Modify: `plainpad/categories.py`, `plainpad/crud.py`, `plainpad/library.py`, `plainpad/config.py`
- Test: `tests/test_import_record.py`, `tests/test_categories.py`, `tests/test_crud.py`

**Interfaces:**
- Produces:
  - `safe_note_name(raw: str) -> str` in `crud.py`:
    - forbidden and control characters become `IMPORT_NAME_FILLER = "_"`
    - surrounding whitespace is stripped
    - a reserved Windows name gets the filler appended
    - an empty result becomes `IMPORT_EMPTY_NAME = "untitled"`
  - `NoteStore.add(base_name: str, text: str) -> str`: writes the note under `first_unused_name(safe_note_name(base_name), self.exists)` and returns that name
  - `class ImportRecord` in `import_record.py`:
    - `from_json(data: object) -> ImportRecord`, a classmethod that treats anything not a dict of strings as empty
    - `to_json() -> dict[str, str]`
    - `note_for(source: Path) -> str | None`
    - `add(source: Path, note_name: str) -> None`
    - `rename_note(old: str, new: str) -> None`
    - Keys are `str(source.resolve()).casefold()`.
  - `CategoryIndex` changes:
    - `imported_note(source: Path) -> str | None`
    - `record_import(source: Path, note_name: str) -> None`, which saves
    - `find_or_add(name: str) -> Category`: case-insensitive match against user categories and Uncategorized; otherwise `add`
    - `rename_note` also renames the record entry; `forget_note` leaves the record alone
    - `index.json` gains an `"imports"` key; a missing key loads as empty
  - Config: `INDEX_VERSION = 2`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_safe_note_name_cases(): ...  # 'a/b:c' -> 'a_b_c'; 'CON' -> 'CON_'; '  ' -> 'untitled'
def test_add_appends_suffix_on_case_clash(tmp_path): ...  # existing "Trip"; add("trip", ...) -> "trip-2"
def test_record_round_trip_and_case_insensitive_paths(tmp_path): ...
def test_version_1_index_loads_with_empty_record(tmp_path): ...
def test_rename_moves_record_and_delete_keeps_it(tmp_path): ...
def test_find_or_add_reuses_case_insensitively(tmp_path): ...  # "posts" vs existing "Posts"; "uncategorized" -> UNCATEGORIZED_ID
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.** If `categories.py` grows past about 200 lines, move its JSON load and save into a named class in the same change.
- [ ] **Step 4: Run** `pytest` and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Record imported notes in index.json`.

---

### Task 7: Folder importer

**Files:**
- Create: `plainpad/image_import.py`, `plainpad/folder_import.py`
- Modify: `plainpad/models.py`, `plainpad/library.py`, `plainpad/config.py`
- Test: `tests/test_folder_import.py`, `tests/test_image_import.py`

**Interfaces:**
- Consumes: Tasks 1, 3, 5 and 6.
- Produces (`models.py`):
  - `ImportOptions(folder: Path, static_folder: Path | None, download_web_images: bool)`, frozen
  - `ImportReport`, a dataclass with these fields:
    - `imported: dict[str, list[str]]`: category display name to note names
    - `images_copied: int`
    - `images_left: list[tuple[str, str]]`: note name and address
    - `already_imported: list[Path]`
    - `converted: list[Path]`
    - `without_frontmatter: list[str]`
    - `cancelled: bool`
- Produces (`image_import.py`):
  - `ImportedImages.__init__(self, images: ImageStore, sources: ImageSourceReader, static_folder: Path | None, download_web: bool)`
  - `ImportedImages.address_for(self, address: str, note_folder: Path) -> str | None`: returns `image_links.image_address_for(name)` or None
  - property `copied: set[str]`
  - Resolution order:
    1. `data:` goes through `sources.read`.
    2. `http(s):` goes through `sources.read` only when `download_web` is on.
    3. A path starting with `/` resolves under `static_folder`.
    4. Any other path is percent-decoded with its `?query` and `#fragment` dropped, then tried under `note_folder`, then under `static_folder`.
  - Local files are read with `sources.read(path.as_uri())`, so the size cap applies, and stored with `images.add(data, path.suffix)`.
  - `ImageSourceError`, `ImageFormatError` and `OSError` give None.
  - Results are cached per resolved key.
- Produces (`folder_import.py`):
  - `ImportSource(path: Path, name: str, category: str | None)`, frozen
  - `find_static_folder(folder: Path) -> Path | None`: the nearest ancestor-or-self named `content` (case-insensitive); its parent's `static/` if that exists, else `assets/`, else None
  - `import_sources(folder: Path) -> list[ImportSource]`:
    - covers `*.md` and `*.markdown` at any depth (suffix compared case-insensitively), sorted by relative path casefold
    - `index.md` and `_index.md` take their parent folder's name, or `folder.name` at the top
    - `category` is the first path part below `folder`, or None
  - `read_source_text(path: Path) -> tuple[str, bool]`: tries `utf-8-sig`, then `cp1252`, then `latin-1`; the bool is True when not UTF-8
  - `FolderImporter.__init__(self, notes: NoteStore, index: CategoryIndex, images: ImageStore, sources: ImageSourceReader)`
  - `FolderImporter.run(self, options: ImportOptions, progress: Callable[[int, int], bool]) -> ImportReport`. `progress(done, total)` is called before each file and once at the end; a False return cancels.
  - `Library.import_folder(options: ImportOptions, progress: Callable[[int, int], bool]) -> ImportReport`
  - `Library.static_folder_for(folder: Path) -> Path | None`

`run`, per file:
1. Skip the file if `index.imported_note(path)` is set; list it in `already_imported`.
2. Read it and note whether it was converted.
3. Rewrite image addresses through `address_for(address, path.parent)`, collecting the addresses left unchanged.
4. Apply `with_missing_fields(text, source.name, created_time(path), modified_time(path))`.
5. Store it with `notes.add(source.name, text)`.
6. Assign it to the `find_or_add(category)` id when there is a category.
7. Call `record_import`.
8. Re-read the note and add it to `without_frontmatter` if it has no frontmatter.

- [ ] **Step 1: Write the failing tests.** Build a fake site under `tmp_path`: `site/content/{about.md, _index.md, posts/a.md, posts/trip/index.md, posts/trip/pic.png, travel/trip/index.md, posts/2024/deep.markdown, posts/latin.md (cp1252 bytes "caf\xe9"), posts/json.md (JSON block)}` and `site/static/img/logo.svg`.

```python
def test_find_static_folder(tmp_path): ...  # content/posts -> site/static
def test_sources_names_and_categories(tmp_path): ...
    # about→None, content(_index)→None, a→posts, trip→posts, trip→travel, deep→posts
def test_import_everything_with_frontmatter(tmp_path): ...
    # every imported note has_frontmatter; without_frontmatter == []
    # names include "trip" and "trip-2" (Review Focus 4); deep imported as .md
    # existing note "ABOUT" in the library before import -> import gives "about-2"
def test_existing_dates_kept(tmp_path): ...  # source "lastmod: 2020-01-01" survives
def test_images_rewritten_and_missing_reported(tmp_path): ...
    # trip/index.md "![](pic.png)" and "![](/img/logo.svg)" -> ../images/<hash>
    # "![](nope.png)" left, listed in images_left; images_copied == 2
def test_web_images_only_when_asked(tmp_path): ...  # FakeWeb; requested empty when off
def test_latin_file_converted_and_listed(tmp_path): ...  # text contains "café"; in converted
def test_second_import_skips_everything(tmp_path): ...    # all in already_imported; no new notes
def test_deleted_note_not_reimported(tmp_path): ...
def test_source_folder_unchanged(tmp_path): ...  # bytes and mtimes of every source file identical
def test_cancel_stops_and_keeps_done(tmp_path): ...  # progress returns False at 2 -> 2 notes, cancelled
```

- [ ] **Step 2: Run** `pytest tests/test_folder_import.py tests/test_image_import.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the modules and the Library methods.
- [ ] **Step 4: Run** `pytest` and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Import folders of markdown into the data folder`.

---

### Task 8: Import window, progress and summary

**Files:**
- Create: `plainpad/gui/import_dialog.py`, `plainpad/gui/import_commands.py`, `plainpad/gui/import_summary.py`
- Modify: `plainpad/gui/actions.py`, `plainpad/gui/main_window.py`, `plainpad/config.py`
- Test: `tests/test_gui_import.py`

**Interfaces:**
- Consumes: `Library.import_folder` and `Library.static_folder_for` (Task 7).
- Produces:
  - `Actions.import_folder` with text `"&Import Markdown Folder..."`, placed in the File menu after New Category
  - `ImportDialog(parent: QWidget, find_static: Callable[[Path], Path | None])`:
    - a folder field with Browse
    - a "Site static folder" field with Browse, filled by `find_static` when a folder is chosen
    - a "Download web images" checkbox, off by default
    - Import (disabled until a folder is set) and Cancel buttons
    - `options() -> ImportOptions`
  - `summary_text(report: ImportReport) -> str` in `import_summary.py`, using exactly these lines, and leaving out any section whose list is empty:

```
Imported {n} note(s).
  {category}: {name}, {name}
Images copied: {k}
Image links left unchanged: {m}
  {note}: {address}
Already imported, skipped: {s}
  {path}
Read as Windows-1252 or Latin-1 and saved as UTF-8: {c}
  {path}
Imported without frontmatter: {w}
  {note}
Import cancelled before the end.
```

  - `ImportSummaryDialog(parent: QWidget, report: ImportReport)`: a read-only text box showing `summary_text`
  - `ImportCommands(library: Library, editor: EditorTab, window: QWidget)`, with signals `tree_changed` and `status_message(str)`, and slot `run() -> None`
  - `run` steps:
    1. Call `editor.flush()`.
    2. Show the dialog.
    3. Import with a modal `QProgressDialog` labeled "Importing...". Its callback sets the value, calls `processEvents`, and returns `not wasCanceled()`.
    4. Show the summary.
    5. Emit `tree_changed`, and `status_message(f"Imported {n} note(s)")`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_summary_text_sections(): ...          # pinned lines for a filled report; empty sections absent
def test_import_menu_item_exists(window): ...   # File menu has "Import Markdown Folder..."
def test_run_imports_and_refreshes_tree(window, tmp_path, monkeypatch): ...
    # monkeypatch ImportDialog.exec -> Accepted and options() -> ImportOptions(folder, None, False);
    # monkeypatch ImportSummaryDialog.exec; after run the tree lists the new category and note
```

- [ ] **Step 2: Run** `pytest tests/test_gui_import.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the GUI. Wire it in MainWindow: create `ImportCommands`, connect `actions.import_folder.triggered` to `run`, connect `tree_changed` to `refresh_tree`, and connect `status_message` to the status bar.
- [ ] **Step 4: Run** `pytest` and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Add File > Import Markdown Folder`.

---

### Task 9: Data folder storage, copy and startup

**Files:**
- Create: `plainpad/data_folder.py`, `plainpad/gui/data_folder_prompt.py`
- Modify: `plainpad/library.py`, `plainpad/gui/session.py`, `plainpad/app.py`, `plainpad/config.py`
- Test: `tests/test_data_folder.py`, `tests/test_gui_data_folder.py`

**Interfaces:**
- Produces (`data_folder.py`):
  - `class DataFolderError(Exception)`
  - `holds_plainpad_data(folder: Path) -> bool`: `notes/` exists as a folder or `index.json` as a file
  - `is_empty_folder(folder: Path) -> bool`: True when the folder is missing or has no entries
  - `is_missing(folder: Path) -> bool`: the folder or its `notes/` does not exist
  - `copy_data_folder(source: Path, target: Path) -> None`:
    - raises `DataFolderError` when `target` equals `source` or is inside it, or when `target` is not empty
    - copies every file under `DATA_FOLDER_PARTS` (`notes`, `images`, `trash`, `index.json`) with `write_bytes_atomically`
    - then compares each copy's size and SHA-256 with the original, and raises `DataFolderError` naming the first relative path that differs
- Produces elsewhere:
  - `Library.data_folder() -> Path`
  - `Library.copy_data_to(target: Path) -> None`
  - `SessionMemory.data_folder() -> Path | None` and `SessionMemory.save_data_folder(path: Path | None) -> None`, where None removes the key. Config: `SETTINGS_DATA_DIR_KEY = "storage/data_dir"`.
  - `StartupChoice(Enum)`: `RETRY`, `USE_DEFAULT`, `CHOOSE`, `QUIT`
  - `resolve_data_folder(saved: Path | None, ask: Callable[[Path], StartupChoice], pick: Callable[[], Path | None], remember: Callable[[Path], None]) -> Path | None`:
    - with no saved folder, returns `DATA_DIR` and never asks
    - returns `saved` when `not is_missing(saved)`
    - otherwise loops over `ask(saved)`:
      - `RETRY` checks again
      - `USE_DEFAULT` returns `DATA_DIR` without remembering it
      - `CHOOSE` takes a picked folder that holds data or is empty, remembers it and returns it
      - `QUIT` returns None
  - `ask_about_missing_folder(path: Path) -> StartupChoice` (a QMessageBox with the four buttons) and `pick_data_folder() -> Path | None` (`QFileDialog.getExistingDirectory`)
  - `app.main`: after the names are set, calls `resolve_data_folder(SessionMemory().data_folder(), ask_about_missing_folder, pick_data_folder, ...)`, returns 0 on None, and builds `Library` with the result.

- [ ] **Step 1: Write the failing tests:**

```python
def test_copy_is_exact_and_verified(tmp_path): ...  # notes, images (binary), trash, index.json
def test_copy_refuses_inside_or_same(tmp_path): ...  # Review Focus 5; target untouched/not created
def test_copy_refuses_nonempty_target(tmp_path): ...
def test_copy_reports_first_difference(tmp_path, monkeypatch): ...  # corrupt write -> error names file
def test_resolve_no_saved_uses_default(): ...        # ask never called
def test_resolve_missing_then_retry_then_present(tmp_path): ...
def test_resolve_use_default_not_remembered(tmp_path): ...
def test_resolve_choose_remembers(tmp_path): ...
def test_session_data_folder_round_trip(window): ...  # set, read back, None clears
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement** the changes.
- [ ] **Step 4: Run** `pytest` and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Let the data folder live anywhere, safely`.

---

### Task 10: Settings > Data Folder window and restart

**Files:**
- Create: `plainpad/gui/data_folder_dialog.py`, `plainpad/gui/data_folder_commands.py`, `plainpad/gui/restart.py`
- Modify: `plainpad/gui/actions.py`, `plainpad/gui/main_window.py`, `plainpad/config.py`
- Test: `tests/test_gui_data_folder.py`

**Interfaces:**
- Consumes: Task 9.
- Produces:
  - `Actions.data_folder` with text `"&Data Folder..."`, in the Settings menu above Theme
  - `restart_application(window: QMainWindow) -> None`: `QProcess.startDetached(sys.executable, sys.orig_argv[1:], os.getcwd())`, then `window.close()`
  - `DataFolderDialog(parent: QWidget, current: Path, is_default: bool)`:
    - shows the current path
    - buttons Move..., Use Existing..., Reset to Default (disabled when `is_default`), Show in Explorer, and Close
    - signals `move_requested`, `use_existing_requested`, `reset_requested` and `show_requested`
  - `DataFolderCommands(library: Library, tabs: TabArea, session: SessionMemory, launcher: DesktopLauncher, window: QMainWindow, restart: Callable[[], None])`, with slots `open_dialog() -> None`, `move_to(target: Path) -> bool`, `use_existing(target: Path) -> bool` and `reset_to_default() -> bool`. Each of the three actions:
    1. Calls `tabs.flush_pending_saves()`, and refuses with a message box if `tabs.has_unsaved_changes()`.
    2. Validates the target:
       - Move needs `is_empty_folder(target)`.
       - Use Existing needs `holds_plainpad_data`, or an empty folder after `confirm(window, "Data Folder", "Start an empty data folder here?")`.
       - Reset is the same as Use Existing with `DATA_DIR`.
    3. Move only: calls `library.copy_data_to`. On `DataFolderError` or `OSError`, it shows the error and returns False.
    4. Calls `session.save_data_folder(target)`, or None for the default.
    5. Move only: shows "Your old data folder is still at {old}." with a Show Old Folder button that calls `launcher.show_in_file_browser(old)`.
    6. Calls `restart()`.
  - MainWindow passes `lambda: restart_application(self)` as `restart`.

- [ ] **Step 1: Write the failing tests.** Monkeypatch the message boxes, use a recording `restart`, and use the window's tmp data folder:

```python
def test_move_copies_saves_setting_and_restarts(window, tmp_path): ...
def test_move_to_nonempty_folder_refused(window, tmp_path): ...  # restart not called, setting unchanged
def test_use_existing_requires_data_or_confirmation(window, tmp_path): ...
def test_reset_to_default_clears_setting(window): ...
def test_data_folder_menu_item_in_settings(window): ...
```

- [ ] **Step 2: Run** `pytest tests/test_gui_data_folder.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the window, the commands and the restart, and wire them in MainWindow.
- [ ] **Step 4: Run** `pytest` and flake8. Expected: PASS.
- [ ] **Step 5: Commit** with message `Add Settings > Data Folder`.

---

### Task 11: README and hand check

**Files:**
- Modify: `README.md`, `CLAUDE.md` (add the new modules to the layer 1 list)

- [ ] **Step 1: Update `README.md`** with frontmatter (what is added and that View ignores it), File > Import Markdown Folder, Settings > Data Folder, and the accepted image formats.
- [ ] **Step 2: Update the `CLAUDE.md` layer 1 module list** with `file_times.py`, `frontmatter.py`, `frontmatter_backfill.py`, `image_formats.py`, `image_embedding.py`, `image_references.py`, `image_import.py`, `import_record.py`, `folder_import.py` and `data_folder.py`.
- [ ] **Step 3: Run** `pytest` and `flake8 plainpad tests`. Expected: all PASS.
- [ ] **Step 4: Hand check.** Run `python -m plainpad` against a copy of the data folder, never the real one. Copy `data/` to a scratch folder. **Before the first launch**, set `storage/data_dir` to that copy with `QSettings(ORGANIZATION_NAME, APP_NAME).setValue(...)` from a short `.venv` Python snippet. Starting the app on the real folder would run the backfill there. Check that:
  - every existing note shows frontmatter in Edit and none in View
  - a backup folder exists in the copy's `trash/`
  - pasting a BMP, TIFF and SVG shows all three in View
  - importing a small Hugo-like folder twice gives the expected summaries
  - Move... to an empty folder restarts Plainpad on the new folder
  - after the check, Reset to Default switches back
- [ ] **Step 5: Commit** with message `Document frontmatter, import, data folder and image formats`.
