"""Tests for plainpad.frontmatter_backfill, on tmp_path."""

from datetime import datetime
from pathlib import Path

import pytest

from plainpad import frontmatter_backfill as backfill
from plainpad.crud import NoteStore
from plainpad.frontmatter import new_block
from plainpad.frontmatter_backfill import add_missing_frontmatter

LATER = datetime(2026, 12, 20, 9, 0, 0).astimezone()


def make_store(tmp_path: Path) -> NoteStore:
    """A NoteStore over tmp_path/notes with its trash beside it."""
    return NoteStore(tmp_path / "notes", tmp_path / "trash")


def test_backfill_adds_block_and_backs_up(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    notes = tmp_path / "notes"
    (notes / "2026-11-29_172746.md").write_bytes(b"body\n")
    (notes / "Chili.md").write_bytes(b"x\n")
    done = new_block("Done", LATER, LATER) + "y\n"
    (notes / "Done.md").write_text(done, encoding="utf-8")
    assert add_missing_frontmatter(store, tmp_path / "trash", LATER) == 2
    assert store.read("Chili").startswith('---\ntitle: "Chili"\n')
    stamp = datetime(2026, 11, 29, 17, 27, 46).astimezone()
    offset = stamp.isoformat(timespec="seconds")
    assert f"date: {offset}\n" in store.read("2026-11-29_172746")
    assert store.read("Done") == done
    backups = [p for p in (tmp_path / "trash").iterdir() if p.is_dir()]
    assert len(backups) == 1
    saved = {p.name: p.read_bytes() for p in backups[0].iterdir()}
    assert saved == {
        "Chili.md": b"x\n",
        "2026-11-29_172746.md": b"body\n",
    }


def test_backfill_second_run_changes_nothing(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    (tmp_path / "notes" / "Chili.md").write_bytes(b"x\n")
    add_missing_frontmatter(store, tmp_path / "trash", LATER)
    folders = sorted((tmp_path / "trash").iterdir())
    assert add_missing_frontmatter(store, tmp_path / "trash", LATER) == 0
    assert sorted((tmp_path / "trash").iterdir()) == folders


def test_backfill_skips_undecodable_note(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    path = tmp_path / "notes" / "Bad.md"
    path.write_bytes(b"\xff\xfe")
    assert add_missing_frontmatter(store, tmp_path / "trash", LATER) == 0
    assert path.read_bytes() == b"\xff\xfe"


def test_backfill_backup_folder_failure_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = make_store(tmp_path)
    path = tmp_path / "notes" / "Chili.md"
    path.write_bytes(b"x\n")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("read-only")

    monkeypatch.setattr(Path, "mkdir", refuse)
    assert add_missing_frontmatter(store, tmp_path / "trash", LATER) == 0
    assert path.read_bytes() == b"x\n"


def test_backfill_one_failed_write_spares_that_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = make_store(tmp_path)
    notes = tmp_path / "notes"
    (notes / "Bad.md").write_bytes(b"x\n")
    (notes / "Good.md").write_bytes(b"y\n")
    real = backfill.write_text_atomically

    def flaky(path: Path, text: str) -> None:
        if path.stem == "Bad":
            raise OSError("locked")
        real(path, text)

    monkeypatch.setattr(backfill, "write_text_atomically", flaky)
    assert add_missing_frontmatter(store, tmp_path / "trash", LATER) == 1
    assert (notes / "Bad.md").read_bytes() == b"x\n"
    assert store.read("Good").startswith("---\n")
