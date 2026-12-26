# CLAUDE.md

Plainpad: a PyQt6 markdown notepad with autosave and a green CRT theme.
`README.md` describes what the app does for a user. Update it in the same
change whenever user-visible behavior changes.

## Commands

Always use the project `.venv`. Never install into the global Python.

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt   # includes requirements.txt
python -m plainpad                    # run
pytest                                # tests
flake8 plainpad tests scripts         # PEP 8 check, must be clean
python -m scripts.make_screenshots    # remake docs/screenshots/*.png
```

## Architecture

Three layers. A lower layer never imports a higher one.

1. Storage and logic: `crud.py`, `categories.py`, `search.py`, `render.py`,
   `code_blocks.py`, `images.py`, `image_links.py`, `image_sources.py`,
   `rich_import.py`, `rich_export.py`, `export_html.py`, `docx_export.py`,
   `docx_blocks.py`, `docx_tables.py`, `docx_runs.py`, `docx_run_style.py`,
   `docx_borders.py`, `text_normalize.py`, `theme_store.py`,
   `desktop_launch.py`, `atomic_file.py`, `models.py`, `config.py`,
   `file_times.py`, `frontmatter.py`, `frontmatter_edit.py`,
   `frontmatter_backfill.py`, `index_file.py`, `image_formats.py`,
   `image_embedding.py`, `image_references.py`, `image_import.py`,
   `import_record.py`, `folder_import.py`, `data_folder.py`,
   `svg_safety.py`. No Qt imports here.
2. Facade: `library.py`. The GUI reads and writes notes, categories, and
   images only through `Library`. Library builds and owns its
   collaborators, which only it imports: `note_frontmatter.py`
   (frontmatter on create, save, rename, and the startup backfill),
   `library_imports.py`, and `library_exports.py`.
3. GUI: `plainpad/gui/`, plus `autosave.py` and `theme.py`.

`app.py` is the entry point and the only module that builds all three
layers. `plainpad.pyw` is the windowless Windows launcher; it hands itself
to the `.venv` interpreter before importing anything from Qt.

Help pages are markdown files in `plainpad/help/`, rendered when opened.

Widgets do not call each other. A widget emits a signal, and `MainWindow`
connects it to a `Library` call or to another widget's public method.
`MainWindow` wires things together and holds no business logic.

A note's identity is its file name without `.md`. A category's identity is
its id in `index.json`, never its display name.

## Code rules

- PEP 8, 79 column lines, type hints on every signature.
- Every module, class, and public method has a docstring that says what it
  is for. Comments explain why, not what.
- Keep functions under about 30 lines and files under about 200 lines. When
  one grows past that, split it by responsibility into a named class or
  module.
- No `utils.py`, `helpers.py`, `misc.py`, or functions named `_helper`,
  `_do_x`, `_handle_stuff`. If code needs a home, it belongs to a class or
  module named after what it does.
- No function that exists only to be called once from one place to shorten
  another function. Split by responsibility, not by line count.
- Constants go in `config.py`. No magic numbers or paths in other files.
- Styling goes in the theme folders, `plainpad/themes/<name>/app.qss` and
  `preview.css`. No inline `setStyleSheet` strings in widgets. Never edit
  `themes/default/`; it is the frozen fallback and a test checks it.
  PDF exports are styled by `plainpad/print/pdf.css`, not by a theme.
- Every file write goes through `atomic_file.write_text_atomically` or
  `write_bytes_atomically`.
- The app never erases user notes or images. Delete moves to `data/trash/`.
- Image files are stored byte for byte. Never re-encode one; that is what
  keeps animated GIFs animated.
- Tests never touch the network. Pass `Library` an `ImageSourceReader`
  built on `tests.image_samples.FakeWeb`.
- Layers 1 and 2 get unit tests using pytest's `tmp_path`. Tests never touch
  the real `data/` folder.

## Gotchas

- A `QTextDocument` used by `QPlainTextEdit` must have a
  `QPlainTextDocumentLayout` set on it, or the editor shows nothing.
- `QWebEngineView` needs `PyQt6-WebEngine` imported before `QApplication`
  is created.
- Programmatic `setPlainText` fires `textChanged`. Block signals or check
  `document().isModified()` so loading a note does not trigger an autosave.
- Windows file names are case-insensitive. Compare note names with
  `casefold()`.
- A `QWebEnginePage` that outlives the `QApplication` crashes the process
  at exit. Delete the window before the application goes away.
- The View tab runs no JavaScript, so a selection's HTML is only available
  from the clipboard after the page's own copy. `PreviewTab` watches the
  clipboard for that; anything the app puts there itself must carry
  `config.RICH_COPY_MARKER_FORMAT` or it will be rewritten again.
- `QPlainTextEdit.insertFromMimeData` handles both paste and drop.
- WebEngine crashes the process if `QApplication` is given an empty
  argv; pass `sys.argv` in any script that prints a PDF.
- Word rejects a .docx whose paragraph properties are out of schema
  order, so raw XML goes in with `insert_element_before`; see
  `docx_borders.py`.
