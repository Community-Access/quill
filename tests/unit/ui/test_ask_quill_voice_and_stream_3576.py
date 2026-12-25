"""Ask Quill: one turn at a time by voice, and a streamed reply delivered once.

#3576 (a second Ctrl+F9 while a reply is pending) and #4708 row 34 (streamed
answers skipped Voice Reply and never spoke their last sentence).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.settings import Settings
from quill.ui import assistant_panel, assistant_voice_question
from quill.ui.assistant_panel import AskQuillChatDialog


class _Voice:
    def __init__(self) -> None:
        self.started = 0
        self.stopped = 0
        self.text = "what is the word count"

    def input_available(self) -> bool:
        return True

    def start_recording(self) -> None:
        self.started += 1

    def stop_and_transcribe(self) -> str:
        self.stopped += 1
        return self.text


class _Input:
    def __init__(self) -> None:
        self.value = ""

    def SetValue(self, value: str) -> None:  # noqa: N802 - wx name
        self.value = value

    def SetInsertionPointEnd(self) -> None:  # noqa: N802 - wx name
        pass

    def SetFocus(self) -> None:  # noqa: N802 - wx name
        pass


class _InlineThread:
    """Runs the worker at once, so a test reads the result without waiting."""

    def __init__(self, target, daemon=None) -> None:
        self._target = target

    def start(self) -> None:
        self._target()


@pytest.fixture
def panel(monkeypatch):
    dialog = object.__new__(AskQuillChatDialog)
    dialog._wx = SimpleNamespace(CallAfter=lambda fn, *args: fn(*args))
    dialog._voice = _Voice()
    dialog._recording = False
    dialog.said = []
    dialog._announce = dialog.said.append
    dialog.busy = []
    dialog._set_busy = dialog.busy.append
    dialog.submitted = []

    def submit(message: str) -> None:
        dialog.submitted.append(message)
        dialog._turn_in_flight = True

    dialog._submit = submit
    dialog.input = _Input()
    monkeypatch.setattr(assistant_voice_question.threading, "Thread", _InlineThread)
    return dialog


def test_a_voice_question_is_recorded_transcribed_and_sent(panel) -> None:
    panel._toggle_voice_question()
    panel._toggle_voice_question()

    assert panel.submitted == ["what is the word count"]
    assert panel.busy == [True, False]


def test_ctrl_f9_while_a_reply_is_pending_records_nothing(panel) -> None:
    panel._turn_in_flight = True

    panel._toggle_voice_question()

    assert panel._voice.started == 0
    assert panel._recording is False
    assert panel.busy == []  # the composer and the thinking cue are untouched
    assert panel.submitted == []
    assert panel.said == [assistant_voice_question.STILL_ANSWERING]


def test_a_second_voice_question_cannot_start_while_one_is_being_transcribed(
    panel, monkeypatch
) -> None:
    held: list = []

    class _HeldThread(_InlineThread):
        def start(self) -> None:
            held.append(self._target)

    monkeypatch.setattr(assistant_voice_question.threading, "Thread", _HeldThread)
    panel._toggle_voice_question()
    panel._toggle_voice_question()  # stop: transcription now pending
    assert len(held) == 1

    panel._toggle_voice_question()  # a third press while transcribing

    assert panel._voice.started == 1
    assert panel.said[-1] == assistant_voice_question.STILL_ANSWERING

    held[0]()  # transcription finishes
    assert panel.submitted == ["what is the word count"]


def test_a_message_sent_while_recording_keeps_busy_and_the_question_waits(panel) -> None:
    panel._toggle_voice_question()  # recording
    panel._turn_in_flight = True  # the user typed and sent a message meanwhile

    panel._toggle_voice_question()  # stop and transcribe

    assert panel.submitted == []  # no second turn
    assert panel.busy == []  # busy belongs to the pending reply: never cleared here
    assert panel.input.value == "what is the word count"
    assert "Your question is in the message box" in panel.said[-1]


def test_a_failed_transcription_says_so_and_frees_the_composer(panel) -> None:
    def fail() -> str:
        raise RuntimeError("no speech model")

    panel._voice.stop_and_transcribe = fail
    panel._toggle_voice_question()
    panel._toggle_voice_question()

    assert panel.busy == [True, False]
    assert panel.said[-1] == "Could not transcribe: no speech model"
    assert panel.submitted == []


# -- streamed replies (#4708 row 34) ------------------------------------------- #


def _stream_panel(monkeypatch, mode: str):
    dialog = object.__new__(AskQuillChatDialog)
    dialog.said = []
    dialog._announce = dialog.said.append
    dialog.spoken = []
    dialog._open_speech_player = dialog.spoken.append
    dialog._voice_mode = False
    dialog._webview = None
    dialog._conversation = None
    settings = Settings(ai_voice_reply_mode=mode)
    dialog._load_settings = lambda: settings
    dialog._cloud_voice_ready = lambda _settings: False
    dialog._stream_buffer = ""
    dialog._stream_announced = 0
    dialog._stream_last = 0.0
    dialog._stream_quiet = dialog._voice_reply_speaks()
    clock = iter(float(n) for n in range(10, 1000, 5))
    monkeypatch.setattr(assistant_panel.time, "monotonic", lambda: next(clock))
    return dialog


def test_with_announce_mode_the_last_sentence_is_spoken_once(monkeypatch) -> None:
    dialog = _stream_panel(monkeypatch, "announce")
    assert dialog._stream_quiet is False

    dialog._on_stream_delta("First sentence. ")
    dialog._on_stream_delta("Second sentence. And the tail")
    dialog._deliver_streamed_reply("First sentence. Second sentence. And the tail")

    assert dialog.said == ["First sentence.", "Second sentence.", "And the tail"]
    assert dialog.spoken == []


def test_a_reply_too_quick_to_be_announced_is_delivered_whole(monkeypatch) -> None:
    dialog = _stream_panel(monkeypatch, "announce")
    monkeypatch.setattr(assistant_panel.time, "monotonic", lambda: 0.1)  # inside the 0.8 s gap

    dialog._on_stream_delta("Short answer")
    dialog._deliver_streamed_reply("Short answer")

    assert dialog.said == ["Quill says: Short answer"]


def test_with_a_spoken_reply_the_voice_reads_it_all_and_nothing_is_announced_twice(
    monkeypatch,
) -> None:
    dialog = _stream_panel(monkeypatch, "local_tts")
    assert dialog._stream_quiet is True

    dialog._on_stream_delta("First sentence. ")
    dialog._on_stream_delta("Second sentence. And the tail")
    assert dialog.said == []  # the stream stays quiet for the voice

    dialog._deliver_streamed_reply("First sentence. Second sentence. And the tail")

    assert dialog.spoken == ["First sentence. Second sentence. And the tail"]
    assert not any("First sentence" in line for line in dialog.said)
