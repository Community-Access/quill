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
        "&Who is listening\tCtrl+Alt+Shift+A",
        "&Hear the broadcast\tAlt+Shift+H",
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


def test_the_check_names_every_server(capture, monkeypatch):
    from quill.core.streaming import (
        StreamDestination,
        StreamSettings,
        StreamSource,
        credential_name,
    )
    from quill.core.streaming_targets import target_for

    monkeypatch.setattr(capture, "_broadcast_microphones", lambda: [("Headset", "id-1")])
    monkeypatch.setattr(capture, "_broadcast_readers", lambda: [])
    backup = StreamDestination(label="Backup", host="b.example", mount="/b")
    settings = StreamSettings(
        host="a.example",
        microphone="Headset",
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


# -- drop.md B3, G8, G10 and G3, through Capture's hooks (2026-12-11) ---------------------


def test_the_stream_starts_with_capture_s_microphone_by_name(capture, monkeypatch):
    from quill.core.streaming import StreamSettings

    monkeypatch.setattr(
        capture, "_selected_device", lambda *_a: SimpleNamespace(label="Headset", identity="x")
    )
    monkeypatch.setattr(capture, "_broadcast_microphones", lambda: [("Headset", "id-1")])
    chosen = capture._with_microphone(StreamSettings())
    assert (chosen.microphone, chosen.microphone_id) == ("Headset", "id-1")
    kept = capture._with_microphone(StreamSettings(microphone="Studio mic"))
    assert kept.microphone == "Studio mic"  # remembered, never replaced


def test_a_missing_microphone_stops_the_check_by_name(capture, monkeypatch):
    from quill.core.streaming import StreamSettings, StreamSource

    monkeypatch.setattr(capture, "_broadcast_microphones", lambda: [("Laptop mic", "id-2")])
    monkeypatch.setattr(capture, "_broadcast_readers", lambda: [("nvda.exe", 10)])
    settings = StreamSettings(
        host="a.example",
        microphone="Headset",
        sources=(StreamSource("microphone", "Microphone", on=True),),
    )
    results = []
    capture._check_stream(settings, "pw", lambda text, ok: results.append((text, ok)))
    text, ok = results[0]
    assert not ok
    assert "Stop: The microphone Headset is not connected." in text
    assert "Screen reader: kept out." in text


def test_the_stream_microphone_is_the_named_device_with_capture_s_options(capture, monkeypatch):
    from quill.core.demo_recording import SoundSource
    from quill.core.streaming import StreamSettings

    monkeypatch.setattr(
        capture, "_capture_mic_options", lambda: {"channel_mode": "1"}, raising=False
    )
    mic = SoundSource("microphone", "Microphone", "microphone", enabled=True)
    source = capture._microphone_source(
        mic, StreamSettings(microphone="Headset", microphone_id="id-1")
    )
    assert (source.device, source.endpoint_id, source.channel_mode) == ("Headset", "id-1", "1")


def test_who_is_listening_asks_every_live_server_and_says_the_total(capture, monkeypatch):
    from quill.core.streaming import StreamSettings
    from quill.core.streaming_listeners import ListenerCount
    from quill.platform.windows import live_listeners

    asked = []

    def fetch(target, name):
        asked.append(target.host)
        return ListenerCount(name, 2)

    monkeypatch.setattr(live_listeners, "fetch_listeners", fetch)
    monkeypatch.setattr(
        capture._task_manager,
        "submit",
        lambda _label, work, on_success, **_k: on_success(None, work()),
    )
    capture._live = SimpleNamespace(
        connections=[
            SimpleNamespace(settings=StreamSettings(host="a.example"), name="Main", ended=""),
            SimpleNamespace(settings=StreamSettings(host="b.example"), name="Backup", ended=""),
            SimpleNamespace(settings=StreamSettings(host="c.example"), name="Gone", ended="x"),
        ]
    )
    capture.who_is_listening()
    assert asked == ["a.example", "b.example"]
    assert capture.said[-1] == "4 listeners in all: Main 2; Backup 2."


def test_hear_the_broadcast_toggles_the_chosen_output(capture, monkeypatch):
    from quill.core.streaming import StreamSettings

    ran = []
    monkeypatch.setattr(  # the device opens on a worker; run it here
        capture._task_manager,
        "submit",
        lambda label, work, on_success, **_k: (ran.append(label), on_success(None, work())),
    )

    class _Live:
        settings = StreamSettings(monitor_device="Headphones")
        monitoring = ""

        def set_monitor(self, device):
            self.monitoring = device
            return ""

    capture._live = live = _Live()
    capture.hear_broadcast()
    assert live.monitoring == "Headphones"
    assert capture.said[-1] == "Hearing the broadcast on Headphones."
    capture.hear_broadcast()
    assert live.monitoring == "" and capture.said[-1] == "Stopped hearing the broadcast."
    assert ran == ["Hear the broadcast", "Hear the broadcast"]  # never on the UI thread
    capture.said.clear()
    capture.hear_broadcast(from_button=True)  # the button's new label is what is heard
    assert live.monitoring == "Headphones" and capture.said == []


def test_who_is_listening_asks_once_at_a_time_and_says_no_listeners_yet(capture, monkeypatch):
    from quill.core.streaming import StreamSettings
    from quill.core.streaming_listeners import ListenerCount
    from quill.platform.windows import live_listeners

    pending = []
    monkeypatch.setattr(live_listeners, "fetch_listeners", lambda t, n: ListenerCount(n, 0))
    monkeypatch.setattr(
        capture._task_manager,
        "submit",
        lambda _label, work, on_success, **_k: pending.append((work, on_success)),
    )
    capture._live = SimpleNamespace(
        connections=[SimpleNamespace(settings=StreamSettings(host="a"), name="Main", ended="")]
    )
    capture.who_is_listening()
    capture.who_is_listening()  # pressed again while the first is still asking
    assert len(pending) == 1
    assert capture.frame.GetStatusBar().GetStatusText().startswith("Asking who is listening")
    work, on_success = pending[0]
    on_success(None, work())
    assert capture.said[-1] == "No listeners yet."
    capture.who_is_listening()
    assert len(pending) == 2  # free to ask again


def test_hear_the_broadcast_without_a_chosen_output_says_where_to_choose(capture):
    from quill.core.streaming import StreamSettings

    capture._live = SimpleNamespace(
        settings=StreamSettings(), set_monitor=lambda d: "", monitoring=""
    )
    capture.hear_broadcast()
    assert capture.said[-1].startswith("Choose your headphones under Hear the broadcast on")


def test_while_live_a_recovery_is_spoken_and_a_title_is_not(capture):
    """Review finding 1: a fault that was said must have its end said too."""
    capture._live = SimpleNamespace()
    capture.said.clear()
    capture._stream_event("Microphone has sound again.", False)
    capture._stream_event("System sound is back for listeners.", False)
    capture._stream_event("Artist - Song", False)
    assert capture.said == ["Microphone has sound again.", "System sound is back for listeners."]
