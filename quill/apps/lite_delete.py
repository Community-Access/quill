"""Edit > Delete for QUILL Lite: say "Deleted" only when something was removed.

``cmd_delete`` used to remove one position and announce success without looking
at what happened. Two ways that was wrong: a character outside the Basic
Multilingual Plane is two positions in the control, so removing one left half
of it behind, and a control that refused the removal still got the cue and the
word. The end-of-document no-op was already handled (#3205).
"""

from __future__ import annotations

from typing import Any


def _width_at(control: Any, start: int) -> int:
    """How many positions the character at *start* takes: 2 for a surrogate pair.

    ``GetRange`` hands the pair back as the **one** character it is, so the test
    is on that character and not on a count of two: asking for two halves found
    none, and Delete went on removing half an emoji (#3195).
    """
    from quill.core.text_units import native_length

    pair = control.GetRange(start, start + 2)
    if not pair:
        return 1
    if 0xD800 <= ord(pair[0]) <= 0xDBFF:  # a control that answers in raw units
        return 2
    return max(1, native_length(pair[0]))


def delete_selection_or_next(window: Any) -> None:
    """Remove the selection, or the next whole character, and say what happened."""
    from quill.core.sound_events import SoundEvent

    control = window.control
    start, end = control.GetSelection()
    if end <= start and start >= control.GetLastPosition():
        window._announce("Nothing to delete")  # #3205: no cue for a no-op
        return
    if end <= start:
        end = start + _width_at(control, start)
    before = control.GetLastPosition()
    control.Remove(start, end)
    if control.GetLastPosition() >= before:
        window._announce("Nothing was deleted")  # the control refused: no cue, no "Deleted"
        return
    window._action(SoundEvent.TEXT_DELETED, "Deleted")
