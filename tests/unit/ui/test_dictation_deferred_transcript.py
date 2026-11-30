"""#3315: a transcript deferred to review must reach the recovery folder."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.speech.dictation import DictationRecoveryRepository
from quill.core.speech.dictation.controller import FeedbackEvent
from quill.core.speech.dictation.session import DictationSession
from quill.ui.dictation_live_services import _LiveDictationServices


def _services(tmp_path):
    frame = SimpleNamespace(_dictation_feedback=lambda event, session: None)
    services = _LiveDictationServices(frame)
    services._repo = DictationRecoveryRepository(tmp_path)
    return services


def test_review_feedback_persists_the_transcript(tmp_path) -> None:
    session = DictationSession()
    session.transcript = "the words that could not be inserted"
    session.transcription_state = "done"
    session.insertion_state = "deferred"
    _services(tmp_path).feedback(FeedbackEvent.REVIEW, session)

    found = DictationRecoveryRepository(tmp_path).list_incomplete()
    assert [item.session.session_id for item in found] == [session.session_id]
    assert found[0].transcript_path is not None
    assert found[0].transcript_path.read_text(encoding="utf-8") == session.transcript
    assert found[0].session.insertion_state == "deferred"


def test_review_without_text_writes_nothing(tmp_path) -> None:
    session = DictationSession()
    _services(tmp_path).feedback(FeedbackEvent.REVIEW, session)
    assert DictationRecoveryRepository(tmp_path).list_incomplete() == []
