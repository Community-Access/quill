"""Record-relative position in the Classic transcript (#2611), wx-free.

Classic prefixes some messages with a speaker and describes long replies by
their beginning; Answer List exposes the original text. Only map exact
rendered text and identifiable message body spans. If the old answer was
abbreviated, remember its identity but do not invent a character position.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.conversation_model import ConversationModel


@dataclass(frozen=True, slots=True)
class ClassicSpan:
    record_id: str
    start: int
    end: int
    body_start: int | None
    body_end: int | None


def spans(model: ConversationModel, text: str) -> tuple[ClassicSpan, ...]:
    """Find Classic spans only if this model exactly reconstructs the control."""

    entries: list[ClassicSpan] = []
    pieces: list[str] = []
    offset = 0
    for record in model.records:
        classic = record.classic_text
        if classic is None:
            continue
        if pieces:
            pieces.append("\n\n")
            offset += 2
        classic = classic.strip().replace("\r\n", "\n")
        full_text = record.full_text.replace("\r\n", "\n")
        start = offset
        offset += len(classic)
        index = classic.find(full_text)
        body_start = start + index if index >= 0 else None
        body_end = body_start + len(full_text) if body_start is not None else None
        entries.append(ClassicSpan(record.id, start, offset, body_start, body_end))
        pieces.append(classic)
    return tuple(entries) if "".join(pieces) == text else ()


def at_offset(items: tuple[ClassicSpan, ...], offset: int) -> ClassicSpan | None:
    if not items:
        return None
    return next((item for item in items if offset <= item.end), items[-1])
