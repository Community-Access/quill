"""Did typed text arrive as it was typed? (#5122)

``SendInput`` reports how many key events Windows *accepted*, not what the
target made of them. Windows 11 Notepad's editor (``RichEditD2DPT``) loses
and garbles fast typing now and then -- ``café ✓ na✓ve ✓`` for
``café — naïve ✓``, ``bye way`` for ``by the way`` -- while every event is
accepted, so the transaction used to report success for text that was wrong.

When the target can show the text on either side of its caret, the
transaction reads that and compares it with what was sent. If it does not
match, the result is "check it", never success. A target that cannot show its
text keeps the old answer: the keys were accepted, which is all anyone can
know.

The editors known to garble fast typing are given the clipboard instead,
which arrived exactly every time in the on-screen check (PR #5108). The paste
keeps every clipboard-restore guarantee of the paste path, and the same
read-back confirms that the paste landed.

Windows-only callers, but the logic here is pure and testable anywhere.
"""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum

from quill.core.external_text import TargetSnapshot

__all__ = [
    "Arrival",
    "ReadAround",
    "TYPE_SETTLE_S",
    "check_arrival",
    "prefers_clipboard",
    "wait_for_arrival",
]

#: ``(target, characters_before, characters_after) -> (before, after)``: the
#: text either side of the target's caret, or ``None`` when it cannot be read.
ReadAround = Callable[[TargetSnapshot, int, int], "tuple[str, str] | None"]

#: The longest we wait for typed text to show up before saying "check it".
TYPE_SETTLE_S = 1.0
_POLL_S = 0.05
#: Extra characters read on each side. UIA may count a line break as one
#: character or two, so read a little more than the payload.
_SLACK = 16

#: Editor classes that garble fast typing (lower case). They are given the
#: clipboard instead of keystrokes.
BURST_MANGLING_CLASSES: frozenset[str] = frozenset({"richeditd2dpt"})


class Arrival(Enum):
    """What a read-back says about the text that was just sent."""

    ARRIVED = "arrived"
    MISSING = "missing"
    UNKNOWN = "unknown"


def prefers_clipboard(target: TargetSnapshot) -> bool:
    """Whether *target* is an editor that should be pasted into, not typed into."""
    return target.control_class.strip().lower() in BURST_MANGLING_CLASSES


def _normalised(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0b", "\n")


def check_arrival(
    target: TargetSnapshot, payload: str, caret_steps: int, read: ReadAround
) -> Arrival:
    """Whether the text around the caret is *payload*, with the caret
    *caret_steps* characters before its end."""
    steps = min(max(0, int(caret_steps)), len(payload))
    head, tail = payload[: len(payload) - steps], payload[len(payload) - steps :]
    try:
        around = read(target, len(head) + _SLACK, len(tail) + _SLACK)
    except Exception:  # noqa: BLE001 - a reader that fails cannot tell
        return Arrival.UNKNOWN
    if around is None:
        return Arrival.UNKNOWN
    before, after = around
    if _normalised(before).endswith(_normalised(head)) and _normalised(after).startswith(
        _normalised(tail)
    ):
        return Arrival.ARRIVED
    return Arrival.MISSING


def wait_for_arrival(
    target: TargetSnapshot,
    payload: str,
    caret_steps: int,
    read: ReadAround,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
    settle_s: float = TYPE_SETTLE_S,
) -> Arrival:
    """Read back until *payload* shows up or *settle_s* passes.

    The target handles the keys after ``SendInput`` returns, so the first
    read can come too soon. This waits for the text, within a time limit.
    It is asked only after a read before sending worked, so a read that
    fails now (a busy target) is not "cannot tell". It counts as not seen
    yet, and at the deadline it is ``MISSING``, never success.
    """
    deadline = clock() + max(0.0, settle_s)
    while True:
        if check_arrival(target, payload, caret_steps, read) is Arrival.ARRIVED:
            return Arrival.ARRIVED
        if clock() >= deadline:
            return Arrival.MISSING
        sleep(_POLL_S)
