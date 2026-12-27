"""A read-only explanation of the exact turn represented by a Guided answer."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.core.ai.spoken_answer import speakable_answer


@dataclass(frozen=True, slots=True)
class GuidedTurnReview:
    session_id: str
    record_id: str
    turn: int
    text: str


def guided_turn_review(
    model: ConversationModel, *, session_id: str, record_id: str
) -> GuidedTurnReview | None:
    """Describe recorded facts only; never infer a write or call a provider."""
    if model.session.id != session_id:
        return None
    try:
        record = model.record(record_id)
    except KeyError:
        return None
    if record.kind not in (RecordKind.ANSWER, RecordKind.ERROR, RecordKind.LIMIT):
        return None
    turn = next((item for item in model.turns if item.number == record.turn), None)
    if turn is None or not any(row is record for row in turn.records):
        return None
    chunks = [f"Turn {turn.number}."]
    if turn.instruction:
        chunks.append("You asked: " + speakable_answer(turn.instruction))
    # Only the latest turn has the model's current session state. Historical
    # turns may have ended differently; no separate final-state marker exists.
    if model.turns and model.turns[-1] is turn:
        chunks.append(f"Current task status: {model.session.state.value}.")
    else:
        chunks.append("This is an earlier turn. Its final task status is not separately recorded.")
    requests = tuple(
        row for row in turn.records if row.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
    )
    if requests:
        waiting = sum(row.state is RecordState.PENDING for row in requests)
        settled = sum(row.state is RecordState.DONE for row in requests)
        declined = sum(row.state is RecordState.DECLINED for row in requests)
        chunks.append(
            f"Questions and requests recorded: {waiting} waiting, "
            f"{settled} settled, {declined} declined or withdrawn."
        )
    changes = tuple(
        change for row in turn.records if (change := model.change_for(row.id)) is not None
    )
    if changes:
        accepted = sum(change.accepted is True for change in changes)
        rejected = sum(change.accepted is False for change in changes)
        pending = sum(change.accepted is None for change in changes)
        chunks.append(
            f"File review decisions recorded: {accepted} accepted in full or part, "
            f"{rejected} rejected, {pending} not settled. "
            "A review decision is not confirmation that a file was written."
        )
    else:
        chunks.append("No file review decision is recorded for this turn.")
    label = {
        RecordKind.ANSWER: "Recorded answer",
        RecordKind.ERROR: "Recorded problem",
        RecordKind.LIMIT: "Recorded limit",
    }[record.kind]
    chunks.append(f"{label}: {speakable_answer(record.full_text)}")
    return GuidedTurnReview(session_id, record_id, turn.number, "\n\n".join(chunks))
