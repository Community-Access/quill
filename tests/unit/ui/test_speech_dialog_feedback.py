"""What the speech dialogs say, and when (#4705 rows 20, 24, 25).

- The pronunciation entry list reads an SSML entry as its plain fallback, not
  its markup.
- The speech player's Play after Stop starts only when it really can, and its
  status says what actually happened.
- The SSML Builder speaks a validity *change* once typing pauses, never on
  every keystroke, and never what the dialog opened with.
"""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.speech.pronunciation import (  # noqa: E402
    PronunciationDictionary,
    PronunciationEntry,
)
from quill.ui.pronunciation_dictionary_dialog import PronunciationDictionaryDialog  # noqa: E402
from quill.ui.speech_player_dialog import show_speech_player  # noqa: E402
from quill.ui.ssml_builder_dialog import SsmlBuilderDialog  # noqa: E402


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


# -- Row 20 ----------------------------------------------------------------- #


def test_ssml_entries_list_their_fallback_not_their_markup(frame) -> None:
    dlg = PronunciationDictionaryDialog(frame, project_dir=None, enabled_ids=set())
    try:
        dlg._dicts = [
            PronunciationDictionary(
                id="a",
                name="A",
                entries=[
                    PronunciationEntry(
                        term="SQL",
                        replacement='<sub alias="sequel">SQL</sub>',
                        mode="ssml",
                        plain_fallback="sequel",
                    ),
                    PronunciationEntry(term="GIF", replacement="jiff"),
                    PronunciationEntry(term="QUILL", replacement="<say-as>x</say-as>", mode="ssml"),
                ],
            )
        ]
        dlg._refresh_dict_list()
        rows = [dlg._entry_list.GetString(i) for i in range(dlg._entry_list.GetCount())]
        assert rows == ["SQL -> sequel (SSML)", "GIF -> jiff", "QUILL -> QUILL (SSML)"]
        assert not any("<" in row for row in rows)
    finally:
        dlg.dialog.Destroy()


# -- Row 24 ----------------------------------------------------------------- #


class _CoarseVoice:
    """Plays until stopped, then takes until ``chunk_done`` to actually end."""

    def __init__(self) -> None:
        self.plays = 0
        self.started = threading.Event()
        self.chunk_done = threading.Event()

    def play(self, _text, *, stop_event, pause_event) -> None:
        self.plays += 1
        self.started.set()
        stop_event.wait(5)
        self.chunk_done.wait(5)  # the chunk in flight still finishes


def _wait_for(queued: list) -> None:
    """Until the finished worker has posted its CallAfter."""
    deadline = time.monotonic() + 5
    while not queued and time.monotonic() < deadline:
        time.sleep(0.01)
    assert queued, "the worker never reported that it ended"


def _button(dialog, label: str):
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel().replace("&", "") == label:
            return child
    raise AssertionError(f"no {label} button")


def _press(button) -> None:
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def test_play_after_stop_waits_for_the_audio_to_end_then_plays(frame, wx_call_after) -> None:
    queued: list = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))
    voice = _CoarseVoice()
    said: list[str] = []
    seen: dict = {}

    def drive(dialog, _title):
        assert voice.started.wait(5)
        _press(_button(dialog, "Stop"))
        _press(_button(dialog, "Play"))
        # The first audio has not ended, so nothing new can start yet, and
        # the player must not claim it is playing.
        seen["plays_before"] = voice.plays
        seen["said_before"] = list(said)
        voice.chunk_done.set()
        _wait_for(queued)
        voice.started.clear()
        for fn, a, k in list(queued):
            fn(*a, **k)
        assert voice.started.wait(5)
        seen["plays_after"] = voice.plays
        seen["said_after"] = list(said)
        return wx.ID_CANCEL

    controller = SimpleNamespace(frame=frame, _set_status=said.append, _show_modal_dialog=drive)
    show_speech_player(controller, voice, "Hello there")

    assert seen["plays_before"] == 1
    assert seen["said_before"] == ["Stopped", "Restarting from the beginning"]
    assert "Playing" not in seen["said_before"]
    assert seen["plays_after"] == 2
    assert seen["said_after"][-1] == "Playing"


def test_stop_cancels_a_waiting_replay(frame, wx_call_after) -> None:
    queued: list = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))
    voice = _CoarseVoice()
    said: list[str] = []

    def drive(dialog, _title):
        assert voice.started.wait(5)
        _press(_button(dialog, "Play"))  # still playing: restart requested
        _press(_button(dialog, "Stop"))  # ...and then withdrawn
        voice.chunk_done.set()
        _wait_for(queued)
        for fn, a, k in list(queued):
            fn(*a, **k)
        return wx.ID_CANCEL

    controller = SimpleNamespace(frame=frame, _set_status=said.append, _show_modal_dialog=drive)
    show_speech_player(controller, voice, "Hello there")

    assert voice.plays == 1
    assert said == ["Restarting from the beginning", "Stopped"]


# -- Row 25 ----------------------------------------------------------------- #


def _builder(frame, said, fragment=""):
    return SsmlBuilderDialog(frame, term="SQL", fragment=fragment, announce=said.append)


def test_validity_is_not_spoken_per_keystroke(frame) -> None:
    said: list[str] = []
    dlg = _builder(frame, said)
    try:
        for text in ("<", "<s", "<sub", '<sub alias="x">SQL</sub>'):
            dlg._fragment.SetValue(text)
        assert said == []
        assert dlg._validity_timer is not None  # one debounce timer, restarted
        dlg._speak_validity_change()  # typing paused
        assert said == ["Valid SSML."]
        dlg._speak_validity_change()  # nothing changed since
        assert said == ["Valid SSML."]
        dlg._fragment.SetValue("<broken")
        dlg._speak_validity_change()
        assert said == ["Valid SSML.", "Not well-formed XML - check the tags."]
    finally:
        dlg._validity_timer.Stop()
        dlg.dialog.Destroy()


def test_typing_back_to_the_opening_state_says_nothing(frame) -> None:
    said: list[str] = []
    dlg = _builder(frame, said, fragment='<sub alias="x">SQL</sub>')
    try:
        dlg._fragment.SetValue("<bro")
        dlg._fragment.SetValue('<sub alias="x">SQL</sub>')
        dlg._speak_validity_change()
        assert said == []
    finally:
        if dlg._validity_timer is not None:
            dlg._validity_timer.Stop()
        dlg.dialog.Destroy()


def test_builder_without_an_announcer_stays_silent(frame) -> None:
    dlg = SsmlBuilderDialog(frame, term="SQL")
    try:
        dlg._fragment.SetValue("<broken")
        assert dlg._validity_timer is None
        assert dlg._status.GetLabel() == "Not well-formed XML - check the tags."
    finally:
        dlg.dialog.Destroy()


def test_the_entry_dialog_hands_its_announcer_to_the_builder(frame, monkeypatch) -> None:
    from quill.ui import pronunciation_dictionary_dialog as module
    from quill.ui import ssml_builder_dialog

    seen: dict = {}

    class _Builder:
        def __init__(self, _parent, **kwargs) -> None:
            seen.update(kwargs)

        def show(self, _show):
            return None

    monkeypatch.setattr(ssml_builder_dialog, "SsmlBuilderDialog", _Builder)
    said: list[str] = []
    dlg = module.PronunciationEntryDialog(
        frame, PronunciationEntry(term="SQL"), announce=said.append
    )
    try:
        dlg._on_build_ssml(None)
        assert seen["announce"] == said.append
    finally:
        dlg.dialog.Destroy()
