"""Tests for the data folder setting and Settings > Data Folder."""

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from plainpad.gui import data_folder_commands
from plainpad.gui.data_folder_commands import DataFolderCommands
from plainpad.gui.data_folder_dialog import DataFolderDialog
from plainpad.gui.main_window import MainWindow
from plainpad.gui.session import SessionMemory
from tests.gui_support import RecordingLauncher, answer_yes


class Spy:
    """Records restarts, messages, and the answer to a Yes/No."""

    def __init__(self) -> None:
        self.restarts = 0
        self.messages: list[str] = []


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> Spy:
    """Stand-ins so no modal box opens."""
    spy = Spy()
    monkeypatch.setattr(
        QMessageBox, "warning",
        lambda _parent, _title, text: spy.messages.append(text),
    )
    monkeypatch.setattr(QMessageBox, "exec", lambda _self: 0)
    monkeypatch.setattr(data_folder_commands, "confirm", answer_yes)
    return spy


def commands(window: MainWindow, spy: Spy) -> DataFolderCommands:
    """Commands over the window's library with a recording restart."""
    def restart() -> None:
        spy.restarts += 1

    return DataFolderCommands(
        window._library, window._tabs, SessionMemory(),
        RecordingLauncher(), window, restart,
    )


def test_session_data_folder_round_trip(window, tmp_path: Path) -> None:
    memory = SessionMemory()
    assert memory.data_folder() is None
    memory.save_data_folder(tmp_path / "elsewhere")
    assert SessionMemory().data_folder() == tmp_path / "elsewhere"
    memory.save_data_folder(None)
    assert SessionMemory().data_folder() is None


def test_move_copies_saves_setting_and_restarts(
    window, tmp_path: Path, spy: Spy
) -> None:
    window._library.save_note("hello", "hi")
    target = tmp_path / "moved"
    assert commands(window, spy).move_to(target)
    assert (target / "notes" / "hello.md").is_file()
    assert SessionMemory().data_folder() == target
    assert spy.restarts == 1
    assert (tmp_path / "data" / "notes" / "hello.md").is_file()


def test_move_to_nonempty_folder_refused(
    window, tmp_path: Path, spy: Spy
) -> None:
    target = tmp_path / "full"
    target.mkdir()
    (target / "x.txt").write_text("x")
    assert not commands(window, spy).move_to(target)
    assert spy.restarts == 0 and spy.messages
    assert SessionMemory().data_folder() is None


def test_move_inside_current_folder_refused(
    window, tmp_path: Path, spy: Spy
) -> None:
    inside = tmp_path / "data" / "notes" / "sub"
    assert not commands(window, spy).move_to(inside)
    assert spy.restarts == 0 and spy.messages
    assert SessionMemory().data_folder() is None


def test_use_existing_requires_data_or_confirmation(
    window, tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch
) -> None:
    cmd = commands(window, spy)
    full = tmp_path / "full"
    full.mkdir()
    (full / "x.txt").write_text("x")
    assert not cmd.use_existing(full)
    assert spy.restarts == 0
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(data_folder_commands, "confirm", lambda *a: False)
    assert not cmd.use_existing(empty)
    monkeypatch.setattr(data_folder_commands, "confirm", answer_yes)
    assert cmd.use_existing(empty)
    assert SessionMemory().data_folder() == empty
    assert spy.restarts == 1
    other = tmp_path / "other"
    (other / "notes").mkdir(parents=True)
    assert cmd.use_existing(other)
    assert SessionMemory().data_folder() == other


def test_reset_to_default_clears_setting(
    window, tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch
) -> None:
    default = tmp_path / "default"
    (default / "notes").mkdir(parents=True)
    SessionMemory().save_data_folder(Path("somewhere"))
    monkeypatch.setattr(data_folder_commands, "DATA_DIR", default)
    assert commands(window, spy).reset_to_default()
    assert SessionMemory().data_folder() is None
    assert spy.restarts == 1


def test_unsaved_changes_refuse(
    window, tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(window._tabs, "has_unsaved_changes", lambda: True)
    assert not commands(window, spy).move_to(tmp_path / "new")
    assert spy.restarts == 0 and spy.messages


def test_dialog_signals_and_default_state(window, tmp_path: Path, qtbot):
    dialog = DataFolderDialog(window, tmp_path, True)
    assert not dialog.reset_button.isEnabled()
    with qtbot.waitSignal(dialog.move_requested):
        dialog.move_button.click()
    with qtbot.waitSignal(dialog.show_requested):
        dialog.show_button.click()
    assert DataFolderDialog(window, tmp_path, False).reset_button.isEnabled()


def test_data_folder_menu_item_in_settings(window) -> None:
    settings = next(
        a.menu() for a in window.menuBar().actions()
        if a.text() == "&Settings"
    )
    texts = [a.text() for a in settings.actions()]
    assert texts[0] == "&Data Folder..."
    assert texts.index("&Data Folder...") < texts.index("&Theme")


def test_menu_action_opens_dialog(
    window, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[bool] = []
    monkeypatch.setattr(
        DataFolderDialog, "exec", lambda _self: opened.append(True)
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: "")
    window._actions.data_folder.trigger()
    assert opened


def test_use_existing_empty_or_index_only_folder_gets_notes_dir(
    window, tmp_path: Path, spy: Spy
) -> None:
    cmd = commands(window, spy)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert cmd.use_existing(empty)
    assert (empty / "notes").is_dir()
    index_only = tmp_path / "index_only"
    index_only.mkdir()
    (index_only / "index.json").write_text("{}")
    assert cmd.use_existing(index_only)
    assert (index_only / "notes").is_dir()


def test_restart_failure_tells_the_user_then_closes(
    window, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plainpad.gui import restart

    shown: list[str] = []
    closed: list[bool] = []
    monkeypatch.setattr(
        restart.QProcess, "startDetached", lambda *args: False)
    monkeypatch.setattr(
        QMessageBox, "warning",
        lambda _parent, _title, text: shown.append(text))
    monkeypatch.setattr(window, "close", lambda: closed.append(True))
    restart.restart_application(window)
    assert shown == [restart.RESTART_FAILED_TEXT]
    assert closed == [True]


def test_restart_success_closes_without_a_message(
    window, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plainpad.gui import restart

    shown: list[str] = []
    closed: list[bool] = []
    monkeypatch.setattr(restart.QProcess, "startDetached", lambda *a: True)
    monkeypatch.setattr(
        QMessageBox, "warning", lambda *args: shown.append("x"))
    monkeypatch.setattr(window, "close", lambda: closed.append(True))
    restart.restart_application(window)
    assert shown == [] and closed == [True]


def test_use_existing_on_current_folder_says_in_use(
    window, tmp_path: Path, spy: Spy
) -> None:
    # The same folder spelled with other case and a detour.
    current = tmp_path / "data"
    spelled = Path(str(current / "notes" / "..").upper())
    assert not commands(window, spy).use_existing(spelled)
    assert spy.messages == [data_folder_commands.DATA_FOLDER_IN_USE_TEXT]
    assert spy.restarts == 0
    assert SessionMemory().data_folder() is None


def test_reset_to_default_on_default_does_nothing(
    window, tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch
) -> None:
    SessionMemory().save_data_folder(tmp_path / "data")
    spelled = Path(str(tmp_path / "data" / "images" / "..").upper())
    monkeypatch.setattr(data_folder_commands, "DATA_DIR", spelled)
    assert not commands(window, spy).reset_to_default()
    assert spy.restarts == 0 and spy.messages == []
    assert SessionMemory().data_folder() == tmp_path / "data"


def test_dialog_knows_default_folder_in_other_spelling(
    window, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reset_enabled: list[bool] = []

    def record(dialog: DataFolderDialog) -> int:
        reset_enabled.append(dialog.reset_button.isEnabled())
        return 0

    spelled = Path(str(tmp_path / "data" / "notes" / "..").upper())
    monkeypatch.setattr(data_folder_commands, "DATA_DIR", spelled)
    monkeypatch.setattr(DataFolderDialog, "exec", record)
    commands(window, Spy()).open_dialog()
    assert reset_enabled == [False]


def test_restart_starts_this_program_detached_with_its_arguments(
    window, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sys

    from plainpad.gui import restart

    started: list[tuple] = []
    warned: list[tuple[str, str]] = []

    def start(*args: object) -> bool:
        started.append(args)
        return False

    monkeypatch.setattr(restart.QProcess, "startDetached", start)
    monkeypatch.setattr(
        sys, "orig_argv", [sys.executable, "-m", "plainpad"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        QMessageBox, "warning",
        lambda _parent, title, text: warned.append((title, text)))
    monkeypatch.setattr(window, "close", lambda: None)
    restart.restart_application(window)
    assert len(started) == 1
    program, arguments, folder = started[0]
    assert program == sys.executable
    assert arguments == ["-m", "plainpad"]
    assert Path(folder) == tmp_path
    assert warned == [
        (restart.RESTART_FAILED_TITLE, restart.RESTART_FAILED_TEXT)
    ]


def test_move_with_failing_copy_keeps_setting_and_says_why(
    window, tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plainpad import data_folder

    window._library.save_note("hello", "hi")
    SessionMemory().save_data_folder(tmp_path / "data")

    def full_disk(_path: Path, _data: bytes) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(data_folder, "write_bytes_atomically", full_disk)
    assert not commands(window, spy).move_to(tmp_path / "moved")
    assert SessionMemory().data_folder() == tmp_path / "data"
    assert spy.restarts == 0
    assert spy.messages == [
        data_folder_commands.DATA_FOLDER_COPY_FAILED_TEMPLATE.format(
            error=OSError("disk full"))
    ]
    assert (tmp_path / "data" / "notes" / "hello.md").is_file()
