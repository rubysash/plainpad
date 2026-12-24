"""Tests for remembering the data folder in the session settings."""

from pathlib import Path

from plainpad.gui.session import SessionMemory


def test_session_data_folder_round_trip(window, tmp_path: Path) -> None:
    memory = SessionMemory()
    assert memory.data_folder() is None
    memory.save_data_folder(tmp_path / "elsewhere")
    assert SessionMemory().data_folder() == tmp_path / "elsewhere"
    memory.save_data_folder(None)
    assert SessionMemory().data_folder() is None
