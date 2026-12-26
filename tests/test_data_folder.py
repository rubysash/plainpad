"""Tests for copying the data folder and choosing it at startup."""

from pathlib import Path

import pytest

from plainpad import data_folder
from plainpad.config import DATA_DIR
from plainpad.data_folder import (
    DataFolderError,
    StartupChoice,
    copy_data_folder,
    resolve_data_folder,
    same_folder,
)


def make_data(root: Path) -> None:
    """Fill a folder with notes, images, trash, and an index."""
    (root / "notes").mkdir(parents=True)
    (root / "notes" / "a.md").write_text("alpha\n", encoding="utf-8")
    (root / "images").mkdir()
    (root / "images" / "p.png").write_bytes(b"\x89PNG\x00\xff\x01")
    (root / "trash" / "images").mkdir(parents=True)
    (root / "trash" / "images" / "old.gif").write_bytes(b"GIF89a\x00")
    (root / "trash" / "b.md").write_text("beta\n", encoding="utf-8")
    (root / "index.json").write_text("{}", encoding="utf-8")


def test_copy_is_exact_and_verified(tmp_path: Path) -> None:
    source = tmp_path / "src"
    make_data(source)
    target = tmp_path / "dst"
    copy_data_folder(source, target)
    for path in source.rglob("*"):
        if path.is_file():
            copy = target / path.relative_to(source)
            assert copy.read_bytes() == path.read_bytes()


def test_copy_refuses_inside_or_same(tmp_path: Path) -> None:
    source = tmp_path / "src"
    make_data(source)
    inside = source / "deeper"
    with pytest.raises(DataFolderError):
        copy_data_folder(source, inside)
    with pytest.raises(DataFolderError):
        copy_data_folder(source, Path(str(source).upper()))
    assert not inside.exists()


def test_copy_refuses_nonempty_target(tmp_path: Path) -> None:
    source = tmp_path / "src"
    make_data(source)
    target = tmp_path / "dst"
    target.mkdir()
    (target / "x.txt").write_text("keep", encoding="utf-8")
    with pytest.raises(DataFolderError):
        copy_data_folder(source, target)
    assert [p.name for p in target.iterdir()] == ["x.txt"]


def test_copy_reports_first_difference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "src"
    make_data(source)
    real = data_folder.write_bytes_atomically

    def corrupt(path: Path, data: bytes) -> None:
        real(path, data + b"!" if path.name == "p.png" else data)

    monkeypatch.setattr(data_folder, "write_bytes_atomically", corrupt)
    with pytest.raises(DataFolderError, match="p.png"):
        copy_data_folder(source, tmp_path / "dst")


def test_resolve_no_saved_uses_default() -> None:
    def ask(path: Path) -> StartupChoice:
        raise AssertionError("asked")

    assert resolve_data_folder(None, ask, lambda: None, print) == DATA_DIR


def test_resolve_missing_then_retry_then_present(tmp_path: Path) -> None:
    saved = tmp_path / "gone"
    answers = []

    def ask(path: Path) -> StartupChoice:
        answers.append(path)
        make_data(saved)
        return StartupChoice.RETRY

    assert resolve_data_folder(saved, ask, lambda: None, print) == saved
    assert answers == [saved]
    assert not data_folder.is_missing(saved)


def test_resolve_use_default_not_remembered(tmp_path: Path) -> None:
    remembered: list[Path] = []
    result = resolve_data_folder(
        tmp_path / "gone",
        lambda path: StartupChoice.USE_DEFAULT,
        lambda: None,
        remembered.append,
    )
    assert result == DATA_DIR
    assert remembered == []


def test_resolve_choose_remembers(tmp_path: Path) -> None:
    chosen = tmp_path / "new"
    chosen.mkdir()
    remembered: list[Path] = []
    picks = iter([tmp_path / "other-nodata", chosen])
    (tmp_path / "other-nodata").mkdir()
    (tmp_path / "other-nodata" / "x.txt").write_text("x")
    result = resolve_data_folder(
        tmp_path / "gone",
        lambda path: StartupChoice.CHOOSE,
        lambda: next(picks),
        remembered.append,
    )
    assert result == chosen
    assert remembered == [chosen]


def test_resolve_quit_returns_none(tmp_path: Path) -> None:
    result = resolve_data_folder(
        tmp_path / "gone",
        lambda path: StartupChoice.QUIT,
        lambda: None,
        print,
    )
    assert result is None


def test_copy_keeps_empty_folders(tmp_path: Path) -> None:
    source = tmp_path / "src"
    (source / "notes").mkdir(parents=True)
    (source / "trash" / "images").mkdir(parents=True)
    target = tmp_path / "dst"
    copy_data_folder(source, target)
    assert (target / "notes").is_dir()
    assert (target / "trash" / "images").is_dir()
    assert not data_folder.is_missing(target)


def test_resolve_existing_folder_without_notes_asks(tmp_path: Path) -> None:
    saved = tmp_path / "saved"
    saved.mkdir()
    asked: list[Path] = []

    def ask(path: Path) -> StartupChoice:
        asked.append(path)
        return StartupChoice.QUIT

    assert resolve_data_folder(saved, ask, lambda: None, print) is None
    assert asked == [saved]


def test_same_folder_ignores_case_and_detours(tmp_path: Path) -> None:
    folder = tmp_path / "data"
    (folder / "notes").mkdir(parents=True)
    assert same_folder(folder, Path(str(folder / "notes" / "..").upper()))
    assert not same_folder(folder, folder / "notes")
