from dataclasses import asdict
from pathlib import Path

import pytest

from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT, PRACTICE_INSTRUCTION
from quill.core.ai.agent_practice_session import AgentPracticeSession, PracticeState
from quill.core.ai.conversation_model import ConversationModel, RecordState, SessionState
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.settings import Settings


@pytest.mark.parametrize("look", LOOK_IDS)
def test_exact_sample_accept_reject_undo(look):
    session = AgentPracticeSession(look)
    assert session.submit(PRACTICE_INSTRUCTION)
    rid = session.record_id
    assert rid is not None
    assert session.document == PRACTICE_DOCUMENT
    assert not session.decide(rid, 0, accepted=True)
    assert session.review(rid)
    assert session.decide(rid, 0, accepted=True)
    assert session.document == PRACTICE_DOCUMENT.replace("### Community news", "## Community news")
    assert session.decide(rid, 1, accepted=False)
    assert session.model.session.state == SessionState.DONE
    assert session.model.record(rid).state == RecordState.DONE
    assert session.model.change_for(rid).accepted_hunks == (True, False)
    assert session.undo() and session.document == PRACTICE_DOCUMENT
    assert not session.undo()
    session.close()
    assert session.state == PracticeState.CLOSED


def test_foreign_review_pause_and_exit_never_apply():
    one, two = AgentPracticeSession("guided"), AgentPracticeSession("classic")
    assert not one.submit("Do a real task")
    assert one.submit(PRACTICE_INSTRUCTION) and two.submit(PRACTICE_INSTRUCTION)
    a, b = one.record_id, two.record_id
    assert a and b and a != b
    assert one.review(b) is None and one.review(a)
    assert not one.decide(b, 0, accepted=True)
    assert one.pause() and not one.decide(a, 0, accepted=True)
    assert one.resume() and one.decide(a, 0, accepted=True)
    one.close()
    assert one.document == PRACTICE_DOCUMENT and not one.resume()
    assert all(r.state != RecordState.PENDING for r in one.model.records)


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_practice_has_no_real_settings_task_or_filesystem_access(kind, tmp_path, monkeypatch):
    live = kind()
    before = asdict(live)
    task = ConversationModel()
    task.start_turn("Existing real task")
    records = task.records
    file = tmp_path / "real.md"
    file.write_text("Real content")

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Practice accessed the filesystem.")

    with monkeypatch.context() as scoped:
        scoped.setattr("builtins.open", forbidden)
        scoped.setattr(Path, "open", forbidden)
        p = AgentPracticeSession("guided")
        assert p.submit(PRACTICE_INSTRUCTION)
        assert p.record_id and p.review(p.record_id)
        assert p.decide(p.record_id, 0, accepted=True)
        assert p.decide(p.record_id, 1, accepted=False)
        p.close()
    assert asdict(live) == before and task.records == records and file.read_text() == "Real content"
