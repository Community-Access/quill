"""Actual owner service braille queue, deterministic native-timer substitutes."""

import os
import sys
import time
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.announce.message import Announcement, Channel, Severity
from quill.core.announce.service import AnnouncementService
from quill.ui.announce_wiring import CoalescingBrailleWriter, _install_speech_and_braille


class Timer:
    def __init__(self, callback):
        self.callback = callback
        self.running = True
        self.stops = 0
        self.on_stop = lambda: None

    def IsRunning(self):
        return self.running

    def Stop(self):
        self.running = False
        self.stops += 1
        self.on_stop()

    def fire_late(self):
        self.running = False
        self.callback()  # deliberate late native callback, even after Stop


class Engine:
    def __init__(self):
        self.words = []
        self.action = lambda: None

    def announce(self, _text, **_kwargs):
        raise AssertionError("No speech is required in this braille test")

    def braille(self, text):
        self.words.append(text)
        self.action()
        return ""

    def set_braille_enabled(self, _enabled):
        pass

    def state(self):
        return SimpleNamespace(active_backend="fake", backend_name="fake")


def rig(monkeypatch):
    timers = []

    def schedule(_writer, _delay, callback):
        timer = Timer(callback)
        timers.append(timer)
        return timer

    monkeypatch.setattr(CoalescingBrailleWriter, "_default_schedule", schedule)
    service = AnnouncementService()
    engine = Engine()
    _install_speech_and_braille(service, engine, SimpleNamespace())

    def send(text, severity=Severity.INFO):
        service.announce(
            Announcement(text=text, channels=frozenset({Channel.BRAILLE}), severity=severity)
        )

    writer = next(sink._braille for sink in service._sinks if sink.channel is Channel.BRAILLE)
    return service, engine, timers, writer, send


def test_actual_owner_entry_and_exit_discard_old_pending_and_stale_callbacks(monkeypatch):
    service, engine, timers, writer, send = rig(monkeypatch)
    send("first")
    send("private pending before entry")
    before = timers[-1]
    service.set_presentation_protection(Presenting(True))
    assert before.stops == 1
    send("protected current")
    entry = timers[-1]
    send("private pending before exit")
    before.fire_late()
    assert engine.words == ["first", "protected current"]
    assert entry.IsRunning()
    service.set_presentation_protection(None)
    assert entry.stops == 1
    send("fresh after exit")
    fresh = timers[-1]
    send("fresh burst newest")
    entry.fire_late()
    assert engine.words == ["first", "protected current", "fresh after exit"]
    assert fresh.IsRunning()
    fresh.fire_late()
    assert engine.words[-1] == "fresh burst newest"
    assert all("private pending" not in text for text in engine.words)
    writer.close()


def test_sticky_warning_and_close_invalidate_any_old_callback(monkeypatch):
    service, engine, timers, writer, send = rig(monkeypatch)
    send("first")
    send("old pending")
    old = timers[-1]
    send("sticky error", Severity.ERROR)
    sticky = timers[-1]
    assert old.stops == 1
    send("routine cannot replace sticky error")
    old.fire_late()
    assert engine.words == ["first", "sticky error"]
    sticky.fire_late()
    send("fresh after sticky")
    send("queued before owner close")
    last = timers[-1]
    assert len(service._presentation_transitions._listeners) == 1
    writer.close()
    assert len(service._presentation_transitions._listeners) == 0
    assert last.stops == 1
    last.fire_late()
    service.set_presentation_protection(Presenting(True))
    send("not delivered after owner close")
    assert engine.words == ["first", "sticky error", "fresh after sticky"]


def test_transition_during_immediate_write_does_not_rearm_stale_window(monkeypatch):
    service, engine, timers, writer, send = rig(monkeypatch)
    engine.action = lambda: service.set_presentation_protection(Presenting(True))
    send("first already handed to transport")
    assert not timers
    engine.action = lambda: None
    send("fresh protected delivery")
    assert engine.words == ["first already handed to transport", "fresh protected delivery"]
    assert len(timers) == 1
    writer.close()


def test_owner_lifetime_uses_stable_event_id_and_retires_invalid_bind(monkeypatch):
    class Frame:
        def __init__(self, *, going=False, bind_fails=False):
            self.going = going
            self.bind_fails = bind_fails
            self.callback = None

        def IsBeingDeleted(self):
            return self.going

        def GetId(self):
            return 42

        def Bind(self, _event, callback):
            if self.bind_fails:
                raise RuntimeError("native peer destroyed")
            self.callback = callback

    fake_wx = SimpleNamespace(
        Window=Frame,
        EVT_WINDOW_DESTROY=object(),
        GetApp=lambda: None,
    )
    monkeypatch.setitem(sys.modules, "wx", fake_wx)

    def install(frame):
        service = AnnouncementService()
        engine = Engine()
        _install_speech_and_braille(
            service, engine, SimpleNamespace(), SimpleNamespace(frame=frame)
        )
        return service, engine

    frame = Frame()
    service, engine = install(frame)
    assert len(service._presentation_transitions._listeners) == 1

    def event(window_id):
        return SimpleNamespace(GetId=lambda: window_id, GetEventObject=object, Skip=lambda: None)

    frame.callback(event(43))
    assert len(service._presentation_transitions._listeners) == 1
    frame.callback(event(42))  # different wrapper, exact stable owner ID
    assert not service._presentation_transitions._listeners
    service.announce(Announcement(text="stale", channels=frozenset({Channel.BRAILLE})))
    assert not engine.words

    for frame in (Frame(going=True), Frame(bind_fails=True)):
        service, engine = install(frame)
        assert not service._presentation_transitions._listeners
        service.announce(Announcement(text="stale", channels=frozenset({Channel.BRAILLE})))
        assert not engine.words


def _pump_native(application, until, seconds=5.0):
    # A top-level Destroy queues native teardown; pump until the actual
    # event has retired the subscription, with the same bound as lifetime tests.
    deadline = time.monotonic() + seconds
    while not until() and time.monotonic() < deadline:
        application.Yield(True)
        time.sleep(0.01)


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native owner destruction requires wx display",
)
def test_native_owner_destruction_unsubscribes_actual_writer(wx_session_app):
    import wx

    frame = wx.Frame(None)
    service = AnnouncementService()
    _install_speech_and_braille(service, Engine(), SimpleNamespace(), SimpleNamespace(frame=frame))
    assert len(service._presentation_transitions._listeners) == 1
    frame.Destroy()
    _pump_native(wx_session_app, lambda: not service._presentation_transitions._listeners)
    assert not service._presentation_transitions._listeners


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native owner destruction requires wx display",
)
def test_child_destroy_does_not_retire_braille_owner(wx_session_app):
    import wx

    frame = wx.Frame(None)
    child = wx.Panel(frame)
    service = AnnouncementService()
    _install_speech_and_braille(service, Engine(), SimpleNamespace(), SimpleNamespace(frame=frame))
    child.Destroy()
    wx_session_app.Yield()
    assert len(service._presentation_transitions._listeners) == 1
    frame.Destroy()
    _pump_native(wx_session_app, lambda: not service._presentation_transitions._listeners)
    assert not service._presentation_transitions._listeners


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native owner destruction requires wx display",
)
@pytest.mark.parametrize("destroy_processed", [False, True])
def test_install_on_destroyed_native_owner_retires_writer(wx_session_app, destroy_processed):
    import wx

    frame = wx.Frame(None)
    frame.Destroy()
    if destroy_processed:
        _pump_native(wx_session_app, lambda: not frame)
        assert not frame
    service = AnnouncementService()
    engine = Engine()
    _install_speech_and_braille(service, engine, SimpleNamespace(), SimpleNamespace(frame=frame))
    assert not service._presentation_transitions._listeners
    service.announce(Announcement(text="stale", channels=frozenset({Channel.BRAILLE})))
    assert not engine.words


def test_transition_during_old_timer_cancellation_refuses_raw_new_write(monkeypatch):
    service, engine, timers, writer, send = rig(monkeypatch)
    send("first")
    timers[-1].on_stop = lambda: service.set_presentation_protection(Presenting(True))
    send("private stale warning", Severity.WARNING)
    assert "private stale warning" not in engine.words
    assert service.presentation_active
    send("fresh protected warning", Severity.WARNING)
    assert "fresh protected warning" in engine.words
    writer.close()
