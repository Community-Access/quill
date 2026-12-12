"""Drive Capture's app file command, confirmation and status without a display."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.capture_app_audio import CaptureAppAudio, CaptureWhatsRecorded
from quill.core.capture_app_list import AppRow, merge_rows, waiting_app
from quill.core.demo_recording import SoundSource


@pytest.fixture
def window(tmp_path, monkeypatch):
    path = tmp_path / "Player.exe"
    path.write_bytes(b"synthetic")
    host = CaptureAppAudio()
    host.frame = Mock()
    host._app_rows, host._app_view, host._capture_muted = [], [], set()
    host._devices_closed = host._busy = False
    host._session = None
    host.system_audio = Mock(GetValue=lambda: False)
    host.app_audio = Mock(GetFirstSelected=lambda: 0)
    host.app_filter = Mock(GetSelection=lambda: 0, IsEnabled=lambda: True)
    host.mic_track = Mock(GetValue=lambda: 1)
    host.app_level, host.app_track, host.app_start_muted = Mock(), Mock(), Mock()
    host._announce, host._show_selection = Mock(), Mock()
    host._show_modal_dialog = Mock(return_value=wx.ID_OK)
    host._show_message_box = Mock(return_value=wx.YES)
    host._task_manager = SimpleNamespace(
        submit=lambda name, worker, **kw: kw["on_success"](None, worker())
    )
    dialog = Mock(GetPath=lambda: str(path))
    monkeypatch.setattr(wx, "FileDialog", Mock(return_value=dialog))
    return host, path, dialog


def test_choose_before_playback_refresh_mute_and_leave_out(window):
    host, path, dialog = window
    host._choose_app_file(None)
    dialog.Destroy.assert_called_once()
    assert host._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    host.app_audio.SetFocus.assert_called_once()
    source = replace(waiting_app(str(path)), track=2)
    assert host._included_apps() == (source,)
    host._choose_app_file(None)
    assert len(host._app_rows) == 1
    host.app_start_muted.GetValue.return_value = True
    host._show_selection.reset_mock()
    host._start_muted_changed(None)
    host._show_selection.assert_called_once()
    host._app_rows_refreshed([], set())
    assert host._cells(0)[1:] == ("Muted", "100%", "", "Waiting")
    request = SimpleNamespace(
        mode="audio",
        system_audio=False,
        microphone=False,
        application_audio=host._included_apps(),
        muted_source_ids=host._capture_muted,
    )
    assert CaptureWhatsRecorded._planned_states(request)[0].state == "muted"
    host._toggle_app()
    assert not host._capture_muted and not host._included_apps()


@pytest.mark.parametrize("answer", [wx.NO, wx.CANCEL])
def test_no_implicit_consent(window, answer):
    host, _, _ = window
    host._show_message_box.return_value = answer
    host._choose_app_file(None)
    assert not host._included_apps()


def test_system_mix_cannot_also_select_files(window):
    host, _, _ = window
    host.system_audio.GetValue = lambda: True
    host._choose_app_file(None)
    host._show_modal_dialog.assert_not_called()
    assert not host._included_apps()


def test_independent_file_rows_keep_routes_and_reject_double_capture(window):
    host, path, _ = window
    other = path.parent / "Other.exe"
    other.write_bytes(b"second")
    first = replace(waiting_app(str(path)), level_db=-6.0, track=5, pan=-30)
    rows = [AppRow(first, included=True), AppRow(waiting_app(str(other)), included=True)]
    live = SoundSource(
        "application",
        "Player",
        "app-30",
        True,
        process_name="player.exe",
        process_id=30,
        process_created=1.0,
    )
    host._app_rows = merge_rows(rows, [live], {30})
    assert host._app_rows == [*rows, AppRow(live, playing=True)]
    assert host._app_rows[0].key != host._app_rows[1].key
    host._app_view = [2]
    host._toggle_app()
    assert host._included_apps() == tuple(row.source for row in rows)


def test_pending_file_check_cannot_apply_after_close_or_new_choice(window):
    host, path, _ = window
    host._task_manager.submit = Mock()
    host._choose_app_file(None)
    old = host._task_manager.submit.call_args.kwargs["on_success"]
    host._choose_app_file(None)
    current = host._task_manager.submit.call_args.kwargs["on_success"]
    source = waiting_app(str(path))
    old(None, source)
    host._devices_closed = True
    current(None, source)
    host._show_message_box.assert_not_called()
    assert not host._included_apps()


def test_choose_updated_app_after_explicit_exclusion(window):
    host, path, _ = window
    host._choose_app_file(None)
    original = host._included_apps()
    path.write_bytes(b"updated placeholder")
    host._choose_app_file(None)
    assert host._included_apps() == original
    host._toggle_app()
    host._choose_app_file(None)
    assert len(host._app_rows) == 1
    assert host._included_apps() != original
    assert host._included_apps()[0].source_id == waiting_app(str(path)).source_id


def test_delete_only_removes_excluded_file_choices(window):
    host, path, _ = window
    host._choose_app_file(None)
    path.unlink()
    delete = Mock(GetKeyCode=lambda: wx.WXK_DELETE, HasAnyModifiers=lambda: False)
    host._app_key(delete)
    assert host._included_apps()
    host._toggle_app()
    host._app_key(delete)
    assert host._app_rows == []
