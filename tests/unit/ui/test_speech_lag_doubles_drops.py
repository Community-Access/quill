"""Speech that lags, doubles or drops (review findings #3435 #3446 #2713-#2716, #2719)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.announce.adapters import BrailleSink
from quill.core.announce.message import Announcement, Severity
from quill.core.announce.service import AnnouncementService
from quill.platform.windows import sr_announce
from quill.ui.announce_wiring import (
    CoalescingBrailleWriter,
    _install_sound,
    _install_speech_and_braille,
    _sound_enabled_check,
    build_announcement_service,
)


class _Clock:
    """A timer the test fires by hand, standing in for wx.CallLater."""

    def __init__(self) -> None:
        self.fn = None
        self.running = False

    def schedule(self, _delay, fn):
        self.fn = fn
        self.running = True
        return SimpleNamespace(IsRunning=lambda: self.running)

    def fire(self) -> None:
        self.running = False
        self.fn()


def _coalescer():
    shown: list[str] = []
    clock = _Clock()
    return CoalescingBrailleWriter(lambda t: shown.append(t) or "", clock.schedule), shown, clock


# -- #3446: the trace can never remove speech, and is bounded ---------------


def test_trace_write_failure_does_not_stop_the_handler(monkeypatch, tmp_path) -> None:
    spoken: list[str] = []
    monkeypatch.setattr(sr_announce, "_handler", spoken.append)
    monkeypatch.setattr(sr_announce, "_transcript_enabled", True)
    monkeypatch.setattr(sr_announce, "_transcript_path", tmp_path)  # a directory: open fails
    sr_announce.announce("hello")
    assert spoken == ["hello"]
    assert sr_announce._transcript_path is None  # disabled after one logged failure
    sr_announce.clear_transcript()


def test_in_memory_transcript_is_capped(monkeypatch) -> None:
    monkeypatch.setattr(sr_announce, "_handler", None)
    monkeypatch.setattr(sr_announce, "_transcript_enabled", True)
    monkeypatch.setattr(sr_announce, "_transcript_path", None)
    sr_announce.clear_transcript()
    for n in range(5000):
        sr_announce.capture(str(n))
    assert len(sr_announce.transcript_entries()) <= 2000
    sr_announce.clear_transcript()


# -- #2713: the transcript sink records, it does not speak ------------------


def test_service_announce_never_calls_the_speech_handler(monkeypatch) -> None:
    spoken: list[str] = []
    monkeypatch.setattr(sr_announce, "_handler", spoken.append)
    monkeypatch.setattr(sr_announce, "_transcript_enabled", True)
    monkeypatch.setattr(sr_announce, "_transcript_path", None)
    sr_announce.clear_transcript()
    service = build_announcement_service(SimpleNamespace(settings=SimpleNamespace()))
    service.announce(Announcement(text="Saved"))
    assert spoken == []
    assert "Saved" in sr_announce.transcript_entries()
    sr_announce.clear_transcript()


# -- #2714: a stale routine flush never overwrites an error or warning ------


def test_error_is_the_final_display_text_after_a_routine_burst() -> None:
    writer, shown, clock = _coalescer()
    writer("Saving...")
    writer("Progress 50%")  # pended
    writer.hold("Could not save")
    clock.fire()
    assert shown[-1] == "Could not save"


def test_routine_arriving_after_a_held_error_does_not_replace_it() -> None:
    writer, shown, clock = _coalescer()
    writer.hold("Could not save")
    writer("Saved elsewhere")
    clock.fire()
    assert shown == ["Could not save"]


def test_warning_is_written_through_not_pended() -> None:
    writer, shown, _clock = _coalescer()
    writer("Saving...")
    sink = BrailleSink(writer, immediate=writer.write_now)
    sink.deliver(Announcement(text="Low disk", severity=Severity.WARNING))
    assert shown[-1] == "Low disk"


# -- #2715: a failed hold is a failure -------------------------------------


def test_failed_hold_is_reported_not_delivered() -> None:
    sink = BrailleSink(lambda _t: "", hold=lambda _t: "Braille output failed: gone")
    try:
        sink.deliver(Announcement(text="boom", severity=Severity.ERROR))
    except RuntimeError:
        pass
    else:
        raise AssertionError("a hold that failed must raise")
    assert "failed" in sink.last_error


# -- #2716: settings are read when the message arrives ----------------------


def test_sound_disabled_events_follow_a_replaced_settings_object() -> None:
    host = SimpleNamespace(settings=SimpleNamespace(sound_events_disabled=""))
    enabled = _sound_enabled_check(host)
    assert enabled("saved")
    host.settings = SimpleNamespace(sound_events_disabled="saved")
    assert not enabled("saved")


def test_sound_sink_is_installed_even_when_sounds_start_off() -> None:
    host = SimpleNamespace(settings=SimpleNamespace(announcement_sounds_in_apps=False))
    sinks: list = []
    service = SimpleNamespace(add_sink=sinks.append)
    _install_sound(service, host)
    assert any(type(s).__name__ == "SoundSink" for s in sinks)


def test_sticky_error_decision_follows_a_replaced_settings_object(monkeypatch) -> None:
    clock = _Clock()
    monkeypatch.setattr(
        CoalescingBrailleWriter, "_default_schedule", lambda _s, d, f: clock.schedule(d, f)
    )
    shown: list[str] = []
    engine = SimpleNamespace(
        announce=lambda *a, **k: None,
        state=lambda: SimpleNamespace(active_backend="x", backend_name="x"),
        braille=lambda t: shown.append(t) or "",
        set_braille_enabled=lambda _v: None,
    )
    host = SimpleNamespace(settings=SimpleNamespace(announcement_braille_sticky_errors=True))
    service = AnnouncementService()
    _install_speech_and_braille(service, engine, host.settings, host)
    braille_sink = service._sinks[-1]

    host.settings = SimpleNamespace(announcement_braille_sticky_errors=False)
    braille_sink.deliver(Announcement(text="Could not save", severity=Severity.ERROR))
    braille_sink.deliver(Announcement(text="Later note"))  # pended, not dropped
    clock.fire()
    assert shown == ["Could not save", "Later note"]


def test_the_trace_file_never_holds_announced_words(monkeypatch, tmp_path) -> None:
    from quill.stability import redaction

    secret = "hunter2-correct-horse"
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set(redaction._KNOWN_SECRETS))
    redaction.register_secret(secret) if hasattr(redaction, "register_secret") else (
        redaction._KNOWN_SECRETS.add(secret)
    )
    trace = tmp_path / "trace.log"
    monkeypatch.setattr(sr_announce, "_handler", None)
    monkeypatch.setattr(sr_announce, "_transcript_enabled", True)
    monkeypatch.setattr(sr_announce, "_transcript_path", trace)
    sr_announce.capture(f"Key is {secret}")
    sr_announce._close_trace_handler()
    text = trace.read_text(encoding="utf-8")
    assert secret not in text
    assert "Key is" not in text  # the file holds metadata, never the words
    assert "length=" in text
    sr_announce.clear_transcript()
