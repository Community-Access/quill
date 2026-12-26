import pytest

from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT, PRACTICE_INSTRUCTION
from quill.core.ai.agent_practice_guide import guide_for, practice_guides
from quill.core.ai.agent_practice_session import AgentPracticeSession


def test_practice_choices_only_actual_host_capabilities():
    supported = {"classic", "answer_list", "terminal", "unknown"}
    assert [g.look for g in practice_guides(supported)] == ["classic", "answer_list", "terminal"]
    with pytest.raises(ValueError):
        guide_for("guided", supported)
    assert "supervised" in guide_for("guided", LOOK_IDS).live


@pytest.mark.parametrize("look", LOOK_IDS)
def test_every_available_look_uses_real_sample_record_decisions(look):
    guide = guide_for(look, LOOK_IDS)
    session = AgentPracticeSession(guide.look)
    assert session.submit(PRACTICE_INSTRUCTION)
    record = session.record_id
    assert record
    assert session.review(record)
    assert session.decide(record, 0, accepted=True)
    assert session.decide(record, 1, accepted=False)
    assert "## Community news" in session.document.splitlines()
    assert "#### Coming events" in session.document.splitlines()
    assert session.undo()
    assert session.document == PRACTICE_DOCUMENT
    session.close()
    assert session.document == PRACTICE_DOCUMENT
