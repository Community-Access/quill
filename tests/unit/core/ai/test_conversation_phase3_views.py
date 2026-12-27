"""Offline shared-model projection acceptance for the five Phase 3 readers."""

from quill.core.ai.conversation_changes_view import (
    DiffStyle,
    change_file_rows,
    change_hunk_rows,
    review_hunk,
)
from quill.core.ai.conversation_compact_views import (
    BrailleProjection,
    braille_status,
    guided_answer,
    whole_word_parts,
)
from quill.core.ai.conversation_document import DocumentAppendProjection, document_blocks
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.conversation_outline import OutlineProjection, initially_expanded_turn
from quill.core.ai.diff_review import DiffHunk


def test_outline_pending_stable_and_deferred_label_catches_up():
    model = ConversationModel()
    model.start_turn("Give me a plan")
    pending = model.append(RecordKind.APPROVAL, "May I change it?", state=RecordState.PENDING)
    projection = OutlineProjection(model)
    projection.refresh()
    selected = next(row for row in projection.rows if row.id == pending.id)
    assert projection.waiting_record_id() == pending.id
    model.update(pending.id, state=RecordState.DONE)
    assert (
        next(row for row in projection.refresh(focused_id=pending.id).rows if row.id == pending.id)
        == selected
    )
    assert "settled" in next(row for row in projection.refresh().rows if row.id == pending.id).label
    assert projection.waiting_record_id() is None
    assert initially_expanded_turn(model)


def test_document_appends_and_preserves_exact_existing_span():
    model = ConversationModel()
    record = model.start_turn("Question")
    view = DocumentAppendProjection(model)
    original = view.refresh()
    span = view.for_id(record.id)
    assert span and span.exact_body and original[span.start : span.end] == "Question"
    for i in range(200):
        model.append(RecordKind.ANSWER, f"answer {i}")
        original += view.refresh()
    assert view.for_id(record.id) == span
    assert view.refresh() == ""
    assert "answer 199" in original
    assert len({block.id for block in document_blocks(model)}) == len(document_blocks(model))


def test_changes_review_is_not_execution():
    model = ConversationModel()
    model.start_turn("Edit")
    hunk = DiffHunk(0, "changed", ("before",), ("after",), 1)
    record = model.append(
        RecordKind.FILE_CHANGE, "Proposal", change=Change("doc.md", "edit", (hunk,), True)
    )
    assert "Accepted for application" in change_file_rows(model)[0].label
    assert change_hunk_rows(model, record.id)[0].id == f"{record.id}:hunk:0"
    for style in DiffStyle:
        text = review_hunk(model, record.id, 0, style)
        assert "before" in text and "after" in text
    assert model.change_for(record.id).accepted is True


def test_compact_rows_whole_words_and_guided_original_kept():
    model = ConversationModel()
    model.start_turn("Ask")
    model.append(RecordKind.STEP, "Check")
    model.set_state(SessionState.WORKING)
    assert braille_status(model).compact == "W1"
    text = "First sentence. Second sentence. Third sentence."
    answer = model.append(RecordKind.ANSWER, text)
    view = BrailleProjection(model, max_chars=10)
    rows = view.refresh().rows
    assert " ".join(whole_word_parts(text, 10)) == text
    assert len({row.id for row in rows}) == len(rows)
    guided = guided_answer(model)
    assert guided and guided.record_id == answer.id and guided.plain_text == text
    assert guided.announcement == "First sentence. Full answer below."
    assert guided.braille_announcement == guided.announcement
    assert model.record(answer.id).full_text == text
