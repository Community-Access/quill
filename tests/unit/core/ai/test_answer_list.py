"""Phase 1 Answer List projection over actual Phase 0 conversation records."""

from __future__ import annotations

from quill.core.ai.answer_list import (
    AnswerListProjection,
    answer_rows,
    next_waiting,
    reply_quote,
    review_message,
    spoken_recent,
)
from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    RecordKind,
    RecordState,
    Session,
)
from quill.ui.agent_views_host import AgentViewsHost, ViewPosition


def _model() -> ConversationModel:
    return ConversationModel(Session(id="conversation", engine="Copilot"))


def test_message_rows_hide_background_steps_and_keep_full_review() -> None:
    model = _model()
    user = model.start_turn("Fix the tests")
    model.append(RecordKind.STEP, "Thinking")
    model.append(RecordKind.TOOL_CALL, "Reading tests")
    waiting = model.open_request(RecordKind.APPROVAL, "Run the checks?")
    raw = "**Done.**\n```python\na = 1\nb = 2\n```"
    answer = model.append(RecordKind.ANSWER, raw, speaker="AI")
    rows = answer_rows(model)
    assert [row.id for row in rows] == [user.id, waiting.id, answer.id]
    assert rows[0].label == "Message 1 of 3, You: Fix the tests"
    assert rows[1].label == "Message 2 of 3, Approval waiting: Run the checks?"
    assert rows[2].label == "Message 3 of 3, Copilot: Done. Code block, Python, 2 lines."
    assert review_message(model, answer.id).plain_text == raw
    assert model.record(answer.id).full_text == raw
    assert "Newest, Message 3 of 3, Copilot" in spoken_recent(model, 1)
    assert reply_quote(model, user.id) == "> Fix the tests\n\n"


def test_huge_row_keeps_whole_message_not_announcement_summary() -> None:
    model = _model()
    answer = model.append(RecordKind.ANSWER, "First. " + "word " * 100)
    assert "more words" in answer.speech_text
    (row,) = answer_rows(model)
    assert row.label.count("word") == 100
    assert "more words" not in row.label


def test_formatted_review_preserves_text_and_uses_safe_existing_renderer() -> None:
    model = _model()
    raw = (
        "# Heading\n- item\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n\n"
        "<script>alert(1)</script>\n\n![remote](https://example.invalid/p.png)"
    )
    answer = model.append(RecordKind.ANSWER, raw)
    review = review_message(model, answer.id, formatted=True)
    assert review.plain_text == raw
    html = review.formatted_html
    assert html is not None
    assert '<h3 id="heading">Heading</h3>' in html
    assert "<table" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "https://example.invalid/p.png" not in html
    assert review_message(model, answer.id).formatted_html is None


def test_only_structured_review_choices_count_and_do_not_claim_writes_succeeded() -> None:
    model = _model()
    model.start_turn("Edit files")
    model.append(RecordKind.FILE_CHANGE, "Model claimed 99 files changed")
    proposed = model.append(RecordKind.FILE_CHANGE, "a.py")
    model.set_changes(proposed.id, Change("a.py", "edited", (), None))
    accepted_a = model.append(RecordKind.FILE_CHANGE, "b.py")
    model.set_changes(accepted_a.id, Change("b.py", "edited", (), True, (True,)))
    same_file = model.append(RecordKind.FILE_CHANGE, "b.py again")
    model.set_changes(same_file.id, Change("b.py", "edited", (), True, (True, False)))
    declined = model.append(RecordKind.FILE_CHANGE, "c.py")
    model.set_changes(declined.id, Change("c.py", "edited", (), False, (False,)))
    answer = model.append(RecordKind.ANSWER, "Review complete.")
    rows = answer_rows(model)
    labels = {row.id: row.label for row in rows}
    assert "Proposed change:" in labels[proposed.id]
    assert "Accepted file change:" in labels[accepted_a.id]
    assert "Change declined:" in labels[declined.id]
    assert "Accepted 1 file change." in labels[answer.id]
    assert not any("99 files changed" in label for label in labels.values())


def test_model_event_refresh_preserves_focused_row_and_reading_anchor() -> None:
    model = _model()
    first = model.start_turn("Do the work.")
    answer = model.append(RecordKind.ANSWER, "One\nTwo\nThree.")
    assert first.id != answer.id
    # The existing views host owns the native position. Projection updates do
    # not mutate it or request an announcement, selection/focus change or reset.
    position = ViewPosition(answer.id, "review", 6, (4, 7))
    projection = AnswerListProjection(model)
    host = AgentViewsHost(model, lambda _record: None)
    updates = []
    host.attach(
        lambda event: updates.append(projection.refresh_event(event, focused_id=position.record_id))
    )
    first_label = projection.rows[1].label
    plain = review_message(model, answer.id).plain_text
    for i in range(48):
        model.append(RecordKind.STEP, f"Working {i}")
    model.start_turn("Another question.")
    last = model.append(RecordKind.ANSWER, "A new answer.")
    assert projection.rows[1].label == first_label
    assert projection.rows[1].id == position.record_id
    assert position.caret == 6 and position.selection == (4, 7)
    assert review_message(model, position.record_id).plain_text == plain
    assert all(update.reorder is None and not update.remove_ids for update in updates)
    assert all(answer.id not in {row.id for row in update.replace} for update in updates)
    assert updates[-1].append[-1].id == last.id
    update = projection.refresh()
    assert "of 4" in next(row for row in update.replace if row.id == answer.id).label
    host.close()


def test_waiting_jump_uses_current_pending_state_not_a_frozen_label() -> None:
    model = _model()
    one = model.open_request(RecordKind.QUESTION, "First?")
    two = model.open_request(RecordKind.APPROVAL, "Second?")
    projection = AnswerListProjection(model)
    projection.refresh()
    assert next_waiting(model) == one.id
    assert next_waiting(model, one.id) == two.id
    assert next_waiting(model, two.id) == one.id
    model.resolve_request(one.id, accepted=True)
    changes = projection.refresh(focused_id=one.id)
    assert "Question waiting" in changes.rows[0].label  # no disruptive focus re-name
    assert next_waiting(model) == two.id  # action uses actual model
    assert "Question answered" in projection.refresh().rows[0].label
    model.resolve_request(two.id, accepted=False)
    assert next_waiting(model) is None
    assert model.record(two.id).state is RecordState.DECLINED
