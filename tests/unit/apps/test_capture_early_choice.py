"""Saved app files in Capture's Sources list, now that Choose app file is gone.

The owner (2026-12-14): "remove choose app file, weird." The button, its
dialog and its check went; a file row restored from a saved setup still works,
and Delete still forgets one that is left out.
"""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.capture_app_audio import CaptureAppAudio
from quill.core.capture_app_list import AppRow, merge_rows, waiting_app
from quill.core.demo_recording import SoundSource


@pytest.fixture
def window(tmp_path):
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
    host.app_find = Mock(GetValue=lambda: "")
    host.mic_track = Mock(GetValue=lambda: 1)
    host._refresh_mix_list = Mock()  # CaptureMixList's: Mix and Rehearse follows
    host._announce, host._show_selection = Mock(), Mock()
    host._task_manager = SimpleNamespace(submit=Mock())
    host._app_order_key = lambda _event: False  # CaptureAppMenu's, not under test here
    return host, path


def test_choose_app_file_is_gone():
    assert not hasattr(CaptureAppAudio, "_choose_app_file")
    assert not hasattr(CaptureAppAudio, "_include_file")


def test_independent_file_rows_keep_routes_and_reject_double_capture(window):
    host, path = window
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
    host._app_view = [2]
    host._toggle_app()
    assert host._included_apps() == tuple(row.source for row in rows)


def test_delete_only_removes_excluded_file_choices(window):
    host, path = window
    host._app_rows = [AppRow(waiting_app(str(path)), included=True)]
    host._app_view = [0]
    delete = Mock(GetKeyCode=lambda: wx.WXK_DELETE, HasAnyModifiers=lambda: False)
    host._app_key(delete)
    assert host._included_apps()
    host._toggle_app()
    host._app_key(delete)
    assert host._app_rows == []
