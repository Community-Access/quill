"""Beacon's announcements follow the shared settings (#4708 row 5, #2743).

Beacon built a bare ``AnnouncementService()``: no policy from the user's
settings, no braille coalescer, every message one of two polite severities, and
an identical message spoken as often as it was sent. These tests pin the three
things the row asks for, with a fake speech engine and injected settings so no
screen reader, sound stack or settings file is involved.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.apps.beacon import announce as announce_mod
from quill.apps.beacon.announce import Announcer
from quill.core.announce.message import Channel


class _Engine:
    def __init__(self) -> None:
        self.spoken: list[tuple[str, bool]] = []
        self.brailled: list[str] = []
        self.braille_off = False

    def announce(self, text: str, *, force_speech: bool = False) -> None:
        self.spoken.append((text, force_speech))

    def can_speak(self) -> bool:
        return True

    def state(self) -> Any:
        return SimpleNamespace(active_backend="fake", backend_name="fake")

    def braille(self, text: str) -> str:
        self.brailled.append(text)
        return ""

    def braille_supported(self) -> bool:
        return True

    def set_braille_enabled(self, enabled: bool) -> None:
        self.braille_off = not enabled


class _Frame:
    def __init__(self) -> None:
        self.status: list[str] = []
        self._announcement_engine = _Engine()

    def GetStatusBar(self) -> Any:  # noqa: N802 - wx naming
        return object()

    def SetStatusText(self, text: str) -> None:  # noqa: N802 - wx naming
        self.status.append(text)


class _Settings:
    """A settings source a test can change, as another app's Preferences would."""

    def __init__(self, **fields: Any) -> None:
        self.fields = fields
        self.version = 0
        self.loads = 0

    def change(self, **fields: Any) -> None:
        self.fields.update(fields)
        self.version += 1

    def load(self) -> Any:
        self.loads += 1
        return SimpleNamespace(**self.fields)

    def stamp(self) -> object:
        return self.version


def _announcer(source: _Settings | None = None, **kwargs: Any) -> tuple[Announcer, _Engine]:
    source = source or _Settings()
    frame = _Frame()
    announcer = Announcer(frame, load_settings=source.load, settings_stamp=source.stamp, **kwargs)
    return announcer, frame._announcement_engine


def test_the_service_is_built_by_the_shared_wiring() -> None:
    announcer, engine = _announcer()
    service = announcer._service()
    channels = [sink.channel for sink in service._sinks]
    assert Channel.TRANSCRIPT in channels, "only build_announcement_service installs this"
    assert engine.braille_off, "braille is the policy's to decide, not the engine's"
    braille = next(s for s in service._sinks if s.channel is Channel.BRAILLE)
    assert type(braille._braille).__name__ == "CoalescingBrailleWriter"


def test_braille_off_in_shared_settings_is_respected() -> None:
    announcer, engine = _announcer(_Settings(announcement_braille=False))
    announcer.say("12 results")
    assert engine.spoken == [("12 results", False)]
    assert engine.brailled == []


def test_a_settings_change_applies_without_a_restart() -> None:
    source = _Settings(announcement_braille=True)
    announcer, engine = _announcer(source)
    announcer.say("12 results")
    assert engine.brailled == ["12 results"]
    source.change(announcement_braille=False)
    announcer.say("Filters: unread")
    assert engine.brailled == ["12 results"]
    assert [text for text, _ in engine.spoken] == ["12 results", "Filters: unread"]


def test_settings_are_not_reloaded_for_every_message() -> None:
    source = _Settings()
    announcer, _engine = _announcer(source)
    for n in range(5):
        announcer.say(f"{n} results")
    assert source.loads == 1


def test_an_identical_repeat_is_spoken_once(monkeypatch) -> None:
    announcer, engine = _announcer()
    announcer.say("12 results")
    announcer.say("12 results")
    announcer.say("12 results")
    assert engine.spoken == [("12 results", False)]


def test_a_repeat_after_the_window_is_spoken_again() -> None:
    announcer, engine = _announcer()
    now = [100.0]
    service = announcer._service()
    service.policy._clock = lambda: now[0]
    announcer.say("12 results")
    now[0] += announce_mod.SPEECH_REPEAT_SECONDS + 0.1
    announcer.say("12 results")
    assert len(engine.spoken) == 2


def test_different_messages_are_all_spoken() -> None:
    announcer, engine = _announcer()
    announcer.say("12 results")
    announcer.say("11 results")
    assert [text for text, _ in engine.spoken] == ["12 results", "11 results"]


def test_a_failure_interrupts_and_an_ordinary_message_does_not() -> None:
    announcer, engine = _announcer()
    announcer.say("Synced.")
    announcer.say("Auto-sync failed: offline", problem="error")
    assert engine.spoken == [("Synced.", False), ("Auto-sync failed: offline", True)]


def test_a_failure_is_never_filtered_by_verbosity() -> None:
    announcer, engine = _announcer(verbosity="minimal")
    announcer.say("12 results", "normal")
    announcer.say("Search error: bad query", "normal", problem="error")
    assert [text for text, _ in engine.spoken] == ["Search error: bad query"]


def test_fail_is_an_error_at_any_verbosity() -> None:
    announcer, engine = _announcer(verbosity="minimal")
    announcer.fail("Could not open external player")
    assert engine.spoken == [("Could not open external player", True)]


def test_a_repeated_failure_is_never_collapsed() -> None:
    announcer, engine = _announcer()
    announcer.say("Media backend unavailable", problem="error")
    announcer.say("Media backend unavailable", problem="error")
    assert len(engine.spoken) == 2


def test_interrupt_never_in_shared_settings_keeps_a_warning_polite() -> None:
    announcer, engine = _announcer(_Settings(announcement_severity_interrupt="never"))
    announcer.say("Smart collection not found", problem="warning")
    assert engine.spoken == [("Smart collection not found", False)]
