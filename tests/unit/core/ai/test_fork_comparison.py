"""Real related source/fork lineage; no invented common baseline or provider."""

from dataclasses import asdict

import pytest
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState, Session

from quill.core.ai.agent_fork import prepare_fork
from quill.core.ai.fork_comparison import ForkLineage, capture_reviewed_source, compare_related_fork
from quill.core.ai.fork_text_draft import ForkConnection, fork_draft_text, new_fork_conversation
from quill.stability import redaction


def reviewed_case(answer="Source answer"):
    source = ConversationModel(Session(engine="Source"))
    source.start_turn("Original question")
    selected = source.append(RecordKind.ANSWER, answer)
    source.finish("completed")
    preview = prepare_fork(source, 1)
    draft = fork_draft_text(preview)
    reviewed = capture_reviewed_source(source, selected.id, preview, draft)
    assert reviewed is not None
    fork = new_fork_conversation(ForkConnection("own_key", "Other", "Provider", "model")).model
    lineage = ForkLineage.bind_fresh(reviewed, fork)
    assert lineage is not None
    return source, fork, lineage, draft, selected


def settle(fork, instruction, answer="Fork answer"):
    fork.start_turn(instruction)
    fork.append(RecordKind.ANSWER, answer)
    fork.finish("completed")


def test_actual_related_answers_from_exact_reviewed_prefix_have_no_winner(monkeypatch):
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())
    redaction.remember_secret("Private-Example-Secret")
    source, fork, lineage, draft, _ = reviewed_case("Source answer\nPrivate-Example-Secret")
    settle(fork, draft + "Original question", "Fork answer\nPrivate-Example-Secret")
    before = (source.turns, fork.turns)
    result = compare_related_fork(source, fork, lineage)
    assert not result.independent_benchmark and result.same_requested_words
    display = result.text()
    assert "Original selected answer" in display and "First actual fork answer" in display
    assert "not an independent same-task benchmark" in display
    assert "Source answer" in display and "Fork answer" in display
    assert "Private-Example-Secret" not in display
    assert before == (source.turns, fork.turns)
    assert "Source answer" not in repr(asdict(lineage))
    assert "Original question" not in repr(asdict(lineage))


@pytest.mark.parametrize("edit", ["changed", "missing", "empty"])
def test_edited_or_unspecified_request_cannot_claim_reviewed_lineage(edit):
    source, fork, lineage, draft, _ = reviewed_case()
    text = (
        "Different " + draft + "request"
        if edit == "changed"
        else "My request"
        if edit == "missing"
        else draft.rstrip()
    )
    settle(fork, text)
    with pytest.raises(ValueError, match="first sent fork message"):
        compare_related_fork(source, fork, lineage)


def test_stale_selected_answer_foreign_pending_and_nonfresh_refused():
    source, fork, lineage, draft, selected = reviewed_case()
    settle(fork, draft + "Different request")
    assert not compare_related_fork(source, fork, lineage).same_requested_words
    assert ForkLineage.bind_fresh(lineage.source, fork) is None
    foreign = ConversationModel(Session(engine="Other"))
    settle(foreign, draft + "Different request")
    with pytest.raises(ValueError):
        compare_related_fork(source, foreign, lineage)
    source.update(selected.id, state=RecordState.DECLINED)
    with pytest.raises(ValueError):
        compare_related_fork(source, fork, lineage)
    source.update(selected.id, state=RecordState.DONE)
    fork.open_request(RecordKind.APPROVAL, "Waiting")
    with pytest.raises(ValueError, match="settled"):
        compare_related_fork(source, fork, lineage)


def test_nonanswer_selected_cannot_supply_actual_source_baseline():
    source, _fork, _lineage, draft, _ = reviewed_case()
    preview = prepare_fork(source, 1)
    assert capture_reviewed_source(source, source.turns[0].records[0].id, preview, draft) is None
    assert capture_reviewed_source(source, preview.record_ids[0], preview, draft + "edited") is None


def test_refuses_ambiguous_first_fork_response_and_masks_bounded_excerpt():
    source, fork, lineage, draft, _ = reviewed_case()
    settle(fork, draft + "Request", "OK " * 3000)
    result = compare_related_fork(source, fork, lineage)
    assert len(result.fork.text) <= 6000
    fork.append(RecordKind.ANSWER, "Another response")
    with pytest.raises(ValueError, match="one complete answer"):
        compare_related_fork(source, fork, lineage)
