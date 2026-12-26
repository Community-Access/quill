"""Map native text-control positions to a stable conversation record and back."""

from __future__ import annotations

from typing import Any

from quill.core.ai.classic_view_position import at_offset, spans
from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_views_host import ViewPosition


def text_chars(control: Any, native_index: int) -> int:
    return len(control.GetRange(0, native_index).replace("\r\n", "\n"))


def native_position(control: Any, offset: int) -> int:
    """Native RichEdit counts UTF-16 and line endings differently from Python."""

    low, high = 0, control.GetLastPosition()
    offset = max(0, offset)
    while low < high:
        mid = (low + high) // 2
        if text_chars(control, mid) < offset:
            low = mid + 1
        else:
            high = mid
    return low


def restore_text_range(control: Any, caret: int, selection: tuple[int, int]) -> None:
    start, end = selection
    if start == end:
        control.SetInsertionPoint(native_position(control, caret))
    else:
        control.SetSelection(native_position(control, start), native_position(control, end))


def classic_capture(model: ConversationModel, control: Any, *, reading: bool) -> ViewPosition:
    if not reading:
        return ViewPosition()
    text = control.GetValue().replace("\r\n", "\n")
    caret = text_chars(control, control.GetInsertionPoint())
    item = at_offset(spans(model, text), caret)
    if item is None:
        return ViewPosition(pane="classic")
    if item.body_start is None or item.body_end is None:
        return ViewPosition(item.record_id, "classic")
    start, end = control.GetSelection()
    cap = item.body_end - item.body_start

    def relative(index: int) -> int:
        return max(0, min(cap, index - item.body_start))

    return ViewPosition(
        item.record_id,
        "classic",
        relative(caret),
        (relative(text_chars(control, start)), relative(text_chars(control, end))),
    )


def classic_restore(model: ConversationModel, control: Any, position: ViewPosition) -> None:
    if position.pane not in ("messages", "review", "classic", "sessions"):
        return
    text = control.GetValue().replace("\r\n", "\n")
    item = next((item for item in spans(model, text) if item.record_id == position.record_id), None)
    if item is not None:
        if item.body_start is None or item.body_end is None:
            restore_text_range(control, item.start, (item.start, item.start))
        else:
            base = item.body_start
            cap = item.body_end - base
            caret = base + min(cap, position.caret)
            start, end = (base + min(cap, offset) for offset in position.selection)
            restore_text_range(control, caret, (start, end))
    control.SetFocus()
