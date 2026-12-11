"""QUILL Capture goes live on Studio's shared broadcast commands (2026-12-10).

The Broadcast menu and its keys, recording and broadcasting one at a time,
closing while live, and the shared commands driven through Capture's hooks.
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    yield window
    window._live = None
    window._live_starting = False
    window.frame.Close()


def _menu(window, title):
    bar = window.frame.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    return titles, bar.GetMenu(titles.index(title))


def test_the_broadcast_menu_sits_before_ai_and_help_with_studios_keys(capture):
    titles, menu = _menu(capture, "Broadcast")
    assert titles[-3:] == ["Broadcast", "AI", "Help"]
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
    assert labels == [
        "&Go live...\tCtrl+Alt+Shift+G",
        "&Show the live window",
        "&Mute everything public\tCtrl+Alt+Shift+Z",
        "S&top the live broadcast\tCtrl+Alt+Shift+E",
    ]
    assert capture.commands.get("capture.broadcast") is not None


def test_going_live_is_refused_while_recording(capture):
    capture._session = SimpleNamespace(paused=False, picture_hidden=False)
    try:
        capture.broadcast_live()
        assert capture.said[-1].startswith("Capture is recording. Stop and save first")
    finally:
        capture._session = None


def test_recording_controls_rest_while_live_and_return_after(capture):
    capture._enable_controls()
    assert capture.record_btn.IsEnabled()
    capture._live = SimpleNamespace()
    capture._enable_controls()
    assert not capture.record_btn.IsEnabled() and not capture.check_btn.IsEnabled()
    capture._live = None
    capture._enable_controls()
    assert capture.record_btn.IsEnabled()


def test_nothing_live_is_said_plainly(capture):
    capture.mute_broadcast()
    assert capture.said[-1] == "Nothing is being broadcast."
    capture.stop_broadcast()
    assert capture.said[-1] == "Nothing is being broadcast."
    capture.show_live_window()
    assert capture.said[-1] == "Nothing is being broadcast."


class _Close:
    def __init__(self, can_veto=True):
        self.can_veto, self.vetoed, self.skipped = can_veto, False, False

    def CanVeto(self):
        return self.can_veto

    def Veto(self):
        self.vetoed = True

    def Skip(self):
        self.skipped = True


def test_closing_while_live_asks_later_never_inside_the_close(capture, monkeypatch):
    """The confirm is deferred: a modal inside EVT_CLOSE can vanish on wxMSW."""
    stopped, deferred = [], []
    capture._live = SimpleNamespace(stop=lambda: stopped.append(1))
    monkeypatch.setattr(capture._wx, "CallAfter", lambda fn, *a: deferred.append((fn, a)))
    monkeypatch.setattr(
        capture, "_show_message_box", lambda *_a, **_k: pytest.fail("asked inside EVT_CLOSE")
    )
    event = _Close()
    capture._close(event)
    assert event.vetoed and not event.skipped and deferred and not stopped
    # Asked afterwards: No keeps Capture open and live.
    monkeypatch.setattr(capture, "_show_message_box", lambda *_a, **_k: wx.ID_NO)
    fn, args = deferred.pop()
    fn(*args)
    assert not stopped and capture._live is not None and not capture._closing_in_progress


def test_yes_ends_the_broadcast_and_closes(capture, monkeypatch):
    stopped, closed = [], []
    capture._live = SimpleNamespace(stop=lambda: stopped.append(1))
    monkeypatch.setattr(capture, "_show_message_box", lambda *_a, **_k: wx.ID_YES)
    assert capture._broadcast_close_confirm() == "exit"
    monkeypatch.setattr(capture.frame, "Close", lambda *_a: closed.append(1))
    capture._run_close_confirm(capture._broadcast_close_confirm)
    assert closed and capture._exit_requested
    event = _Close()
    capture._close(event)  # the re-entered close: no question, the show ends
    assert stopped == [1] and capture._live is None and event.skipped


def test_a_forced_close_while_live_still_ends_the_show(capture):
    stopped = []
    capture._live = SimpleNamespace(stop=lambda: stopped.append(1))
    event = _Close(can_veto=False)
    capture._close(event)
    assert stopped == [1] and event.skipped and not event.vetoed


def test_closing_when_not_live_asks_nothing(capture, monkeypatch):
    monkeypatch.setattr(
        capture, "_show_message_box", lambda *_a, **_k: pytest.fail("asked for nothing")
    )
    event = _Close()
    capture._close(event)
    assert event.skipped and not event.vetoed


def test_capture_keeps_its_own_settings_and_saves_to_its_folder(capture, tmp_path):
    capture._folder = tmp_path / "Recordings"
    assert capture._broadcast_file == "capture-streams.json"
    assert capture._broadcast_folder() == tmp_path / "Recordings"


def test_the_check_names_every_server(capture):
    from quill.core.streaming import (
        StreamDestination,
        StreamSettings,
        StreamSource,
        credential_name,
    )
    from quill.core.streaming_targets import target_for

    backup = StreamDestination(label="Backup", host="b.example", mount="/b")
    settings = StreamSettings(
        host="a.example",
        destinations=(backup,),
        sources=(StreamSource("microphone", "Microphone", on=True),),
    )
    results = []
    capture._check_stream(settings, "pw", lambda text, ok: results.append((text, ok)))
    text, ok = results[0]
    assert not ok and "Backup: no password is stored for this server." in text
    assert "Also live on Backup: Icecast at b.example:8000/b" in text
    key = credential_name(target_for(settings, backup))
    capture._check_stream(settings, "pw", lambda text, ok: results.append((text, ok)), {key: "x"})
    assert results[-1][1] is True
