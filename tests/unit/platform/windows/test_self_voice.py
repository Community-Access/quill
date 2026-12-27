"""The Windows voice in each mode, with the screen-reader detection faked.

Automatic speaks only when no reader is running (by process, or by Windows'
own screen-reader flag); Always speaks in the Windows voice instead of the
reader; Never does not speak at all. The engine's live-reader bridges are
absent in the suite (tests/real_output_guard.py), so "a reader is running"
is what sr_detect says, faked here.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.platform.windows import prism_bridge, self_voice


class _Voice:
    def __init__(self) -> None:
        self.messages: list[str] = []
        self.Rate = 0

    def Speak(self, message: str, flags: int = 0) -> None:  # noqa: N802 - SAPI's name
        self.messages.append(message)

    def GetVoices(self) -> Any:  # noqa: N802 - SAPI's name
        raise RuntimeError("no voice tokens in the suite")


@pytest.fixture
def voice(monkeypatch: pytest.MonkeyPatch) -> Any:
    spoken = _Voice()
    monkeypatch.setattr(prism_bridge.sys, "platform", "win32")
    monkeypatch.setattr(prism_bridge, "_build_tts_voice", lambda: spoken)
    prism_bridge.reset_tts_engine_for_tests()
    yield spoken
    self_voice.configure(self_voice.AUTO)
    prism_bridge.flush_tts_for_tests()


def _reader(monkeypatch: pytest.MonkeyPatch, running: bool, *, flag: bool = False) -> None:
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: running)
    monkeypatch.setattr(self_voice, "screen_reader_flag", lambda: flag)


def _say(text: str) -> None:
    engine = prism_bridge.AnnouncementEngine("auto")
    engine.announce(text)
    prism_bridge.flush_tts_for_tests()


def test_automatic_speaks_with_no_screen_reader(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, False)
    self_voice.configure(self_voice.AUTO)
    _say("Paused")
    assert voice.messages == ["Paused"]


def test_automatic_never_speaks_over_a_screen_reader(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, True)
    self_voice.configure(self_voice.AUTO)
    _say("Paused")
    assert voice.messages == []


def test_automatic_respects_windows_screen_reader_flag(voice: Any, monkeypatch) -> None:
    """A reader the process list does not know (ZoomText, Dolphin) sets the flag."""
    _reader(monkeypatch, False, flag=True)
    self_voice.configure(self_voice.AUTO)
    _say("Paused")
    assert voice.messages == []


def test_always_speaks_even_with_a_reader_running(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, True, flag=True)
    self_voice.configure(self_voice.ALWAYS)
    _say("Paused")
    assert voice.messages == ["Paused"]


def test_never_is_silent_with_no_reader(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, False)
    self_voice.configure(self_voice.NEVER)
    _say("Paused")
    assert voice.messages == []


def test_a_reader_arriving_while_queued_silences_automatic(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, False)
    self_voice.configure(self_voice.AUTO)
    assert self_voice.may_speak(False) is True
    assert self_voice.may_speak(True) is False
    assert self_voice.may_speak(True, always=True) is True


def test_the_rate_is_applied_on_the_speaking_thread(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, False)
    self_voice.configure(self_voice.AUTO, "", 4)
    _say("Faster")
    assert voice.Rate == 4 and voice.messages == ["Faster"]


def test_a_sample_plays_even_with_a_reader_running(voice: Any, monkeypatch) -> None:
    _reader(monkeypatch, True)
    self_voice.configure(self_voice.AUTO)
    self_voice.speak_sample("This is how it sounds.")
    prism_bridge.flush_tts_for_tests()
    assert voice.messages == ["This is how it sounds."]


def test_modes_and_rates_read_back_safely() -> None:
    assert self_voice.normalize_mode("ALWAYS") == "always"
    assert self_voice.normalize_mode(False) == "auto"  # the old reserved default
    assert self_voice.configure("never", "", "x").rate == 0
    assert self_voice.configure("auto", "", 99).rate == 10
    assert self_voice.rate_label(0) == "0, normal"
    assert self_voice.rate_label(-4) == "-4, slower"
    self_voice.configure(self_voice.AUTO)


def test_a_key_cuts_off_the_sentence_still_playing() -> None:
    """Speak runs asynchronously and waits in steps, so a key reaches it mid-sentence."""
    import threading

    class _LongVoice:
        def __init__(self) -> None:
            self.calls: list[tuple[str, int]] = []
            self.purged = threading.Event()

        def Speak(self, text: str, flags: int) -> None:  # noqa: N802 - SAPI's name
            self.calls.append((text, flags))
            if flags & 2:
                self.purged.set()

        def WaitUntilDone(self, ms: int) -> bool:  # noqa: N802 - SAPI's name
            return self.purged.wait(ms / 1000)

    voice = _LongVoice()
    worker = threading.Thread(target=self_voice.speak, args=(voice, "A long title", 16))
    worker.start()
    self_voice.cut_off()
    worker.join(timeout=5)
    assert not worker.is_alive()
    assert voice.calls[0] == ("A long title", 16 | 1)
    assert voice.calls[-1] == ("", 2 | 1)


def test_choosing_the_default_voice_again_goes_back_to_it(monkeypatch) -> None:
    from quill.platform.windows import sapi5

    class _Token:
        def __init__(self, name: str) -> None:
            self.Id = name

    voice = _Voice()
    voice.Voice = _Token("default")

    def select(sp_voice: Any, voice_id: str = "", **_kw: Any) -> None:
        if voice_id:
            sp_voice.Voice = _Token(voice_id)

    monkeypatch.setattr(sapi5, "apply_settings", select)
    self_voice.configure(self_voice.AUTO, "other", 0)
    self_voice.apply_to(voice)
    assert voice.Voice.Id == "other"
    self_voice.configure(self_voice.AUTO, "", 0)  # Cancel after a sample, or the default chosen
    self_voice.apply_to(voice)
    assert voice.Voice.Id == "default"
    self_voice.configure(self_voice.AUTO)


def test_an_app_that_never_chose_does_not_read_the_flag(monkeypatch) -> None:
    """QUILL, Radio and Cast keep the old process-only check exactly."""
    monkeypatch.setattr(self_voice, "_choice", self_voice.VoiceChoice())
    monkeypatch.setattr(self_voice, "screen_reader_flag", lambda: True)
    assert self_voice.may_speak(False) is True
    self_voice.configure(self_voice.AUTO)
    assert self_voice.may_speak(False) is False
