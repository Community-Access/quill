"""Actual synthetic newsletter model and diff review, isolated for every available look."""

import pytest

from quill.core.ai.agent_looks import LOOK_IDS, PRESETS
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT, PRACTICE_INSTRUCTION
from quill.core.ai.agent_practice_guide import guide_for, practice_guides
from quill.core.ai.agent_practice_session import AgentPracticeSession, PracticeState
from quill.core.ai.conversation_model import RecordState, SessionState


@pytest.mark.parametrize("look", LOOK_IDS)
def test_real_sample_diff_review_accept_one_reject_one_and_undo(look):
    session = AgentPracticeSession(look)
    assert session.state is PracticeState.READY
    assert session.document == PRACTICE_DOCUMENT
    assert not session.submit("Change a real document")
    assert session.submit(PRACTICE_INSTRUCTION)
    assert not session.submit(PRACTICE_INSTRUCTION)
    record = session.record_id
    assert record is not None
    assert session.model.session.state is SessionState.NEEDS_YOU
    assert session.model.record(record).state is RecordState.PENDING
    assert session.document == PRACTICE_DOCUMENT
    assert not session.decide(record, 0, accepted=True)  # no review yet
    review = session.review(record)
    assert review is not None and len(review.hunks) == 2
    assert review.decisions == (None, None)
    assert session.document == PRACTICE_DOCUMENT
    details = ["\n".join(hunk.detail_lines()) for hunk in review.hunks]
    assert (
        "- removed: ### Community news" in details[0] and "+ added: ## Community news" in details[0]
    )
    assert (
        "- removed: #### Coming events" in details[1] and "+ added: ## Coming events" in details[1]
    )
    assert session.decide(record, 0, accepted=True)
    once = PRACTICE_DOCUMENT.replace("### Community news", "## Community news")
    assert session.document == once and session.state is PracticeState.REVIEW
    assert not session.decide(record, 0, accepted=False)
    assert session.decide(record, 1, accepted=False)
    assert session.state is PracticeState.COMPLETE
    assert session.document == once
    settled = session.model.change_for(record)
    assert settled is not None and settled.accepted_hunks == (True, False)
    assert session.model.record(record).state is RecordState.DONE
    assert not session.decide(record, 1, accepted=True)
    assert session.undo() and session.document == PRACTICE_DOCUMENT
    assert not session.undo()
    session.close()
    assert session.state is PracticeState.CLOSED and session.review_snapshot is None
    assert session.document == PRACTICE_DOCUMENT
    assert not session.submit(PRACTICE_INSTRUCTION)


def test_independent_sample_records_and_paused_closed_reject_stale_choices():
    first, second = AgentPracticeSession("answer_list"), AgentPracticeSession("guided")
    for session in (first, second):
        assert session.submit(PRACTICE_INSTRUCTION)
    a, b = first.record_id, second.record_id
    assert a is not None and b is not None and a != b
    assert first.review(b) is None
    assert second.review(a) is None
    assert first.review(a) and second.review(b)
    assert not first.decide(b, 0, accepted=True)
    assert not first.decide(a, -1, accepted=True)
    assert not first.decide(a, True, accepted=True)
    assert first.pause()
    assert not first.decide(a, 0, accepted=True)
    assert first.resume()
    assert first.decide(a, 0, accepted=True)
    assert second.document == PRACTICE_DOCUMENT
    first.close()
    assert first.document == PRACTICE_DOCUMENT and not first.decide(a, 1, accepted=True)
    assert second.decide(b, 1, accepted=True)
    assert second.decide(b, 0, accepted=False)
    assert second.document == PRACTICE_DOCUMENT.replace("#### Coming events", "## Coming events")
    second.close()
    assert second.document == PRACTICE_DOCUMENT


def test_every_onboarding_preset_has_real_supported_practice_mapping():
    for preset in PRESETS:
        look = preset.settings.look
        assert guide_for(look, LOOK_IDS).look == look
        assert AgentPracticeSession(look).tutorial.look == look
    assert {row.look for row in practice_guides(("classic", "answer_list"))} == {
        "classic",
        "answer_list",
    }
    with pytest.raises(ValueError):
        guide_for("guided", ("classic",))
