"""Tests of the PDF page and the Word document an export produces.

Word files are read back with python-docx. The network is a stand-in.
"""

import struct
import zlib
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from docx.document import Document as WordDocument
from docx.opc.constants import RELATIONSHIP_TYPE

from plainpad.config import CHECKED_BOX_TEXT, UNCHECKED_BOX_TEXT
from plainpad.image_sources import ImageSourceReader
from plainpad.library import Library
from plainpad.models import ExportJob
from tests.image_samples import PNG, WEBP, FakeWeb

WEB_PICTURE = "https://example.com/cat.png"
NOTE = """# Shopping

Buy **milk** and *eggs*, see [the shop](https://shop.example.com).

| Item | Price |
|:-----|------:|
| Milk | 2.00 |

1. first
2. second
   - nested

- [x] done
- [ ] todo

```python
x = 1
y = 2
```

> quoted

---
"""


def wide_png(width: int) -> bytes:
    """Return a real grey PNG ``width`` pixels wide and one pixel high."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        crc = struct.pack(">I", zlib.crc32(body))
        return struct.pack(">I", len(data)) + body + crc

    header = struct.pack(">IIBBBBB", width, 1, 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"\x00" + b"\x80" * width)
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")
    )


def no_conversion(_data: bytes) -> bytes | None:
    """A png_copy stand-in that can convert nothing."""
    return None


@pytest.fixture
def web() -> FakeWeb:
    """A network stand-in serving one picture."""
    return FakeWeb({WEB_PICTURE: PNG})


@pytest.fixture
def library(tmp_path: Path, web: FakeWeb) -> Library:
    """A Library over an empty data folder that stays off the network."""
    return Library(tmp_path / "data", ImageSourceReader(web))


def word_file(
    library: Library, job: ExportJob, tmp_path: Path,
    png_copy=no_conversion,
) -> WordDocument:
    """Export ``job`` to Word and read the file back."""
    path = tmp_path / "out.docx"
    library.write_docx(job, path, png_copy)
    return Document(BytesIO(path.read_bytes()))


def texts(document: WordDocument) -> list[str]:
    """Return every paragraph's text outside tables."""
    return [paragraph.text for paragraph in document.paragraphs]


def links(document: WordDocument) -> list[str]:
    """Return the address of every hyperlink in the document."""
    return [
        rel.target_ref for rel in document.part.rels.values()
        if rel.reltype == RELATIONSHIP_TYPE.HYPERLINK
    ]


def test_pdf_page_is_one_note_without_its_name(library: Library) -> None:
    library.save_note("Shopping", NOTE)
    page = library.pdf_page(library.note_export("Shopping"))
    assert "<title>Shopping</title>" in page
    assert 'class="note-title"' not in page
    assert '<a href="https://shop.example.com">' in page
    assert "<table>" in page
    assert CHECKED_BOX_TEXT in page and UNCHECKED_BOX_TEXT in page
    assert "<input" not in page
    # Black on white comes from the print stylesheet, not the theme.
    assert "color: #000000 !important" in page


def test_pdf_page_resolves_images_against_notes_folder(
    library: Library,
) -> None:
    link = library.add_image(PNG)
    library.save_note("Pic", link)
    page = library.pdf_page(library.note_export("Pic"))
    base = f'<base href="{library.notes_folder().resolve().as_uri()}/">'
    assert base in page
    assert 'src="../images/' in page


def test_category_pdf_has_title_and_each_note_named(
    library: Library,
) -> None:
    recipes = library.create_category("Pies & Tarts")
    for name in ("Apple", "Cherry"):
        library.save_note(name, f"About {name}.")
        library.move_note(name, recipes.category_id)
    job = library.category_export(recipes.category_id)
    assert [note.name for note in job.notes] == ["Apple", "Cherry"]
    page = library.pdf_page(job)
    assert '<h1 class="export-title">Pies &amp; Tarts</h1>' in page
    assert page.count('<section class="note">') == 2
    assert '<h1 class="note-title">Cherry</h1>' in page


def test_word_keeps_headings_formatting_and_links(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Shopping", NOTE)
    document = word_file(library, library.note_export("Shopping"), tmp_path)
    paragraphs = document.paragraphs
    assert paragraphs[0].text == "Shopping"
    assert paragraphs[0].style.name == "Heading 1"
    body = paragraphs[1]
    assert body.text == "Buy milk and eggs, see the shop."
    assert [run.text for run in body.runs if run.bold] == ["milk"]
    assert [run.text for run in body.runs if run.italic] == ["eggs"]
    assert links(document) == ["https://shop.example.com"]
    assert body.hyperlinks[0].text == "the shop"


def test_word_keeps_tables_lists_code_and_quotes(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Shopping", NOTE)
    document = word_file(library, library.note_export("Shopping"), tmp_path)
    table = document.tables[0]
    assert [cell.text for cell in table.rows[0].cells] == ["Item", "Price"]
    assert [cell.text for cell in table.rows[1].cells] == ["Milk", "2.00"]
    assert table.rows[0].cells[0].paragraphs[0].runs[0].bold
    all_text = texts(document)
    assert "1.\tfirst" in all_text
    assert "2.\tsecond" in all_text
    assert "•\tnested" in all_text
    assert f"{CHECKED_BOX_TEXT} done" in all_text
    assert f"{UNCHECKED_BOX_TEXT} todo" in all_text
    assert "x = 1\ny = 2" in all_text
    assert "quoted" in all_text


def test_word_headings_are_black(library: Library, tmp_path: Path) -> None:
    library.save_note("Shopping", NOTE)
    document = word_file(library, library.note_export("Shopping"), tmp_path)
    color = document.styles["Heading 1"].font.color.rgb
    assert str(color) == "000000"


def test_word_embeds_stored_and_web_pictures(
    library: Library, tmp_path: Path, web: FakeWeb
) -> None:
    link = library.add_image(PNG)
    library.save_note("Pics", f"{link}\n\n![cat]({WEB_PICTURE})")
    document = word_file(library, library.note_export("Pics"), tmp_path)
    assert len(document.inline_shapes) == 2
    assert web.requested == [WEB_PICTURE]


def test_word_shows_alt_text_for_unreadable_picture(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Pics", "![a lost cat](https://gone.example.com/x)")
    document = word_file(library, library.note_export("Pics"), tmp_path)
    assert len(document.inline_shapes) == 0
    assert "[a lost cat]" in texts(document)


def test_word_converts_pictures_it_cannot_show(
    library: Library, tmp_path: Path
) -> None:
    link = library.add_image(WEBP)
    library.save_note("Pics", link)
    offered: list[bytes] = []

    def to_png(data: bytes) -> bytes | None:
        offered.append(data)
        return PNG

    document = word_file(
        library, library.note_export("Pics"), tmp_path, to_png
    )
    assert offered == [WEBP]
    assert len(document.inline_shapes) == 1
    # The stored picture is untouched.
    stored = library.images_folder() / link.split("/")[-1].rstrip(")")
    assert stored.read_bytes() == WEBP


def test_word_category_starts_each_note_on_a_new_page(
    library: Library, tmp_path: Path
) -> None:
    recipes = library.create_category("Recipes")
    for name in ("Apple", "Cherry"):
        library.save_note(name, f"About {name}.")
        library.move_note(name, recipes.category_id)
    document = word_file(
        library, library.category_export(recipes.category_id), tmp_path
    )
    paragraphs = document.paragraphs
    assert paragraphs[0].text == "Recipes"
    assert paragraphs[0].style.name == "Title"
    headings = [p.text for p in paragraphs if p.style.name == "Heading 1"]
    assert headings == ["Apple", "Cherry"]
    xml = document.element.xml
    assert xml.count('w:type="page"') == 1


def test_word_keeps_space_before_a_link_ending_a_paragraph(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Links", "Visit [the site](https://site.example.com)")
    document = word_file(library, library.note_export("Links"), tmp_path)
    assert texts(document) == ["Visit the site"]


def test_word_lays_out_loose_lists_and_links_in_headings(
    library: Library, tmp_path: Path
) -> None:
    text = "## See [docs](https://docs.example.com)\n\n- one\n\n- two\n"
    library.save_note("Loose", text)
    document = word_file(library, library.note_export("Loose"), tmp_path)
    assert texts(document) == ["See docs", "•\tone", "•\ttwo"]
    assert links(document) == ["https://docs.example.com"]


def test_word_shrinks_pictures_in_a_table_to_the_cell(
    library: Library, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    link = library.add_image(PNG)
    library.save_note("Grid", f"| A | B |\n|---|---|\n| {link} | x |\n")
    document = word_file(library, library.note_export("Grid"), tmp_path)
    section = document.sections[0]
    page = section.page_width - section.left_margin - section.right_margin
    assert document.inline_shapes[0].width <= page // 2


def test_word_resolves_relative_links_against_notes_folder(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Rel", "[other](Other.md)")
    document = word_file(library, library.note_export("Rel"), tmp_path)
    target = (library.notes_folder() / "Other.md").resolve().as_uri()
    assert links(document) == [target]


def test_word_survives_a_list_with_a_bad_start(
    library: Library, tmp_path: Path
) -> None:
    library.save_note("Raw", '<ol start="x"><li>one</li></ol>')
    document = word_file(library, library.note_export("Raw"), tmp_path)
    assert texts(document) == ["1.	one"]
