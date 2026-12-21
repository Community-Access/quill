"""#4706 row 11: a second Dictate / Voice Command press while the first is still
starting must not open a second microphone recorder."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.main_frame_speech_models import SpeechModelsMixin
from quill.ui.main_frame_speech_voice import VoiceInteractionMixin


class _Model:
    id = "small"


class _Provider:
    id = "whispercpp"

    def list_installed_models(self):
        return [_Model()]


class _Host(VoiceInteractionMixin, SpeechModelsMixin):
    def __init__(self, *, fail_check: bool = False) -> None:
        self.settings = SimpleNamespace(voice_conversation_enabled=False)
        self._wx = SimpleNamespace(CallAfter=lambda fn, *a: fn(*a), ICON_INFORMATION=0, OK=0)
        self.queued: list = []
        self.spoken: list[str] = []
        self.fail_check = fail_check
        self.commands = None

    def _voice_provider(self):
        return _Provider()

    def _speech_provider(self):
        return _Provider()

    def _run_background_task(self, _label, work, success, **_kw) -> None:
        # Held, like the real executor, until the test says the check is done.
        self.queued.append((work, success))

    def finish_checks(self) -> None:
        while self.queued:
            work, success = self.queued.pop(0)
            try:
                result = work(lambda *_a: None)
            except Exception:  # noqa: BLE001 - the real worker reports and drops it
                continue
            success(result)

    def _announce(self, message: str, **_kw) -> None:
        self.spoken.append(message)

    def _set_status(self, *_a, **_kw) -> None: ...

    def _set_status_quiet(self, *_a, **_kw) -> None: ...

    def _play_speech_sound(self, *_a, **_kw) -> None: ...  # type: ignore[override]


@pytest.fixture
def recorders(monkeypatch):
    import quill.core.speech.capture as capture
    import quill.core.speech.service as service
    import quill.core.speech.voice_commands as vc

    made: list = []

    class FakeRecorder:
        is_recording = False

        def __init__(self) -> None:
            made.append(self)

        def start(self, _device) -> None:
            self.is_recording = True

    monkeypatch.setattr(capture, "MicRecorder", FakeRecorder)
    monkeypatch.setattr(capture, "capture_available", lambda: True)
    monkeypatch.setattr(service, "load_input_device", lambda: None)
    monkeypatch.setattr(vc, "voice_commands_available", lambda *_a, **_k: True)
    return made


def test_second_dictate_press_while_starting_opens_one_recorder(recorders) -> None:
    host = _Host()
    host.dictate_offline_toggle()
    host.dictate_offline_toggle()  # the model check has not returned yet
    assert len(host.queued) == 1
    assert any("already starting" in m for m in host.spoken)
    host.finish_checks()
    assert len(recorders) == 1
    assert host._mic_recorder is recorders[0]


def test_second_voice_command_press_while_starting_opens_one_recorder(recorders) -> None:
    host = _Host()
    host.voice_command_toggle()
    host.voice_command_toggle()
    assert len(host.queued) == 1
    host.finish_checks()
    assert len(recorders) == 1
    assert host._voice_recorder is recorders[0]


def test_press_after_the_start_finished_stops_instead_of_restarting(recorders) -> None:
    host = _Host()
    host.dictate_offline_toggle()
    host.finish_checks()
    stopped: list = []
    host._stop_and_insert_dictation = lambda recorder: stopped.append(recorder)  # type: ignore[method-assign]
    host.dictate_offline_toggle()
    assert stopped == [recorders[0]]
    assert len(recorders) == 1


def test_a_failed_model_check_releases_the_pending_start(recorders, monkeypatch) -> None:
    host = _Host()

    def boom():
        raise OSError("disk")

    failing = monkeypatch.setattr
    original = _Provider.list_installed_models
    failing(_Provider, "list_installed_models", lambda self: boom())
    host.dictate_offline_toggle()
    host.finish_checks()
    assert recorders == []
    # Restore only this one patch. monkeypatch.undo() would also revert the
    # ``recorders`` fixture's capture_available patch, and on a machine with no
    # microphone package (CI) the next press then takes the "needs sounddevice"
    # path and calls _show_message_box, which this stub does not have.
    failing(_Provider, "list_installed_models", original)
    host.dictate_offline_toggle()  # not stuck "already starting"
    assert len(host.queued) == 1
