"""Process with Auphonic in Quill Converter, from Studio, Radio and Cast (#2189).

Each app's real command handler, with the hand-over's launcher and beta switch
faked: no app is started, nothing modal opens and no network is touched.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import auphonic_handoff as handoff
from quill.core.radio.recording import RecordingSettings
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.ui.radio import recordings_auphonic, recordings_marks  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def _app():
    return shared_wx_app()


class _Launcher:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def __call__(self, app_key: str, *, extra_args: tuple[str, ...]) -> bool:
        self.calls.append((app_key, extra_args))
        return True


@pytest.fixture
def launcher(monkeypatch: pytest.MonkeyPatch) -> _Launcher:
    """The hand-over adapter, faked: beta on, and a launcher that only records."""
    fake = _Launcher()
    monkeypatch.setattr(handoff, "_launch", fake)
    monkeypatch.setattr(handoff, "beta_enabled", lambda: True)
    return fake


def _file(folder: Path, name: str) -> Path:
    path = folder / name
    path.write_bytes(b"\xff" * 2048)
    return path


# -- QUILL Studio ----------------------------------------------------------------- #


def _studio(monkeypatch: pytest.MonkeyPatch, picked: list[Path], *, safe: bool = False) -> Any:
    from quill.ui import wordpress_listen_dialogs as ldlg

    asked: list[dict[str, Any]] = []

    def pick_files(_parent: Any, _show: Any, **kwargs: Any) -> list[Path]:
        asked.append(kwargs)
        return picked

    monkeypatch.setattr(ldlg, "pick_files", pick_files)
    said: list[str] = []
    return SimpleNamespace(
        frame=None,
        _safe_mode=safe,
        _announce=said.append,
        _show_modal_dialog=lambda *_a: 0,
        _selected_book=lambda: None,
        said=said,
        asked=asked,
    )


def test_studio_hands_the_chosen_finished_files_to_the_converter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, launcher: _Launcher
) -> None:
    from quill.apps.studio import StudioAppFrame

    mix = _file(tmp_path, "Episode 12 mix.wav")
    app = _studio(monkeypatch, [mix])
    assert StudioAppFrame.process_with_auphonic(app) is True
    assert launcher.calls == [("converter", (str(mix.resolve()),))]
    assert len(app.said) == 1 and "Nothing has been uploaded" in app.said[0]
    assert app.asked[0]["wildcard"] == handoff.wildcard()


def test_studio_cancelling_the_picker_sends_and_says_nothing(
    monkeypatch: pytest.MonkeyPatch, launcher: _Launcher
) -> None:
    from quill.apps.studio import StudioAppFrame

    app = _studio(monkeypatch, [])
    assert StudioAppFrame.process_with_auphonic(app) is False
    assert launcher.calls == [] and app.said == []


def test_studio_declines_in_safe_mode_before_the_picker_opens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, launcher: _Launcher
) -> None:
    from quill.apps.studio import StudioAppFrame

    app = _studio(monkeypatch, [_file(tmp_path, "a.wav")], safe=True)
    assert StudioAppFrame.process_with_auphonic(app) is False
    assert app.said == [handoff.SAFE_MODE]
    assert app.asked == [] and launcher.calls == []


def test_studio_declines_while_auphonic_beta_is_off_and_says_how_to_turn_it_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, launcher: _Launcher
) -> None:
    from quill.apps.studio import StudioAppFrame

    monkeypatch.setattr(handoff, "beta_enabled", lambda: False)
    app = _studio(monkeypatch, [_file(tmp_path, "a.wav")])
    assert StudioAppFrame.process_with_auphonic(app) is False
    assert app.said == [handoff.BETA_OFF]
    assert app.asked == [] and launcher.calls == []


def test_studio_menu_row_shows_the_bound_key_and_follows_a_rebinding() -> None:
    from quill.apps import studio_auphonic

    def app(binding: str) -> Any:
        return SimpleNamespace(
            _menu_label=lambda title, _command: f"{title}\t{binding}" if binding else title
        )

    label, help_text = studio_auphonic.menu_row(app(handoff.CHORD))
    assert label == f"{studio_auphonic.MENU_LABEL}\t{handoff.CHORD}"
    assert "nothing is uploaded" in help_text
    assert studio_auphonic.menu_row(app("Ctrl+F2"))[0].endswith("\tCtrl+F2")


def test_the_literal_command_rows_name_the_shared_command_ids() -> None:
    from quill.apps import studio_auphonic

    assert studio_auphonic.COMMAND_ROW[0] == handoff.STUDIO_COMMAND
    assert recordings_auphonic.COMMAND_ROW[0] == handoff.RADIO_COMMAND
    assert studio_auphonic.COMMAND_ROW[1] == recordings_auphonic.COMMAND_ROW[1]
    assert studio_auphonic.COMMAND_ROW[1].startswith(handoff.MENU_TITLE)


# -- QUILL Cast ------------------------------------------------------------------- #


def _cast(episodes: list[Any], *, safe: bool = False) -> Any:
    said: list[str] = []
    rows = [(index, object(), episode) for index, episode in enumerate(episodes)]
    return SimpleNamespace(
        _safe_mode=safe,
        _announce=said.append,
        _content_is_list=lambda: True,
        _selected_rows=lambda: rows,
        _selected_episode=lambda: (object(), episodes[0]) if episodes else None,
        said=said,
    )


def _episode(title: str, path: Path | None) -> Any:
    return SimpleNamespace(title=title, downloaded_path=str(path) if path else "")


def test_cast_hands_the_selected_downloaded_episodes_in_list_order(
    tmp_path: Path, launcher: _Launcher
) -> None:
    from quill.apps.podcasts_file_commands import CastFileCommandsMixin

    first, second = _file(tmp_path, "one.mp3"), _file(tmp_path, "two.m4a")
    host = _cast([_episode("One", first), _episode("Two", second)])
    assert CastFileCommandsMixin.podcast_process_with_auphonic(host) is True
    assert launcher.calls == [("converter", (str(first.resolve()), str(second.resolve())))]
    assert len(host.said) == 1 and "asks before every upload" in host.said[0]


def test_cast_an_episode_that_is_not_downloaded_sends_nothing(
    tmp_path: Path, launcher: _Launcher
) -> None:
    from quill.apps.podcasts_file_commands import CastFileCommandsMixin

    host = _cast([_episode("One", _file(tmp_path, "one.mp3")), _episode("Streamed", None)])
    assert CastFileCommandsMixin.podcast_process_with_auphonic(host) is False
    assert launcher.calls == []
    assert host.said == ["Streamed is not downloaded, so nothing was sent; download it first."]


def test_cast_with_no_episode_selected_says_so(launcher: _Launcher) -> None:
    from quill.apps.podcasts_file_commands import CastFileCommandsMixin
    from quill.ui.podcasts.auphonic_handoff import NO_EPISODE

    host = _cast([])
    assert CastFileCommandsMixin.podcast_process_with_auphonic(host) is False
    assert host.said == [NO_EPISODE] and launcher.calls == []


def test_cast_declines_in_safe_mode(tmp_path: Path, launcher: _Launcher) -> None:
    from quill.apps.podcasts_file_commands import CastFileCommandsMixin

    host = _cast([_episode("One", _file(tmp_path, "one.mp3"))], safe=True)
    assert CastFileCommandsMixin.podcast_process_with_auphonic(host) is False
    assert host.said == [handoff.SAFE_MODE] and launcher.calls == []


def test_cast_declines_while_auphonic_beta_is_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, launcher: _Launcher
) -> None:
    from quill.apps.podcasts_file_commands import CastFileCommandsMixin

    monkeypatch.setattr(handoff, "beta_enabled", lambda: False)
    host = _cast([_episode("One", _file(tmp_path, "one.mp3"))])
    assert CastFileCommandsMixin.podcast_process_with_auphonic(host) is False
    assert host.said == [handoff.BETA_OFF] and launcher.calls == []


def test_cast_registers_the_command_for_the_palette() -> None:
    from quill.apps.podcasts_file_commands import CAST_FILE_COMMANDS

    rows = {command_id: handler for command_id, _title, handler in CAST_FILE_COMMANDS}
    assert rows[handoff.CAST_COMMAND] == "podcast_process_with_auphonic"


# -- Quill Radio's Recordings window ---------------------------------------------- #


def _key(code: int, *, ctrl: bool = False, alt: bool = False, shift: bool = False) -> Any:
    skipped: list[bool] = []
    return SimpleNamespace(
        GetKeyCode=lambda: code,
        ControlDown=lambda: ctrl,
        ShiftDown=lambda: shift,
        AltDown=lambda: alt,
        HasAnyModifiers=lambda: ctrl or shift or alt,
        Skip=lambda: skipped.append(True),
        skipped=skipped,
    )


@pytest.fixture
def recordings(tmp_path: Path):
    from quill.ui.radio.recordings_manager_dialog import RecordingsManagerDialog

    for index in range(3):
        (tmp_path / f"Show {index}.mp3").write_bytes(b"\xff" * 2048)
    said: list[str] = []
    host = SimpleNamespace(_task_manager=None, _safe_mode=False)
    dialog = RecordingsManagerDialog(
        None,
        recorder=SimpleNamespace(active_jobs=lambda: [], is_recording=False),
        settings=RecordingSettings(destination_root=str(tmp_path)),
        scheduler=SimpleNamespace(entries=[]),
        controller=SimpleNamespace(state=SimpleNamespace(station=None, state=None)),
        announce_cb=said.append,
        app_host=host,
    )
    dialog._timer.Stop()
    dialog.said, dialog.host = said, host
    yield dialog
    dialog._timer.Stop()
    dialog._win.Destroy()


def _select_row(dialog: Any, row: int) -> None:
    for other in range(dialog._list.GetItemCount()):
        dialog._list.Select(other, False)
    dialog._list.Select(row)
    dialog._list.Focus(row)


def test_radio_key_in_the_list_hands_the_selected_recording(
    recordings: Any, launcher: _Launcher
) -> None:
    _select_row(recordings, 1)
    before = len(recordings.said)
    event = _key(ord("Q"), alt=True, shift=True)
    recordings_marks.on_key(recordings, event)
    assert event.skipped == []
    assert launcher.calls == [("converter", (str(recordings._entries[1].path.resolve()),))]
    new = recordings.said[before:]
    assert len(new) == 1 and "Nothing has been uploaded" in new[0]


def test_radio_other_keys_are_left_alone(recordings: Any, launcher: _Launcher) -> None:
    _select_row(recordings, 0)
    for event in (_key(ord("Q")), _key(ord("Q"), ctrl=True, alt=True, shift=True)):
        recordings_marks.on_key(recordings, event)
        assert event.skipped == [True]
    assert launcher.calls == []


def test_radio_marked_recordings_go_together_in_list_order(
    recordings: Any, launcher: _Launcher
) -> None:
    for row in (0, 2):
        _select_row(recordings, row)
        recordings_marks.toggle_selected(recordings)
    assert recordings_auphonic.send(recordings) is True
    wanted = tuple(str(recordings._entries[row].path.resolve()) for row in (0, 2))
    assert launcher.calls == [("converter", wanted)]
    assert "track order" in recordings.said[-1]


def test_radio_declines_in_safe_mode_and_while_beta_is_off(
    recordings: Any, launcher: _Launcher, monkeypatch: pytest.MonkeyPatch
) -> None:
    _select_row(recordings, 0)
    recordings.host._safe_mode = True
    assert recordings_auphonic.send(recordings) is False
    assert recordings.said[-1] == handoff.SAFE_MODE
    recordings.host._safe_mode = False
    monkeypatch.setattr(handoff, "beta_enabled", lambda: False)
    assert recordings_auphonic.send(recordings) is False
    assert recordings.said[-1] == handoff.BETA_OFF
    assert launcher.calls == []


def test_radio_row_label_shows_the_bound_key_and_follows_a_rebinding(recordings: Any) -> None:
    assert recordings_auphonic.menu_label(recordings).endswith(f"\t{handoff.CHORD}")
    recordings.host.keymap = {handoff.RADIO_COMMAND: "Ctrl+Alt+8"}
    assert recordings_auphonic.menu_label(recordings).endswith("\tCtrl+Alt+8")
    assert recordings_auphonic.is_key(recordings, _key(ord("8"), ctrl=True, alt=True))
    assert not recordings_auphonic.is_key(recordings, _key(ord("Q"), alt=True, shift=True))
    recordings.host.keymap = {handoff.RADIO_COMMAND: ""}
    assert recordings_auphonic.menu_label(recordings) == recordings_auphonic.MENU_TITLE
    assert not recordings_auphonic.is_key(recordings, _key(ord("Q"), alt=True, shift=True))
