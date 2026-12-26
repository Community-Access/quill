"""Session list sorting and oldest pending decision, with stable row IDs."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from quill.core.ai import conversation_model
from quill.core.ai.agent_session_projection import SessionListProjection, waiting_requests
from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session, SessionState


def _model(name: str, state: SessionState, minute: int) -> ConversationModel:
    return ConversationModel(
        Session(
            id=name,
            title=f"Task {name}",
            folder_or_document=f"{name}.md",
            engine="Codex",
            state=state,
            last_active=datetime(2026, 12, 26, 12, minute, tzinfo=UTC),
            unread_count=2,
        )
    )


def test_needs_you_first_then_last_active_and_tiebreak_id() -> None:
    one = _model("a", SessionState.IDLE, 20)
    two = _model("b", SessionState.NEEDS_YOU, 10)
    three = _model("c", SessionState.WORKING, 30)
    four = _model("d", SessionState.IDLE, 20)
    projection = SessionListProjection()
    rows = projection.refresh([four, one, three, two]).rows
    assert [row.id for row in rows] == ["b", "c", "a", "d"]
    assert rows[0].group == "Needs you"
    assert rows[0].label == (
        "1 of 4: Task b, b.md, Codex, Needs you, 2 unread, Last active 2026-12-26 12:10 UTC"
    )
    assert rows[1].group == "Other sessions"


def test_live_updates_do_not_move_rows_under_the_reader() -> None:
    one = _model("a", SessionState.IDLE, 20)
    two = _model("b", SessionState.IDLE, 10)
    projection = SessionListProjection()
    initial = projection.refresh([one, two])
    focused = initial.rows[0]
    one.session = replace(one.session, title="A new title", unread_count=3)
    two.set_state(SessionState.NEEDS_YOU)
    three = _model("c", SessionState.NEEDS_YOU, 40)
    changes = projection.refresh([one, two, three], reading=True, focused_id=focused.id)
    assert [row.id for row in changes.rows] == ["a", "b", "c"]
    assert changes.reorder is None
    assert changes.rows[0] == focused
    assert "Needs you" in changes.rows[1].label
    assert changes.rows[1].group == "Other sessions"
    assert changes.append[0].id == "c"
    assert changes.append[0].group == "Other sessions"
    assert "3 of 3" in changes.append[0].label
    # When the reader leaves the list the newest now-waiting session rises.
    after = projection.refresh([one, two, three])
    assert after.reorder is not None
    assert set(after.reorder[:2]) == {"b", "c"}
    assert after.reorder[-1] == "a"
    assert "A new title" in after.rows[-1].label
    assert after.rows[-1].label.startswith("3 of 3")


def test_removal_diff_and_duplicate_session_id_are_explicit() -> None:
    one = _model("a", SessionState.IDLE, 20)
    two = _model("b", SessionState.IDLE, 10)
    projection = SessionListProjection()
    projection.refresh([one, two])
    changes = projection.refresh([two], reading=True, focused_id="a")
    assert changes.remove_ids == ("a",)
    assert changes.reorder is None
    assert changes.rows[0].id == "b"
    with pytest.raises(ValueError):
        projection.refresh([two, two])


def test_oldest_waiting_is_request_timestamp_not_latest_session_activity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Clock:
        current = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)

        @classmethod
        def now(cls, _tz: object) -> datetime:
            cls.current += timedelta(seconds=1)
            return cls.current

    monkeypatch.setattr(conversation_model, "datetime", Clock)
    first = _model("a", SessionState.IDLE, 0)
    second = _model("b", SessionState.IDLE, 0)
    early = first.open_request(RecordKind.QUESTION, "Early?")
    later = second.open_request(RecordKind.APPROVAL, "Later?")
    # A late raw event or new output does not change which request is oldest.
    first.append(RecordKind.STEP, "still waiting")
    assert first.session.last_active > second.session.last_active
    queue = waiting_requests([second, first, first])
    assert [(item.session_id, item.record_id) for item in queue] == [
        ("a", early.id),
        ("b", later.id),
    ]
    first.resolve_request(early.id, accepted=False)
    assert [item.record_id for item in waiting_requests([first, second])] == [later.id]
