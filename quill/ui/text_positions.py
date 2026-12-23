"""Positions in a text control, as the control counts them, and back.

A multi-line ``wx.TextCtrl`` on Windows counts positions in UTF-16 code units,
and a **plain** one (no ``TE_RICH2``) also counts every line break as two,
because the control holds CR LF while ``GetValue`` returns ``\n``. A rich edit
counts a break as one. So an index into ``GetValue()`` is not a position the
control understands, and using one lands the caret a character early for every
line above it -- silently, which is the worst way to be wrong.

These two count the units themselves: UTF-16 code units on Windows, and a
line break as two positions when the control holds CR LF -- which they tell
from the control's own ``GetLastPosition``, so they are right for plain and
rich boxes alike. They used to ask ``XYToPosition`` and ``PositionToXY``, and
those count **visual** lines in a box that wraps: on any page whose lines are
longer than the window is wide, a caret, a selection or a correction landed
in the wrong place (found 2026-12-22, building QUILL Scan's spelling).
(``quill.core.text_units`` converts UTF-16 only, and is for the editors,
which are rich.)

Written for QUILL Scan's editor; shared since 2026-12-07, when read-only boxes
across the family became plain edit controls.
"""

import wx

__all__ = ["control_position", "text_index"]


def _wide(character):
    """Positions one character takes: two for a UTF-16 surrogate pair on Windows."""
    return 2 if wx.Platform == "__WXMSW__" and ord(character) > 0xFFFF else 1


def _units(text):
    return sum(_wide(character) for character in text)


def _break(control):
    """Positions one line break takes in *control*: 1, or 2 when it holds CR LF.

    Told from the control's own value, never from the *text* a caller passed:
    a caller may pass only a prefix of the value (``scan_book.editor_offset``),
    and a prefix says nothing about how the whole box counts its breaks.
    """
    if wx.Platform != "__WXMSW__":
        return 1
    value = control.GetValue()
    breaks = value.count("\n")
    if not breaks:
        return 1
    return 2 if control.GetLastPosition() == _units(value) + breaks else 1


def control_position(control, text, index):
    """The position *control* uses for character *index* of *text* (its value)."""
    prefix = text[: max(0, index)]
    breaks = prefix.count("\n")
    return _units(prefix) + (breaks * (_break(control) - 1) if breaks else 0)


def text_index(control, text, position):
    """The index in *text* (the control's value) of control *position*."""
    width = _break(control) if "\n" in text else 1
    here = 0
    for index, character in enumerate(text):
        if here >= position:
            return index
        here += width if character == "\n" else _wide(character)
    return len(text)
