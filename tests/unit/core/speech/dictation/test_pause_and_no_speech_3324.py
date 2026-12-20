"""#3324: locked dictation's limit counts listening, not pausing, and a paused
session cannot hold the family's microphone forever. Row 23 (#3320): a take
with no recognized speech is settled under the configured retention, never
announced at the next launch as a dictation that was never inserted.

A fake clock and fake services: no microphone, no engine, no wx.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.speech.dictation.controller import (
    DictationConfig,
    DictationController,
    FeedbackEvent,
)
from quill.core.speech.dictation.recovery import DictationRecoveryRepository, startup_sentence
from quill.core.speech.dictation.session import DictationSession, InsertionContext
from quill.core.speech.dictation.states import DictationState
from quill.ui.dictation_live_services import COMPLETED_RETAIN_SECONDS, _LiveDictationServices

from .test_controller import FakeServices


class _Microphone:
    def __init__(self) -> None:
        self.held = False

    def take(self) -> str:
        self.held = True
        return ""

    def release(self) -> None:
        self.held = False


def _locked(config: DictationConfig) -> tuple[FakeServices, DictationController, _Microphone]:
    services = FakeServices()
    microphone = _Microphone()
    controller = DictationController(services, config, microphone=microphone)
    controller.toggle_locked(InsertionContext())
    assert controller.state is DictationState.LOCKED_RECORDING and microphone.held
    return services, controller, microphone


# -- #3324: pause is not recording time ------------------------------------------ #


def test_time_spent_paused_does_not_count_toward_the_limit() -> None:
    services, controller, _mic = _locked(
        DictationConfig(max_locked_seconds=300.0, max_paused_seconds=0.0)
    )
    services.time += 200.0  # listening
    controller.toggle_pause()
    services.time += 1000.0  # paused, far past the recording limit
    controller.tick()
    assert controller.state is DictationState.PAUSED
    controller.toggle_pause()
    services.time += 90.0  # 290 s listening in all
    controller.tick()
    assert controller.state is DictationState.LOCKED_RECORDING
    services.time += 10.0  # 300 s listening
    controller.tick()
    assert controller.state is DictationState.TRANSCRIBING
    assert FeedbackEvent.MAX_TIME in services.events


def test_two_pauses_are_both_left_out() -> None:
    services, controller, _mic = _locked(
        DictationConfig(max_locked_seconds=100.0, max_paused_seconds=0.0)
    )
    for _ in range(2):
        services.time += 40.0
        controller.toggle_pause()
        services.time += 500.0
        controller.toggle_pause()
    services.time += 19.0  # 99 s listening
    controller.tick()
    assert controller.state is DictationState.LOCKED_RECORDING
    services.time += 1.0
    controller.tick()
    assert controller.state is DictationState.TRANSCRIBING


def test_a_paused_session_cannot_hold_the_microphone_forever() -> None:
    services, controller, microphone = _locked(
        DictationConfig(max_locked_seconds=300.0, max_paused_seconds=120.0)
    )
    services.time += 30.0
    controller.toggle_pause()
    services.time += 119.0
    controller.tick()
    assert controller.state is DictationState.PAUSED and microphone.held
    services.time += 1.0
    controller.tick()
    # The speech so far is kept and transcribed; the microphone is free again.
    assert controller.state is DictationState.TRANSCRIBING
    assert not microphone.held
    assert services.stopped == 1 and services.saved
    assert FeedbackEvent.PAUSE_EXPIRED in services.events
    assert FeedbackEvent.MAX_TIME not in services.events


def test_a_new_session_starts_with_no_pause_carried_over() -> None:
    services, controller, _mic = _locked(
        DictationConfig(max_locked_seconds=100.0, max_paused_seconds=0.0)
    )
    controller.toggle_pause()
    services.time += 500.0
    controller.toggle_pause()
    controller.toggle_locked(InsertionContext())  # finish
    controller.transcription_succeeded(services.transcribed[-1].session_id, "hello")
    assert controller.state is DictationState.IDLE
    controller.toggle_locked(InsertionContext())
    services.time += 100.0
    controller.tick()
    assert controller.state is DictationState.TRANSCRIBING


def test_the_editor_says_why_a_long_pause_ended() -> None:
    from quill.ui.main_frame_dictation_hotkeys import _DICTATION_FEEDBACK

    _earcon, message, _status = _DICTATION_FEEDBACK[FeedbackEvent.PAUSE_EXPIRED]
    assert "paused too long" in message and "transcribed" in message


# -- row 23: a no-speech take ------------------------------------------------------ #


class _Frame:
    """The MainFrame surface the live services touch on these paths."""

    def __init__(self) -> None:
        self.feedback: list[Any] = []

    def _dictation_feedback(self, event: Any, session: Any) -> None:
        self.feedback.append(event)


def _live(tmp_path: Path) -> tuple[_LiveDictationServices, DictationRecoveryRepository, _Frame]:
    frame = _Frame()
    services = _LiveDictationServices(frame)  # type: ignore[arg-type]
    repo = DictationRecoveryRepository(tmp_path)
    services._repo = repo
    return services, repo, frame


def test_a_no_speech_take_is_cleaned_up_and_never_announced(tmp_path: Path) -> None:
    services, repo, frame = _live(tmp_path)
    session = DictationSession(context=InsertionContext())
    wav = tmp_path / "capture.wav"
    wav.write_bytes(b"RIFF....WAVE")
    services.save_audio(session, wav)  # saved as pending, before transcription
    assert repo.list_incomplete()

    session.transcription_state = "empty"  # what the controller records
    services.feedback(FeedbackEvent.NO_SPEECH, session)

    assert frame.feedback == [FeedbackEvent.NO_SPEECH]  # "No speech was recognized."
    assert repo.list_incomplete() == []
    assert startup_sentence(repo.list_incomplete()) == ""
    # The configured retention is zero: nothing of the take is kept.
    assert COMPLETED_RETAIN_SECONDS == 0.0
    assert list(tmp_path.iterdir()) == []


def test_through_the_controller_a_silent_take_leaves_no_recovery(tmp_path: Path) -> None:
    services, repo, _frame = _live(tmp_path)

    class _Scripted:
        """Live recovery and feedback; capture and transcription are fakes."""

        def __init__(self) -> None:
            self.time = 1000.0
            self.wav = tmp_path / "take.wav"

        def start_capture(self, session: DictationSession) -> None:
            pass

        def stop_capture(self, session: DictationSession) -> Path:
            self.wav.write_bytes(b"RIFF....WAVE")
            return self.wav

        def pause_capture(self, session: DictationSession) -> None:
            pass

        def resume_capture(self, session: DictationSession) -> None:
            pass

        def discard_capture(self, session: DictationSession) -> None:
            pass

        def save_audio(self, session: DictationSession, wav_path: Path) -> None:
            services.save_audio(session, wav_path)

        def transcribe(self, session: DictationSession) -> None:
            self.session = session

        def insert(self, session: DictationSession, text: str) -> bool:
            return True

        def feedback(self, event: FeedbackEvent, session: DictationSession | None) -> None:
            services.feedback(event, session)

        def now(self) -> float:
            return self.time

    scripted = _Scripted()
    controller = DictationController(scripted)
    controller.toggle_locked(InsertionContext())
    controller.toggle_locked(InsertionContext())
    assert repo.list_incomplete()  # secured before transcription, as always
    controller.transcription_succeeded(scripted.session.session_id, "   ")
    assert controller.state is DictationState.IDLE
    assert repo.list_incomplete() == []


def test_a_take_that_failed_to_transcribe_is_still_kept(tmp_path: Path) -> None:
    services, repo, _frame = _live(tmp_path)
    session = DictationSession(context=InsertionContext())
    wav = tmp_path / "capture.wav"
    wav.write_bytes(b"RIFF....WAVE")
    services.save_audio(session, wav)
    session.transcription_state = "failed"
    services.feedback(FeedbackEvent.ERROR, session)
    assert [item.session.session_id for item in repo.list_incomplete()] == [session.session_id]


def test_no_audio_at_all_writes_no_recovery_record(tmp_path: Path) -> None:
    services, repo, _frame = _live(tmp_path)
    session = DictationSession(context=InsertionContext())
    session.audio_state = "missing"  # the controller's wav-is-None path
    services.feedback(FeedbackEvent.NO_SPEECH, session)
    assert list(tmp_path.iterdir()) == []


def test_the_repository_settles_an_empty_take_under_the_retention(tmp_path: Path) -> None:
    repo = DictationRecoveryRepository(tmp_path)
    session = DictationSession(context=InsertionContext(), started_at=1000.0)
    session.transcription_state = "empty"
    repo.save_metadata(session)
    assert repo.list_incomplete() == []
    assert repo.cleanup_expired(retain_seconds=600.0, now=1100.0) == 0  # kept, as configured
    assert repo.cleanup_expired(retain_seconds=600.0, now=1700.0) == 1
    assert list(tmp_path.iterdir()) == []
