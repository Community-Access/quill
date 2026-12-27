"""Explain only the recorded selected action, never invent an agent's motive."""

from __future__ import annotations

from collections.abc import Callable

from quill.core.ai.conversation_model import ConversationModel, RecordKind

_ACTIONS = frozenset({
    RecordKind.PLAN,
    RecordKind.STEP,
    RecordKind.TOOL_CALL,
    RecordKind.COMMAND,
    RecordKind.FILE_CHANGE,
    RecordKind.ERROR,
})


def explain_record(
    model: ConversationModel, record_id: str, *, redact: Callable[[str], str]
) -> str | None:
    try:
        record = model.record(record_id)
    except KeyError:
        return None
    if record.kind not in _ACTIONS:
        return None
    text = redact(record.full_text).strip()
    reason = next(
        (
            redact(line.partition(":")[2]).strip()
            for line in record.full_text.splitlines()
            if line.casefold().startswith("reason:") and line.partition(":")[2].strip()
        ),
        "",
    )
    title = f"Recorded {record.kind.value}, turn {record.turn}, status {record.state.value}."
    if reason:
        title += f" The recorded reason was: {reason}"
    else:
        title += " No separate reason was recorded."
    return f"{title}\n\nRecorded action or result:\n{text}" if text else title
