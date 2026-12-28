"""The Transcribe a Recording window, shared by QUILL and QUILL Lite, and
QUILL's adapter delivering the transcript.

The window is built for real; the model store and OpenAI are faked, so what is
on this computer and whether a key is saved are decided by the test.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tests.recording_models import bundled_speech as bundled_speech
from tests.recording_models import speech_files as speech_files
from tests.wx_session import set_help_provider, shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app


@pytest.fixture
def models(monkeypatch, bundled_speech):
    from quill.core.windows_dictation import model_store, openai_models
    from quill.core.windows_dictation.model_catalog import downloadable

    have: list[str] = []
    key = {"problem": "No key."}
    monkeypatch.setattr(
        model_store, "installed_models", lambda: [downloadable(name) for name in have]
    )
    monkeypatch.setattr(model_store, "installed", lambda model: model.id in have)
    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: key["problem"])
    return have, key


def _dialog(**kwargs: Any) -> Any:
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog

    warned: list[str] = []
    kwargs.setdefault("weak", True)
    dialog = TranscribeFileDialog(None, load_openai=False, warn=warned.append, **kwargs)
    return dialog, warned


def _ok(dialog: Any) -> bool:
    """Press Transcribe; True when the window accepted it."""
    event = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK)
    dialog._on_ok(event)
    return dialog.choice() is not None


def _wait_for_installed_models(dialog: Any) -> None:
    # The scan runs on a worker; a busy CI runner can take a few seconds to start it.
    deadline = time.monotonic() + 15
    while dialog._model_scan_pending and time.monotonic() < deadline:
        wx.Yield()
        time.sleep(0.005)
    assert not dialog._model_scan_pending
    while dialog._measuring and time.monotonic() < deadline:  # lengths are read on a worker too
        wx.Yield()
        time.sleep(0.005)
    # The about text is written on a later UI turn than the scan's answer.
    while not dialog.about.GetValue() and time.monotonic() < deadline:
        wx.Yield()
        time.sleep(0.005)


def test_the_most_accurate_model_is_chosen_and_explained(wx_app, models, tmp_path) -> None:
    have, _key = models
    have.extend(["parakeet", "whisper_base"])
    recording = tmp_path / "talk.wav"
    _write_wav(recording, seconds=2)
    dialog, _warned = _dialog(paths=[recording])
    try:
        _wait_for_installed_models(dialog)
        assert dialog.selected_model().id == "parakeet"
        about = dialog.about.GetValue()
        assert "The recording is 2 seconds long." in about
        assert "With NVIDIA Parakeet TDT 0.6B v3, transcribing it should take" in about
        assert "Completed transcripts appear in Notifications" in dialog.output.GetLabel()
        assert not dialog.timestamps.GetValue() and not dialog.obey.GetValue()
        assert _ok(dialog)
        choice = dialog.choice()
        assert choice.paths == (recording,)
    finally:
        dialog.Destroy()


def test_timestamps_are_off_until_checked_and_both_states_come_back(
    wx_app, models, tmp_path
) -> None:
    set_help_provider(wx.SimpleHelpProvider())  # SetHelpText stores nothing without one
    recording = tmp_path / "talk.wav"
    _write_wav(recording, seconds=1)
    for checked in (False, True):
        dialog, _warned = _dialog(paths=[recording])
        try:
            _wait_for_installed_models(dialog)
            assert dialog.timestamps.GetValue() is False  # off for everyone, every time
            assert dialog.timestamps.GetLabel() == "Add &timestamps"
            assert dialog.timestamps.GetHelpText().startswith("Off unless you check it.")
            dialog.timestamps.SetValue(checked)
            assert _ok(dialog)
            assert dialog.choice().timestamps is checked
        finally:
            dialog.Destroy()


def test_spanish_keeps_only_spanish_models(wx_app, models) -> None:
    have, _key = models
    have.append("parakeet_unified")
    dialog, _warned = _dialog()
    try:
        _wait_for_installed_models(dialog)
        dialog.language.SetSelection(1)
        dialog._fill_models()
        ids = [model.id for model in dialog._models]
        assert ids == ["whisper"]
    finally:
        dialog.Destroy()


def test_translation_is_offered_only_for_another_language_with_whisper(
    wx_app, models, tmp_path
) -> None:
    """D-26's dialog parity: QUILL Lite and Transcribe translate on the same models."""
    set_help_provider(wx.SimpleHelpProvider())
    have, _key = models
    have.extend(["parakeet", "whisper_small"])
    recording = tmp_path / "habla.wav"
    _write_wav(recording, seconds=1)
    dialog, _warned = _dialog(paths=[recording])
    try:
        _wait_for_installed_models(dialog)
        assert dialog.translate.GetLabel() == "Translate into &English"
        assert dialog.translate.GetHelpText().startswith("Off unless you check it.")
        assert not dialog.translate.IsEnabled()  # English: nothing to translate
        dialog.language.SetSelection(1)
        dialog._fill_models()
        assert dialog.selected_model().id == "parakeet"  # Spanish, but it cannot translate
        assert not dialog.translate.IsEnabled()
        dialog.model.SetSelection([m.id for m in dialog._models].index("whisper_small"))
        dialog._on_model_choice(None)
        assert dialog.translate.IsEnabled()
        dialog.translate.SetValue(True)
        assert _ok(dialog)
        assert dialog.choice().translate is True
    finally:
        dialog.Destroy()


def test_openai_joins_when_its_list_arrives_and_is_never_preselected(wx_app, models) -> None:
    _have, key = models
    key["problem"] = ""
    dialog, _warned = _dialog()
    try:
        _wait_for_installed_models(dialog)
        before = dialog.selected_model().id
        dialog.show_openai(["gpt-live-transcribe", "gpt-transcribe"])
        labels = [model.label for model in dialog._models]
        assert any("gpt-transcribe" in label for label in labels)
        assert not any("gpt-live-transcribe" in label for label in labels)
        assert dialog.selected_model().id == before
    finally:
        dialog.Destroy()


def test_nothing_starts_without_a_recording_that_exists(wx_app, models, tmp_path) -> None:
    dialog, warned = _dialog()
    try:
        assert not _ok(dialog)
        assert warned[-1].startswith("Choose a recording")
        dialog.set_paths([tmp_path / "missing.mp3"])
        assert not _ok(dialog)
        assert "missing.mp3 was not found" in warned[-1]
    finally:
        dialog.Destroy()


def test_installed_model_scan_does_not_block_dialog_construction(
    wx_app, models, monkeypatch
) -> None:
    from quill.core.windows_dictation import model_store

    entered, release = threading.Event(), threading.Event()

    def blocked_scan():
        entered.set()
        assert release.wait(2)
        return []

    monkeypatch.setattr(model_store, "installed_models", blocked_scan)
    started = time.monotonic()
    dialog, _warned = _dialog()
    try:
        assert time.monotonic() - started < 1.0
        assert entered.wait(1)
    finally:
        release.set()
        dialog.Destroy()


def test_failed_installed_model_scan_is_explained(wx_app, models) -> None:
    dialog, _warned = _dialog()
    try:
        dialog._installed_models_failed(OSError("model directory is unavailable"))
        assert "Could not check downloaded speech models" in dialog.about.GetValue()
        assert "model directory is unavailable" in dialog.about.GetValue()
    finally:
        dialog.Destroy()


def test_several_recordings_and_a_running_one(wx_app, models, tmp_path) -> None:
    first, second = tmp_path / "a.wav", tmp_path / "b.wav"
    _write_wav(first, 1)
    _write_wav(second, 1)
    dialog, _warned = _dialog(running="meeting.mp3, 40 percent done.")
    try:
        assert dialog.running.GetValue() == "meeting.mp3, 40 percent done."
        _wait_for_installed_models(dialog)
        dialog.set_paths([first, second])
        assert dialog.file.GetValue().startswith("2 recordings: a.wav; b.wav")
        assert _ok(dialog)
        assert dialog.choice().paths == (first, second)
    finally:
        dialog.Destroy()


def _write_wav(path: Path, seconds: float) -> None:
    import wave

    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16_000)
        out.writeframes(b"\x00\x00" * int(16_000 * seconds))


# --------------------------------------------------------------------------- #
# QUILL's adapter: the same command, QUILL's document and task manager
# --------------------------------------------------------------------------- #


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.selection = (len(text), len(text))

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802 - wx API shape
        return self.selection

    def GetRange(self, start: int, end: int) -> str:  # noqa: N802
        return self.text[start:end]

    def GetLastPosition(self) -> int:  # noqa: N802
        return len(self.text)

    def IsEditable(self) -> bool:  # noqa: N802
        return True

    def Replace(self, start: int, end: int, text: str) -> None:  # noqa: N802
        self.text = self.text[:start] + text + self.text[end:]

    def __bool__(self) -> bool:
        return True


def _quill_host(text: str = "Minutes.") -> Any:
    from quill.ui.main_frame_windows_dictation import WindowsDictationCommandsMixin

    class Host(WindowsDictationCommandsMixin):
        def __init__(self) -> None:
            self.editor = _Editor(text)
            self.tabs: list[str] = []
            self._task_manager = object()

        def _power_tools_open_text_in_new_buffer(self, text: str, status: str) -> None:
            self.tabs.append(text)

        def _dictation_after_edit(self) -> None:
            pass

    return Host()


def test_quill_saves_the_transcript_for_explicit_opening(tmp_path) -> None:
    host = _quill_host()
    host._dictation_data_dir = lambda: tmp_path
    identifier = host._dictation_save_transcript("Hello there.")
    transcript = tmp_path / "dictation" / "transcripts" / f"{identifier}.txt"
    assert transcript.read_text(encoding="utf-8") == "Hello there."
    assert host.tabs == []
    assert host._dictation_task_manager() is host._task_manager


def test_the_recording_length_is_read_off_the_ui_thread_and_kept(
    wx_app, models, tmp_path, monkeypatch
) -> None:
    """#3691: describing the window never parses a recording on the UI thread."""
    from quill.core.windows_dictation import audio_file

    seen: list[int] = []
    real = audio_file.duration_of

    def spy(path: Path) -> float:
        seen.append(threading.get_ident())
        return real(path)

    monkeypatch.setattr(audio_file, "duration_of", spy)
    recording = tmp_path / "talk.wav"
    _write_wav(recording, seconds=2)
    dialog, _warned = _dialog(paths=[recording])
    try:
        _wait_for_installed_models(dialog)
        assert seen and all(ident != threading.get_ident() for ident in seen)
        count = len(seen)
        dialog.timestamps.SetValue(True)
        dialog._describe()  # what the check box's event does
        assert len(seen) == count  # kept, not read again
        assert "The recording is 2 seconds long." in dialog.about.GetValue()
    finally:
        dialog.Destroy()


def test_output_controls_keep_editor_choices_local_until_ok(wx_app, models, tmp_path, monkeypatch):
    import wx

    from quill.core.transcription import reader_store
    from quill.core.transcription.options import TIMESTAMP_CHOICES
    from quill.ui import transcribe_options as options

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    dialog, _warned = _dialog()
    initial = dialog.result

    def choose(output, title):
        assert title == options.TITLE and output.place is not None
        assert output.place.GetName() == "Put the transcript"
        assert output.format.GetHelpText() and output.sections.GetHelpText()
        assert not output.minutes.IsEnabled()
        output.place.SetSelection(1)
        output.sections.SetSelection(1)
        output.format.SetSelection(tuple(output.formats).index("docx"))
        output.times.SetSelection(TIMESTAMP_CHOICES.index("interval"))
        output._interval()
        assert output.minutes.IsEnabled()
        output.minutes.SetValue(12)
        return result

    monkeypatch.setattr(options, "show_modal_dialog", choose)
    try:
        result = wx.ID_CANCEL
        options.change_options(dialog)
        assert dialog.result == initial
        result = wx.ID_OK
        options.change_options(dialog)
        chosen = dialog.result
        assert chosen.destination == "cursor" and chosen.output.format == "docx"
        assert chosen.output.sections == "find" and chosen.output.timestamps == "interval"
        assert chosen.output.interval_minutes == 12
        assert not reader_store._preferences_path().exists()
    finally:
        dialog.Destroy()


def test_episode_choice_has_no_cursor_or_way_to_replace_the_recording(
    wx_app, models, tmp_path, monkeypatch
):
    from quill.core.transcription import reader_store
    from quill.ui import transcribe_options as options

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    episode = options.Episode("show", "guid", "A test")
    choice = options.OutputChoice.defaults("QUILL Cast", episode)
    path = tmp_path / "test.synthetic"
    dialog, _warned = _dialog(result=choice, paths=(path,))
    output = options.OutputDialog(dialog, choice)
    try:
        dialog.set_paths([tmp_path / "other.synthetic"])
        assert list(dialog._paths) == [path] and not dialog.file.IsEditable()
        assert output.place is None and "document" not in output.formats
        assert output.value() == choice and choice.output.format == "md"
    finally:
        output.Destroy()
        dialog.Destroy()
