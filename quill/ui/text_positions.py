"""Positions in a text control, as the control counts them, and back.

A multi-line ``wx.TextCtrl`` on Windows counts positions in UTF-16 code units,
and a **plain** one (no ``TE_RICH2``) also counts every line break as two,
because the control holds CR LF while ``GetValue`` returns ``\n``. A rich edit
counts a break as one. So an index into ``GetValue()`` is not a position the
control understands, and using one lands the caret a character early for every
line above it -- silently, which is the worst way to be wrong.

These two go through ``XYToPosition`` and ``PositionToXY``, which the control
answers in its own units whatever its style, so they are right for plain and
rich boxes alike. (``quill.core.text_units`` converts UTF-16 only, and is for
the editors, which are rich.)

Written for QUILL Scan's editor; shared since 2026-12-07, when read-only boxes
across the family became plain edit controls.
"""

import wx

__all__ = ["control_position", "text_index"]


def _units(text):
    return len(text.encode("utf-16-le")) // 2 if wx.Platform == "__WXMSW__" else len(text)


def control_position(control, text, index):
    """The position *control* uses for character *index* of *text* (its value)."""
    prefix = text[:index]
    line = prefix.count("\n")
    column = prefix.rsplit("\n", 1)[-1]
    return control.XYToPosition(0, line) + _units(column)


def text_index(control, text, position):
    """The index in *text* (the control's value) of control *position*."""
    _ok, column, line = control.PositionToXY(position)
    lines = text.split("\n")
    if line >= len(lines):
        return len(text)
    row = lines[line]
    if wx.Platform == "__WXMSW__":
        column = len(row.encode("utf-16-le")[: column * 2].decode("utf-16-le", "ignore"))
    return sum(len(item) + 1 for item in lines[:line]) + min(column, len(row))
