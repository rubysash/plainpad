"""Tests for plainpad.import_record."""

from pathlib import Path

from plainpad.import_record import ImportRecord


def test_round_trip_and_case_insensitive_paths(tmp_path: Path) -> None:
    source = tmp_path / "Posts" / "A.md"
    record = ImportRecord()
    record.add(source, "a")
    again = ImportRecord.from_json(record.to_json())
    assert again.note_for(source) == "a"
    assert again.note_for(tmp_path / "posts" / "a.MD") == "a"
    assert again.note_for(tmp_path / "other.md") is None


def test_to_json_keys_are_resolved_casefolded() -> None:
    record = ImportRecord()
    source = Path("Some.md")
    record.add(source, "n")
    assert list(record.to_json()) == [str(source.resolve()).casefold()]


def test_from_json_ignores_bad_data() -> None:
    for bad in (None, [], "x", {"a": 1}, {1: "a"}):
        assert ImportRecord.from_json(bad).to_json() == {}


def test_rename_note_moves_entries() -> None:
    record = ImportRecord()
    record.add(Path("a.md"), "old")
    record.add(Path("b.md"), "keep")
    record.rename_note("old", "new")
    assert record.note_for(Path("a.md")) == "new"
    assert record.note_for(Path("b.md")) == "keep"
