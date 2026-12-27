"""Actual shared view formatters consume a masked reader, not a second conversation."""

from quill.core.ai.answer_list import answer_rows, reply_quote, review_message, spoken_recent
from quill.core.ai.conversation_changes_view import change_hunk_rows, review_hunk
from quill.core.ai.conversation_compact_views import braille_rows, guided_answer
from quill.core.ai.conversation_document import document_blocks, render_document_markdown
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    RecordKind,
    RecordState,
    Session,
)
from quill.core.ai.conversation_outline import outline_nodes
from quill.core.ai.diff_review import DiffHunk
from quill.core.ai.presented_conversation import PresentedConversation, presented_reader

TOKEN = "sk-proj-" + "abc" * 40


def test_all_existing_read_projections_mask_source_without_altering_authority():
    model = ConversationModel(Session(title=TOKEN[:14], folder_or_document="/secret"))
    user = model.start_turn("password='not safe'\nordinary question")
    answer = model.append(
        RecordKind.ANSWER,
        "Ordinary answer\n```python\n" + TOKEN + "\n```",
        speaker="AI",
        classic_text=TOKEN,
    )
    change = model.append(
        RecordKind.FILE_CHANGE,
        "One change",
        change=Change(
            "main.py",
            "modified",
            (DiffHunk(0, "changed", ("raw private before",), ("raw private after",), 1),),
            accepted=True,
            accepted_hunks=(True,),
        ),
    )
    reader = PresentedConversation(model, enabled=True)
    assert reader.session.id == model.session.id
    assert reader.record(user.id).id == user.id
    assert reader.record(answer.id).id == answer.id
    assert reader.record(answer.id).classic_text != TOKEN
    assert reader.code_blocks()[0].record_id == answer.id
    assert reader.change_for(change.id).accepted_hunks == (True,)
    assert reader.change_for(change.id).hunks[0].index == 0
    # Existing projection interfaces are structural at runtime; the ordered
    # host replay must adopt ConversationReader annotations before registration.
    outputs = (
        repr(answer_rows(reader)),
        review_message(reader, answer.id).plain_text,
        reply_quote(reader, answer.id),
        spoken_recent(reader, 10),
        repr(outline_nodes(reader)),
        render_document_markdown(document_blocks(reader)),
        repr(braille_rows(reader)),
        repr(guided_answer(reader, record_id=answer.id)),
        repr(change_hunk_rows(reader, change.id)),
        review_hunk(reader, change.id, 0),
        repr(reader.code_blocks()),
        repr(reader.messages()),
        repr(reader.turns),
    )
    assert all(TOKEN[:14] not in result and "not safe" not in result for result in outputs)
    assert all(
        "raw private before" not in result and "raw private after" not in result
        for result in outputs
    )
    assert "Ordinary answer" in outputs[1]
    assert model.record(answer.id).full_text.endswith(TOKEN + "\n```")
    assert model.change_for(change.id).hunks[0].old_lines == ("raw private before",)
    assert presented_reader(model, enabled=False) is model
    assert not hasattr(reader, "append") and not hasattr(reader, "resolve_request")


def test_private_key_spanning_records_never_exposes_middle_or_derivatives():
    model = ConversationModel()
    model.start_turn("Question")
    reader = PresentedConversation(model, enabled=True)
    events = []
    detach = reader.subscribe(events.append)
    start = model.append(RecordKind.ANSWER, "-----BEGIN PRIVATE KEY-----", speaker="AI")
    middle = model.append(RecordKind.ANSWER, "invisible body", speaker="AI")
    end = model.append(RecordKind.ANSWER, "-----END PRIVATE KEY-----", speaker="AI")
    follow = model.append(RecordKind.ANSWER, "Safe after end", speaker="AI")
    for record in (start, middle, end):
        safe = reader.record(record.id)
        assert (
            safe.full_text
            == safe.summary
            == safe.speech_text
            == safe.braille_text
            == "a key, hidden"
        )
        assert safe.id == record.id
    assert reader.record(follow.id).full_text == "Safe after end"
    req = model.open_request(RecordKind.APPROVAL, "token=secret")
    assert reader.record(req.id).state == RecordState.PENDING
    model.resolve_request(req.id, accepted=False)
    assert reader.record(req.id).state == RecordState.DECLINED
    assert len(events) >= 7
    detach()
    count = len(events)
    model.append(RecordKind.NOTE, "Later")
    assert len(events) == count
