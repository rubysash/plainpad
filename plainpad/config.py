"""Constants shared by the whole application.

Every path, delay, and format string lives here so that no other module
contains a magic value.
"""

from pathlib import Path

APP_NAME = "Plainpad"
ORGANIZATION_NAME = "Plainpad"

# --- Locations -----------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

VENV_DIR = PROJECT_DIR / ".venv"
# The windowless interpreter, used by the plainpad.pyw launcher.
VENV_PYTHONW = VENV_DIR / "Scripts" / "pythonw.exe"

DATA_DIR = PROJECT_DIR / "data"
NOTES_DIR_NAME = "notes"
TRASH_DIR_NAME = "trash"
IMAGES_DIR_NAME = "images"
INDEX_FILE_NAME = "index.json"
# Everything inside a data folder that belongs to the user, in copy order.
DATA_FOLDER_PARTS = (
    NOTES_DIR_NAME,
    IMAGES_DIR_NAME,
    TRASH_DIR_NAME,
    INDEX_FILE_NAME,
)

# --- Themes --------------------------------------------------------------

# One folder per theme, each holding these three files.
THEMES_DIR = Path(__file__).resolve().parent / "themes"
# Help pages, as markdown files rendered when opened.
HELP_DIR = Path(__file__).resolve().parent / "help"
IMAGES_HELP_FILE = HELP_DIR / "images.md"
THEME_QSS_FILE_NAME = "app.qss"
THEME_PREVIEW_CSS_FILE_NAME = "preview.css"
THEME_INFO_FILE_NAME = "theme.json"

# The original CRT look. Its files never change, so it is always there to
# fall back to.
DEFAULT_THEME = "default"
# What a first launch uses: the same look, in files that may be edited.
FIRST_RUN_THEME = "crt"

# --- File browser and terminal -------------------------------------------

# Values of sys.platform.
WINDOWS_PLATFORM = "win32"
MACOS_PLATFORM = "darwin"

FILE_BROWSER_LABELS = {
    WINDOWS_PLATFORM: "Show in &Explorer",
    MACOS_PLATFORM: "Show in &Finder",
}
OTHER_FILE_BROWSER_LABEL = "Open in File &Manager"

# Windows Terminal opens the user's default profile, which may be WSL.
WINDOWS_TERMINAL_PROGRAM = "wt"
WINDOWS_COMMAND_PROMPT = "cmd.exe"
# PowerShell 7 if installed, else the Windows PowerShell every Windows has.
WINDOWS_POWERSHELL_PROGRAMS = ("pwsh", "powershell.exe")
MACOS_TERMINAL_APP = "Terminal"
# Tried in order. Each one starts in the folder it is run from.
LINUX_TERMINAL_PROGRAMS = (
    "x-terminal-emulator",
    "gnome-terminal",
    "konsole",
    "xfce4-terminal",
    "kitty",
    "alacritty",
    "xterm",
)

# --- Files ---------------------------------------------------------------

TEXT_ENCODING = "utf-8"
# A byte order mark some editors put before the first line, as text.
TEXT_BOM = "\ufeff"
# Line endings as written: Windows, then Unix.
CRLF = "\r\n"
LF = "\n"

# Temporary files get this suffix so they never look like notes.
ATOMIC_TEMP_SUFFIX = ".tmp"

# --- Notes ---------------------------------------------------------------

NOTE_EXTENSION = ".md"

# No colons, so the result is a valid Windows file name.
TIMESTAMP_FORMAT = "%Y-%m-%d_%H%M%S"

# The first suffix tried when a name is taken: name-2, name-3, ...
DUPLICATE_SUFFIX_START = 2

FORBIDDEN_NAME_CHARACTERS = '\\/:*?"<>|'
# Windows refuses control characters (code points below 32) in file names.
FIRST_PRINTABLE_CODE_POINT = 32
# Importing builds note names from file and folder names, which may hold
# characters or names a note cannot have.
IMPORT_NAME_FILLER = "_"
IMPORT_EMPTY_NAME = "untitled"
RESERVED_WINDOWS_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{number}" for number in range(1, 10)}
    | {f"LPT{number}" for number in range(1, 10)}
)

# --- Images --------------------------------------------------------------

# An image file is named by this many hex digits of its SHA-256, so the
# same picture pasted twice is stored once.
IMAGE_HASH_LENGTH = 16

# How each accepted format starts: (offset, bytes found there, extension
# the file is stored with). The format is read from the content because a
# file's own extension can be wrong. BMP also needs a known DIB header.
IMAGE_SIGNATURES = (
    (0, b"\x89PNG\r\n\x1a\n", ".png"),
    (0, b"\xff\xd8\xff", ".jpg"),
    (0, b"GIF87a", ".gif"),
    (0, b"GIF89a", ".gif"),
    (8, b"WEBP", ".webp"),
    (0, b"BM", ".bmp"),
    (0, b"II*\x00", ".tif"),
    (0, b"MM\x00*", ".tif"),
    (0, b"icns", ".icns"),
)
BMP_HEADER_SIZES = frozenset({12, 40, 52, 56, 108, 124})
# Where a BMP's DIB header size sits, and the byte order of every
# multi-byte number read from an image header.
BMP_HEADER_SIZE_OFFSET = 14
BMP_HEADER_SIZE_BYTES = 4
IMAGE_HEADER_BYTE_ORDER = "little"
# ICO and CUR start like many uncompressed TGA files, so they only count
# when the image count after the magic is at least 1 and the directory fits.
ICON_MAGIC = {b"\x00\x00\x01\x00": ".ico", b"\x00\x00\x02\x00": ".cur"}
ICON_ENTRY_BYTES = 16
ICON_HEADER_BYTES = 6
ICON_MAGIC_BYTES = 4
# The image count follows the magic as a two-byte number.
ICON_COUNT_BYTES = 2
PNM_MAGIC = {
    b"P1": ".pbm", b"P4": ".pbm",
    b"P2": ".pgm", b"P5": ".pgm",
    b"P3": ".ppm", b"P6": ".ppm",
}
PNM_MAGIC_BYTES = 2
XPM_HEADER = b"/* XPM */"
XBM_SNIFF_BYTES = 256
XBM_MARKERS = (b"#define", b"_width")
SVG_SNIFF_BYTES = 4096
SVG_STARTS = (b"<?xml", b"<!--", b"<!DOCTYPE svg", b"<svg")
SVG_TAG = b"<svg"
UTF8_BOM = b"\xef\xbb\xbf"
GZIP_MAGIC = b"\x1f\x8b"
GZIP_WINDOW_BITS = 31
# Formats with no reliable magic: the file's own suffix must also match.
TGA_MIN_BYTES = 18
TGA_IMAGE_TYPES = frozenset({1, 2, 3, 9, 10, 11})
# The byte of a TGA header that says which kind of image it holds.
TGA_IMAGE_TYPE_OFFSET = 2
WBMP_MIN_BYTES = 4
# A WBMP's type and fixed header bytes are both zero.
WBMP_ZERO_PREFIX = b"\x00\x00"
IMAGE_MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".svgz": "image/svg+xml",
    ".bmp": "image/bmp",
    ".ico": "image/x-icon",
    ".cur": "image/x-icon",
    ".tif": "image/tiff",
    ".icns": "image/x-icns",
    ".pbm": "image/x-portable-bitmap",
    ".pgm": "image/x-portable-graymap",
    ".ppm": "image/x-portable-pixmap",
    ".xpm": "image/x-xpixmap",
    ".xbm": "image/x-xbitmap",
    ".tga": "image/x-tga",
    ".wbmp": "image/vnd.wap.wbmp",
}
# Extensions that make a dropped or pasted file count as an image at all.
IMAGE_FILE_EXTENSIONS = frozenset(IMAGE_MIME_TYPES) | {
    ".jpeg", ".jfif", ".tiff",
}
# Stored formats a web browser shows as they are, and those a mail
# program is safe to receive.
BROWSER_IMAGE_EXTENSIONS = frozenset(
    {".png", ".jpg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".cur"}
)
MAIL_SAFE_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".gif"})
# PNG copies of the other formats kept in memory, so the View tab does
# not convert the same picture on every render.
PNG_COPY_CACHE_LIMIT = 64
PNG_MIME_TYPE = IMAGE_MIME_TYPES[".png"]
# An img tag's src attribute in a page that is still text: group 1 is
# everything before the value, group 2 the quote, group 3 the address.
IMG_SRC_ATTRIBUTE_PATTERN = r"(<img\b[^>]*?\bsrc=)([\"'])(.*?)\2"
# What a clipboard bitmap, which has no format of its own, is saved as.
BITMAP_SAVE_FORMAT = "PNG"

# Notes sit in data/notes/ and images in data/images/, so this relative
# link also works in any other markdown viewer.
IMAGE_LINK_PREFIX = "../images/"
IMAGE_LINK_TEMPLATE = "![]({prefix}{name})"

IMAGE_MAX_BYTES = 20 * 1024 * 1024
# Seconds allowed for one download, and for all downloads of one paste.
IMAGE_FETCH_TIMEOUT_S = 5.0
IMAGE_FETCH_TOTAL_S = 15.0
IMAGE_FETCH_SCHEMES = frozenset({"http", "https"})
# Some servers refuse requests that name no client.
IMAGE_FETCH_USER_AGENT = "Plainpad"

# --- Rich copy and paste -------------------------------------------------

# Present on every clipboard payload the app builds itself, so the View
# tab can tell its own rich copy from a raw browser copy.
RICH_COPY_MARKER_FORMAT = "application/x-plainpad-rich"

MARKDOWN_HEADING_STYLE = "ATX"
MARKDOWN_BULLETS = "-"
# Tags a pasted document carries that hold no content for a note.
PASTE_DROPPED_TAGS = (
    "head", "style", "script", "meta", "link", "title", "xml",
)
# Mail programs drop form controls from pasted HTML, so a task list's
# checkboxes leave the app as these characters instead. The space after
# each comes from the markdown.
CHECKED_BOX_TEXT = "☑"
UNCHECKED_BOX_TEXT = "☐"

# --- Categories ----------------------------------------------------------

INDEX_VERSION = 2
IMPORTS_KEY = "imports"
INDEX_JSON_INDENT = 2
CATEGORY_ID_BYTES = 4
CORRUPT_INDEX_SUFFIX = ".corrupt"

# Fixed id of the built-in category. It is never written to index.json;
# a note with no assignment belongs to it.
UNCATEGORIZED_ID = "uncategorized"
UNCATEGORIZED_NAME = "Uncategorized"

# --- Timing --------------------------------------------------------------

AUTOSAVE_DELAY_MS = 4000
SEARCH_DELAY_MS = 200
# Pause after arrowing through the tree before the highlighted note loads.
NOTE_BROWSE_DELAY_MS = 300

# --- Markdown and preview ------------------------------------------------

MARKDOWN_EXTENSIONS = (
    "fenced_code",
    "tables",
    "footnotes",
    "mdx_truly_sane_lists",
    "pymdownx.tasklist",
    "pymdownx.tilde",
    "pymdownx.magiclink",
    "codehilite",
)
# A list item nested 2 spaces in is a sublist, as on GitHub.
NESTED_LIST_INDENT = 2
MARKDOWN_EXTENSION_CONFIGS = {
    "mdx_truly_sane_lists": {"nested_indent": NESTED_LIST_INDENT},
    # ~~text~~ is struck through; ~text~ stays plain, not subscript.
    "pymdownx.tilde": {"subscript": False},
    # Only a fence that names its language is colored. Pygments' guess
    # is often wrong, and a wrongly colored block reads worse than none.
    "codehilite": {"guess_lang": False, "css_class": "highlight"},
}
# Python-Markdown's block processor that makes text indented 4 spaces a
# code block. It is removed: with 2 space nesting, a third list level
# sits 4 spaces in, and only fenced blocks should ever become code.
INDENTED_CODE_PROCESSOR = "code"

PREVIEW_BACKGROUND_COLOR = "#000000"
EXTERNAL_LINK_SCHEMES = frozenset({"http", "https", "mailto"})

# Copy links on code blocks are plain links in this scheme, because the
# View tab runs no JavaScript. The app catches the click and copies.
COPY_LINK_SCHEME = "plainpad-copy"
CODE_BLOCK_TEMPLATE = (
    '<div class="code-block">'
    '<a class="copy-code" href="{scheme}:{index}">copy</a>'
    "{block}</div>"
)

PREVIEW_PAGE_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
img {{ max-width: 100%; height: auto; }}
{css}
</style>
</head>
<body>
{body}
</body>
</html>
"""

# --- Export --------------------------------------------------------------

# The black on white stylesheet every PDF export is printed with. It is
# not a theme: an export looks the same whatever the window looks like.
PRINT_DIR = Path(__file__).resolve().parent / "print"
PRINT_CSS_FILE = PRINT_DIR / "pdf.css"
# <base> makes a note's relative links, such as its images, resolve
# against the notes folder, as they do in the View tab.
EXPORT_PAGE_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<base href="{base}">
<title>{title}</title>
<style>
{css}
</style>
</head>
<body>
{body}
</body>
</html>
"""
EXPORT_TITLE_TEMPLATE = '<h1 class="export-title">{title}</h1>\n'
EXPORT_NOTE_TEMPLATE = '<section class="note">\n{heading}{body}\n</section>\n'
EXPORT_NOTE_HEADING_TEMPLATE = '<h1 class="note-title">{name}</h1>\n'
# The page is handed to the PDF printer as a file, because a page set
# from a string may be at most 2 MB.
EXPORT_PAGE_FILE_NAME = "export.html"
PDF_EXTENSION = ".pdf"
DOCX_EXTENSION = ".docx"
PDF_FILE_FILTER = "PDF files (*.pdf)"
DOCX_FILE_FILTER = "Word documents (*.docx)"
# Stands in for characters a category name may hold but a file name not.
EXPORT_FILE_NAME_FILLER = "_"
EXPORT_PAGE_MARGIN_MM = 18

# Word export. python-docx's built-in template supplies the styles.
DOCX_TITLE_STYLE = "Title"
DOCX_HEADING_STYLE = "Heading {level}"
DOCX_HEADING_LEVELS = range(1, 7)
DOCX_TABLE_STYLE = "Table Grid"
DOCX_MONOSPACE_FONT = "Consolas"
DOCX_CODE_FONT_PT = 9.5
DOCX_LIST_INDENT_PT = 18
DOCX_QUOTE_INDENT_PT = 18
DOCX_BULLET = "•"
DOCX_NUMBER_TEMPLATE = "{number}."
# Border lines are measured in eighths of a point.
DOCX_BORDER_EIGHTHS = 6
DOCX_BORDER_SPACE_PT = 4
DOCX_BLACK = "000000"
# Shown where a picture cannot be read or placed.
DOCX_IMAGE_PLACEHOLDER = "[{alt}]"
DOCX_IMAGE_DEFAULT_ALT = "image"
# Format of the copy made of a picture Word cannot show, such as WebP.
DOCX_FALLBACK_IMAGE_FORMAT = "PNG"

# --- Window --------------------------------------------------------------

QT_STYLE_NAME = "Fusion"
STATUS_TIME_FORMAT = "%H:%M:%S"
SAVED_TEMPLATE = "Saved {time}"
SAVE_FAILED_TEMPLATE = "Save failed: {error}"
NOTE_OPEN_FAILED_TEMPLATE = "Could not open {name}: {error}"
HELP_OPEN_FAILED_TEMPLATE = "Could not open help: {error}"
CODE_COPIED_TEXT = "Copied code block"
LINK_COPIED_TEXT = "Copied link address"
CLEAN_UP_DONE_TEMPLATE = "Moved {n} unused image(s) to the trash"
CLEAN_UP_FAILED_TEMPLATE = "Clean up failed: {error}"
QUIT_UNSAVED_TITLE = "Unsaved Changes"
QUIT_UNSAVED_QUESTION = (
    "Some changes could not be saved. Quit anyway and lose them?"
)
DEFAULT_WINDOW_SIZE = (1000, 700)
DEFAULT_SPLITTER_SIZES = (260, 740)

SETTINGS_GEOMETRY_KEY = "window/geometry"
SETTINGS_SPLITTER_KEY = "window/splitter"
SETTINGS_LAST_NOTE_KEY = "session/last_note"
SETTINGS_THEME_KEY = "appearance/theme"
SETTINGS_DATA_DIR_KEY = "storage/data_dir"
DATA_FOLDER_HASH = "sha256"
DATA_FOLDER_READ_CHUNK = 1024 * 1024
MISSING_FOLDER_TITLE = "Data folder not found"
MISSING_FOLDER_TEXT = (
    "Plainpad cannot find its data folder:\n\n{path}\n\n"
    "It may be on a drive that is not connected."
)
MISSING_FOLDER_RETRY = "Try again"
MISSING_FOLDER_DEFAULT = "Use the default folder"
MISSING_FOLDER_CHOOSE = "Choose another folder..."
MISSING_FOLDER_QUIT = "Quit"
PICK_DATA_FOLDER_TITLE = "Choose the data folder"
# The Undo / Redo / Normalize buttons; themes style them by this name.
BUTTON_ROW_OBJECT_NAME = "buttonRow"

# --- Keyboard shortcuts dialog -------------------------------------------

SHORTCUTS_DIALOG_TITLE = "Keyboard Shortcuts"
SHORTCUTS_COLUMNS = ("Where", "Command", "Keys")
SHORTCUTS_DIALOG_SIZE = (720, 640)

# --- Help pages ----------------------------------------------------------

IMAGES_HELP_TITLE = "Images and Pasting"
HELP_DIALOG_SIZE = (720, 640)
# Keys handled by a widget rather than a menu item, so the menu bar cannot
# list them. Rows are (where, command, keys).
WIDGET_SHORTCUTS = (
    ("Tree", "Open the selected note", "Enter"),
    ("Tree", "Delete the selected row", "Del"),
    ("Tree", "Browse notes", "Up, Down, PgUp, PgDn, Home, End"),
    ("Search box", "Clear the search", "Esc"),
)

# --- Normalize -----------------------------------------------------------

# What Normalize changes, by kind. Characters are written as escapes so
# the look-alikes stay readable in this file.
NORMALIZE_DOUBLE_QUOTES = "\u201c\u201d\u201e\u201f\u2033\uff02"
NORMALIZE_SINGLE_QUOTES = "\u2018\u2019\u201a\u201b\u2032\uff07"
# Em dash and kin become " - "; a lone "--" would mean something in
# markdown, and the spaces keep "word\u2014word" from running together.
NORMALIZE_LONG_DASHES = "\u2014\u2015\u2e3a\u2e3b"
NORMALIZE_SHORT_DASHES = (
    "\u2010\u2011\u2012\u2013\u2212\ufe58\ufe63\uff0d"
)
NORMALIZE_ELLIPSES = "\u2026"
# Vertical tab is Word's manual line break.
NORMALIZE_LINE_BREAKS = "\u000b\u2028\u2029"
# Normalize keeps only these, after the conversions above: printable
# ASCII and these controls, any letter, digit, or accent mark (by
# Unicode category), and the symbols below. Everything else is removed.
NORMALIZE_KEPT_CONTROLS = "\t\n\r"
NORMALIZE_KEPT_CATEGORIES = frozenset(
    {"Lu", "Ll", "Lt", "Lm", "Lo", "Nd", "Mn", "Mc"}
)
NORMALIZE_KEPT_SYMBOLS = (
    "\u00a9\u00ae\u2122\u20ac\u00a3\u00a5\u00a2\u00b0\u00b1\u00d7"
    "\u00f7\u00a7\u00b6\u00bf\u00a1\u00ab\u00bb"
)
# Letters and marks that draw nothing, so they are removed even though
# their category is kept: Hangul fillers, Khmer inherent vowels, the
# combining grapheme joiner, and variation selectors.
NORMALIZE_INVISIBLE_KEPT_CATEGORY = (
    (0x034F, 0x034F), (0x115F, 0x1160), (0x17B4, 0x17B5),
    (0x3164, 0x3164), (0xFFA0, 0xFFA0), (0xFE00, 0xFE0F),
    (0xE0100, 0xE01EF),
)
LINE_ENDS = "\r\n"
# Qt's selectedText() reports each line break in a selection as this.
PARAGRAPH_SEPARATOR = "\u2029"
# Stands in for each removed character until the spacing around a run
# of them is settled. NUL is never kept, so it cannot be mistaken for
# surviving text.
NORMALIZE_REMOVED_MARK = "\x00"
# Where removed characters sat between two words, one space is left,
# but not before closing punctuation or after opening punctuation.
NORMALIZE_NO_SPACE_BEFORE = ",.!?;:)]}"
NORMALIZE_NO_SPACE_AFTER = "([{"
# A long dash starting a line becomes this rather than "- ", which
# markdown would read as a list item.
NORMALIZE_LINE_START_DASH = "-- "
# Kind key -> (singular, plural), in the order the status bar lists them.
NORMALIZE_KIND_LABELS = {
    "quotes": ("smart quote", "smart quotes"),
    "dashes": ("dash", "dashes"),
    "ellipses": ("ellipsis", "ellipses"),
    "spaces": ("odd space", "odd spaces"),
    "line_breaks": ("line break", "line breaks"),
    "removed": ("removed character", "removed characters"),
}

# Matches a timestamp note name, optionally with a "-<n>" clash suffix.
TIMESTAMP_NAME_PATTERN = r"(\d{4}-\d{2}-\d{2}_\d{6})(?:-\d+)?"

# --- Frontmatter ---------------------------------------------------------

# Hugo frontmatter. Delimiters mark YAML and TOML blocks; JSON blocks
# are a bare object at the top of the file.
FRONTMATTER_YAML_DELIMITER = "---"
FRONTMATTER_TOML_DELIMITER = "+++"
FRONTMATTER_JSON_OPENER = "{"
# What sets a key on a YAML or TOML line, and how a written line joins
# key and value.
FRONTMATTER_YAML_SIGN = ":"
FRONTMATTER_TOML_SIGN = "="
FRONTMATTER_YAML_JOINER = f"{FRONTMATTER_YAML_SIGN} "
FRONTMATTER_TOML_JOINER = f" {FRONTMATTER_TOML_SIGN} "
FRONTMATTER_SIGN_PATTERN = r"[:=]"
# One line with its ending, or a last line without one.
FRONTMATTER_LINE_PATTERN = r"[^\n]*\n|[^\n]+"
# How a new note's draft and tags fields are written.
FRONTMATTER_DRAFT_TEXT = "false"
FRONTMATTER_TAGS_TEXT = "[]"
FRONTMATTER_TITLE_KEY = "title"
FRONTMATTER_DATE_KEY = "date"
FRONTMATTER_LASTMOD_KEY = "lastmod"
FRONTMATTER_DRAFT_KEY = "draft"
FRONTMATTER_TAGS_KEY = "tags"
# The fields a note always carries, in the order they are written.
FRONTMATTER_FIELDS = (
    FRONTMATTER_TITLE_KEY,
    FRONTMATTER_DATE_KEY,
    FRONTMATTER_LASTMOD_KEY,
    FRONTMATTER_DRAFT_KEY,
    FRONTMATTER_TAGS_KEY,
)
JSON_FRONTMATTER_INDENT = 2
# Folder in data/trash/ that keeps notes as they were before frontmatter
# was added; {stamp} comes from crud.timestamp_name.
BACKFILL_BACKUP_TEMPLATE = "pre-frontmatter-{stamp}"

# --- Image references in notes -------------------------------------------

# Patterns that find image addresses in notes. Group 1 or 2 is the
# address; the rest of the match is never changed.
MD_FENCE_PATTERN = r"^ {0,3}(`{3,}|~{3,})"
MD_INLINE_CODE_PATTERN = r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)"
MD_IMAGE_PATTERN = r"!\[[^\]]*\]\([ \t]*(?:<([^>\n]*)>|([^\s)<]+))"
MD_IMAGE_USE_PATTERN = r"!\[([^\]]*)\](?:\[([^\]]*)\])?"
MD_DEFINITION_PATTERN = (
    r"^ {0,3}\[([^\]\n]+)\]:[ \t]*(?:<([^>\n]*)>|([^\s<]+))")
HTML_IMG_SRC_PATTERN = (
    r"<img\b[^>]*?\bsrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")
SHORTCODE_SRC_PATTERN = (
    r"\{\{[<%][^}]*?\bsrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")
FRONTMATTER_SCALAR_PATTERN = (
    r"^[ \t]*(?:-[ \t]+)?(?:[\w.-]+[ \t]*[:=][ \t]*)?"
    r"(?:\"([^\"\n]*)\"|'([^'\n]*)'|([^\s\"'#\[\]{},][^#\r\n]*?))"
    r"[ \t]*(?:#[^\r\n]*)?\r?$")
JSON_STRING_PATTERN = r'"((?:[^"\\\n]|\\.)*)"(\s*:)?'
# A one-line YAML or TOML flow array or map; group 1 is the collection.
FRONTMATTER_FLOW_PATTERN = (
    r"^[ \t]*(?:-[ \t]+)?(?:[\w.-]+[ \t]*[:=][ \t]*)"
    r"([\[{].*[\]}])[ \t]*(?:#[^\r\n]*)?\r?$")
# One element inside a flow collection: groups 1-3 are the quoted or
# bare text, group 4 is set when the element is a map key.
FRONTMATTER_FLOW_ITEM_PATTERN = (
    r"(?:\"([^\"\n]*)\"|'([^'\n]*)'"
    r"|([^\s,\[\]{}\"':=]+(?:[ \t]+[^\s,\[\]{}\"':=]+)*))([ \t]*[:=])?")

# --- Import --------------------------------------------------------------

# Importing a folder of markdown. A section's index file takes its folder's
# name; a Hugo site keeps its static files beside its content folder.
IMPORT_SUFFIXES = frozenset({".md", ".markdown"})
IMPORT_INDEX_STEMS = frozenset({"index", "_index"})
IMPORT_CONTENT_FOLDER = "content"
IMPORT_STATIC_FOLDERS = ("static", "assets")
IMPORT_ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")
IMPORT_UTF8_ENCODING = "utf-8-sig"
RESTART_FAILED_TITLE = "Plainpad"
RESTART_FAILED_TEXT = (
    "Your change is saved, but Plainpad could not start itself again. "
    "Please start Plainpad by hand."
)
IMPORT_UTF16_ENCODING = "utf-16"
IMPORT_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")
IMPORT_OVERLAPS_DATA_TEXT = (
    "That folder is, contains, or is inside the Plainpad data folder. "
    "Importing it would copy every note again. Pick a different folder."
)
IMPORT_PROTOCOL_RELATIVE_PREFIX = "//"

# The import window, its progress box, and the summary.
IMPORT_MENU_TEXT = "&Import Markdown Folder..."
IMPORT_DIALOG_TITLE = "Import Markdown Folder"
IMPORT_DIALOG_SIZE = (560, 200)
IMPORT_FOLDER_LABEL = "Folder"
IMPORT_STATIC_LABEL = "Site static folder"
IMPORT_BROWSE_TEXT = "Browse..."
IMPORT_BROWSE_FOLDER_TITLE = "Choose a folder"
IMPORT_DOWNLOAD_TEXT = "Download web images"
IMPORT_BUTTON_TEXT = "Import"
IMPORT_PROGRESS_LABEL = "Importing..."
IMPORT_SUMMARY_TITLE = "Import Summary"
IMPORT_SUMMARY_SIZE = (640, 460)
IMPORT_STATUS_TEMPLATE = "Imported {n} note(s)"
IMPORT_SUMMARY_IMPORTED = "Imported {n} note(s)."
IMPORT_SUMMARY_CATEGORY = "  {category}: {names}"
IMPORT_SUMMARY_IMAGES = "Images copied: {n}"
IMPORT_SUMMARY_LEFT = "Image links left unchanged: {n}"
IMPORT_SUMMARY_LEFT_ITEM = "  {note}: {address}"
IMPORT_SUMMARY_SKIPPED = "Already imported, skipped: {n}"
IMPORT_SUMMARY_CONVERTED = (
    "Read as Windows-1252 or Latin-1 and saved as UTF-8: {n}"
)
IMPORT_SUMMARY_NO_FRONTMATTER = "Imported without frontmatter: {n}"
IMPORT_SUMMARY_FAILED = "Could not import: {n}"
IMPORT_SUMMARY_FAILED_ITEM = "  {path}: {reason}"
IMPORT_SUMMARY_PATH_ITEM = "  {path}"
IMPORT_SUMMARY_CANCELLED = "Import cancelled before the end."
IMPORT_FAILED_TEMPLATE = "Could not import {folder}: {error}"

# --- Settings > Data Folder ----------------------------------------------

DATA_FOLDER_MENU_TEXT = "&Data Folder..."
DATA_FOLDER_DIALOG_TITLE = "Data Folder"
DATA_FOLDER_DIALOG_SIZE = (560, 160)
DATA_FOLDER_CURRENT_LABEL = "Current data folder:"
DATA_FOLDER_DEFAULT_NOTE = "(the default folder)"
DATA_FOLDER_MOVE_TEXT = "Move..."
DATA_FOLDER_USE_TEXT = "Use Existing..."
DATA_FOLDER_RESET_TEXT = "Reset to Default"
DATA_FOLDER_SHOW_TEXT = "Show in Explorer"
DATA_FOLDER_CLOSE_TEXT = "Close"
DATA_FOLDER_MOVE_PICK_TITLE = "Choose an empty folder to move the data to"
DATA_FOLDER_USE_PICK_TITLE = "Choose an existing Plainpad data folder"
DATA_FOLDER_MESSAGE_TITLE = "Data Folder"
DATA_FOLDER_UNSAVED_TEXT = (
    "Some changes could not be saved. Fix that before changing the "
    "data folder."
)
DATA_FOLDER_NOT_EMPTY_TEXT = "The new folder must be empty."
DATA_FOLDER_NOT_DATA_TEXT = (
    "That folder is not empty and holds no Plainpad data."
)
DATA_FOLDER_START_EMPTY_QUESTION = "Start an empty data folder here?"
DATA_FOLDER_COPY_FAILED_TEMPLATE = "Could not copy the data folder: {error}"
DATA_FOLDER_OLD_STILL_TEMPLATE = "Your old data folder is still at {old}."
DATA_FOLDER_SHOW_OLD_TEXT = "Show Old Folder"
DATA_FOLDER_IN_USE_TEXT = "That folder is already the data folder in use."
DATA_FOLDER_INSIDE_SOURCE_TEXT = (
    "The new folder cannot be the data folder or inside it."
)
DATA_FOLDER_TARGET_NOT_EMPTY_TEXT = "The new folder is not empty."
DATA_FOLDER_COPY_MISMATCH_TEMPLATE = "The copy of {path} does not match."

# --- SVG safety ----------------------------------------------------------


# An SVG is copied to PNG only when it refers to nothing outside itself.
SVG_MARKER = "<svg"
SVG_GZIP_MAGIC = b"\x1f\x8b"
SVG_EXTERNAL_PATTERNS = (
    r"href\s*=\s*[\"']?\s*(?!data:|#)[^\s\"'>]",
    r"url\(\s*[\"']?\s*(?!data:|#)[^\s\"')]",
    r"@import",
    r"<!ENTITY",
    r"<script",
)
# How an XML reader tells a picture's encoding from its first bytes:
# a byte order mark, or the "<" that must open the markup. UTF-32 marks
# come first because "\xff\xfe" also opens the UTF-32 little-endian one.
SVG_TEXT_ENCODINGS = (
    (b"\x00\x00\xfe\xff", "utf-32"),
    (b"\xff\xfe\x00\x00", "utf-32"),
    (b"\xfe\xff", "utf-16"),
    (b"\xff\xfe", "utf-16"),
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\x00\x00\x00<", "utf-32-be"),
    (b"<\x00\x00\x00", "utf-32-le"),
    (b"\x00<", "utf-16-be"),
    (b"<\x00", "utf-16-le"),
)
SVG_NUL = b"\x00"
