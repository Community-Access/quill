"""Song History commands with temporary files and deferred, synthetic task results."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import clip_library
from quill.core.radio.song_history import SongHistory, SongPlay
from quill.ui.radio import song_history_commands as commands
from quill.ui.radio import song_history_dialog as history_ui
from quill.ui.radio.station_playlist_dialog import StationPlaylistDialog


def _clip_action(tmp_path, monkeypatch, *, playlist=False):
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    song = SongPlay(title="Spring", artist="Example")
    said = []
    if playlist:
        dialog = StationPlaylistDialog.__new__(StationPlaylistDialog)
        dialog.selected = lambda: song
        dialog._station_name = "Test Station"
        send = dialog.on_clip
    else:
        dialog = history_ui.SongHistoryDialog.__new__(history_ui.SongHistoryDialog)
        dialog._selected_song = lambda: song
        dialog._current_station_name = lambda: "Test Station"
        send = dialog._on_clip
    dialog._announce = said.append
    dialog._send_to_clips = lambda text, name: commands.send_to_clip_library(None, text, name)
    return lambda: send(None), said


@pytest.mark.parametrize("playlist", [False, True])
def test_clip_write_failure_is_distinct_from_success_and_duplicate(tmp_path, monkeypatch, playlist):
    send, said = _clip_action(tmp_path, monkeypatch, playlist=playlist)
    with monkeypatch.context() as patch:
        patch.setattr(clip_library, "write_json_atomic", Mock(side_effect=OSError("private-path")))
        send()
    assert "could not" in said[0].lower() and "private-path" not in said[0]
    send()
    send()
    assert len(said) == 3 and said[1].startswith("Kept ")
    assert said[2] == "Already in the Clip Library."


@pytest.mark.parametrize("damage", ["locked", "truncated", "wrong shape", "invalid entry"])
def test_sending_a_song_keeps_unreadable_library_bytes(tmp_path, monkeypatch, damage):
    send, said = _clip_action(tmp_path, monkeypatch)
    path = tmp_path / "clip_library.json"
    original = {
        "locked": b'{"version": 1, "entries": [{"fragment": {"markup": "Earlier"}}]}',
        "truncated": b'{"entries": [',
        "wrong shape": b'{"entries": {}}',
        "invalid entry": b'{"entries": [{"fragment": null}]}',
    }[damage]
    path.write_bytes(original)
    with monkeypatch.context() as patch:
        if damage == "locked":
            read = type(path).read_text

            def locked(self, *args, **kwargs):
                if self == path:
                    raise PermissionError("locked")
                return read(self, *args, **kwargs)

            patch.setattr(type(path), "read_text", locked)
        send()
    assert path.read_bytes() == original
    assert len(said) == 1 and "could not" in said[0].lower()


@pytest.mark.parametrize("state", ["open", "closing", "modal_closed", "frame_closed"])
@pytest.mark.parametrize("failed", [False, True])
def test_queued_results_reach_only_a_live_song_history(monkeypatch, state, failed):
    modeless = state != "modal_closed"
    history = SongHistory()
    song = history.record("station", "Test", "Artist - Spring")
    tasks, pending, said = {}, [], []

    def submit(name, _work, **callbacks):
        tasks[name] = callbacks

    host = SimpleNamespace(
        _radio_song_log=history,
        _safe_mode=False,
        _announce=said.append,
        _windows=Mock() if modeless else None,
        _task_manager=SimpleNamespace(submit=submit),
        _wx=SimpleNamespace(CallAfter=lambda fn, *args: pending.append((fn, args))),
        frame=None,
        _copy_to_clipboard=Mock(),
        _show_modal_dialog=Mock(return_value=0),
    )
    if modeless:
        host._windows.activate_title.return_value = False
        host._windows.previous_key.return_value = None
    dialogs = []

    def build(self, _parent, **options):
        dialogs.append(self)
        self._closed = self._busy = False
        self._modeless = modeless
        self._title = "Song History"
        self._win = Mock()
        self._win.IsBeingDeleted.return_value = False
        self._windows = host._windows
        self._show_modal = host._show_modal_dialog
        self._announce = host._announce
        self._background = Mock()
        self._update_buttons = Mock()
        self._selected_song = lambda: song
        self._current_station_name = lambda: "Test"
        self._request_background = options["request_background"]
        self._request_facts = options["request_facts"]

    real_show = history_ui.SongHistoryDialog.show

    def show(self):
        self._on_background(None)
        self._on_song_facts(None)
        # Queue the replies before allowing the window to close.
        for name, callbacks in tasks.items():
            if failed:
                callbacks["on_failure"](name, OSError("unavailable"))
            else:
                answer = "Background" if name.endswith("background") else None
                callbacks["on_success"](name, answer)

        return real_show(self)

    monkeypatch.setattr(history_ui.SongHistoryDialog, "__init__", build)
    monkeypatch.setattr(history_ui.SongHistoryDialog, "show", show)
    monkeypatch.setattr(history_ui, "announce_surface_exit", lambda *_args: None)
    monkeypatch.setattr("quill.ui.dialog_contract.show_modeless_surface", lambda *_a, **_kw: None)
    commands.open_song_history(host)
    (dialog,) = dialogs
    if state == "frame_closed":
        dialog._on_close(Mock())
    elif state == "closing":
        dialog._win.IsBeingDeleted.return_value = True
    if state.endswith("_closed"):
        dialog._win.Destroy.assert_called_once()
    dialog._background.reset_mock()
    dialog._update_buttons.reset_mock()
    said.clear()
    assert len(pending) == 2
    for fn, args in pending:
        fn(*args)
    if state == "open":
        assert dialog._background.SetValue.call_count == 2
        dialog._update_buttons.assert_called_once()
        assert len(said) == 2
        assert dialog._background.SetFocus.called == (not failed)
    else:
        assert not dialog._background.mock_calls
        dialog._update_buttons.assert_not_called()
        assert not said
