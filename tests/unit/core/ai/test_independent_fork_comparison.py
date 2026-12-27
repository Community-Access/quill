"""Independent first answers must share actual reviewed lineage and exact prompt."""

from dataclasses import replace

import pytest

from quill.core.ai.agent_fork import prepare_fork
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState, Session
from quill.core.ai.fork_comparison import (
    ForkLineage,
    capture_reviewed_source,
    independent_fork_reply,
    independent_fork_text,
)
from quill.core.ai.fork_text_draft import ForkConnection, fork_draft_text, new_fork_conversation
from quill.stability import redaction


def pair():
    source = ConversationModel(Session(engine="Original"))
    source.start_turn("Question")
    selected = source.append(RecordKind.ANSWER, "Source")
    source.finish("completed")
    preview = prepare_fork(source, 1)
    draft = fork_draft_text(preview)
    reviewed = capture_reviewed_source(source, selected.id, preview, draft)
    assert reviewed is not None
    models = [
        new_fork_conversation(ForkConnection(connection, name, name, "model")).model
        for connection, name in (("own_key", "Own key"), ("copilot", "Copilot"))
    ]
    lineages = [ForkLineage.bind_fresh(reviewed, model) for model in models]
    assert all(lineages)
    return source, models, lineages, draft


def settle(model, instruction, text):
    model.start_turn(instruction)
    model.append(RecordKind.ANSWER, text)
    model.finish("completed")


def test_two_exact_first_messages_and_distinct_actual_replies_are_read_only(monkeypatch):
    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())
    redaction.remember_secret("Private-Example-Secret")
    source, models, lineages, draft = pair()
    for model, answer in zip(models, ("First", "Second\nPrivate-Example-Secret"), strict=True):
        settle(model, draft + "New request", answer)
    before = tuple(model.turns for model in (source, *models))
    replies = [
        independent_fork_reply(source, model, lineage)
        for model, lineage in zip(models, lineages, strict=True)
    ]
    display = independent_fork_text(*replies)
    assert "Reply 1, Own key" in display
    assert "Reply 2, Copilot" in display
    assert "First" in display and "Second" in display
    assert "Private-Example-Secret" not in display
    assert "No winner" in display and "not a test result" in display
    assert before == tuple(model.turns for model in (source, *models))
    with pytest.raises(ValueError):
        independent_fork_text(replies[0], replies[0])
    with pytest.raises(ValueError):
        independent_fork_text(
            replies[0], replace(replies[1], reviewed=replace(replies[1].reviewed, turn=9))
        )


def test_different_first_prompts_cannot_compare():
    source, models, lineages, draft = pair()
    for model, request in zip(models, ("Request A", "Request B"), strict=True):
        settle(model, draft + request, "Answer")
    replies = [
        independent_fork_reply(source, model, lineage)
        for model, lineage in zip(models, lineages, strict=True)
    ]
    with pytest.raises(ValueError):
        independent_fork_text(*replies)


@pytest.mark.parametrize("changed", ["later turn", "pending", "declined", "source", "attachment"])
def test_refuse_nonfresh_ambiguous_or_stale(changed):
    source, models, lineages, draft = pair()
    fork = models[0]
    if changed == "attachment":
        fork.start_turn(draft + "Request", attachments=("file",))
        fork.append(RecordKind.ANSWER, "Answer")
        fork.finish("completed")
    else:
        settle(fork, draft + "Request", "Answer")
    if changed == "later turn":
        settle(fork, "More", "More")
    if changed == "pending":
        fork.open_request(RecordKind.APPROVAL, "Waiting")
    if changed == "declined":
        fork.update(fork.records[-1].id, state=RecordState.DECLINED)
    if changed == "source":
        source.update(source.records[-1].id, state=RecordState.DECLINED)
    with pytest.raises(ValueError):
        independent_fork_reply(source, fork, lineages[0])
