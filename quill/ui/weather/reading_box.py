"""Read-only text boxes sized for reading, not for a glance, and plain for braille.

Every multi-line read-only box in Quill Weather is built with :func:`style` and
sized with :func:`fit`. Two reports shaped it.

**Plain, not rich (2026-12, Weather 3.0.1).** A braille user with JAWS 2027
found every Weather report blank on the display: a cursor on an empty line
while speech read the text correctly. A probe of the same controls, run twice
with a real display, showed every RichEdit box (``RICHEDIT50W``, what
``TE_RICH2`` creates) blank in JAWS braille and every plain ``EDIT`` box
correct, line and cursor both -- with or without a JAWS settings file aimed at
RichEdit. NVDA reads both kinds, so plain costs it nothing. So the style is
``TE_MULTILINE | TE_READONLY | TE_WORDWRAP``: no ``TE_RICH2``, and no
``TE_AUTO_URL`` either, because only RichEdit can find links and asking for
them would bring the blank display back. No Weather box ever made links
clickable, so nothing was lost.

**Long text goes in after the box is made.** wxMSW cannot create a plain
``EDIT`` holding more than 64 KB of initial text: ``CreateWindowEx`` fails and
wx quietly builds a RichEdit instead, which would bring the bug back for long
reports only. So a caller creates the box empty and fills it with
``ChangeValue`` (or ``SetValue``) afterwards; never pass ``value=`` to the
constructor. Filled that way a plain box holds the longest report (measured
with 150,000 characters; wx lifts the control's 30,000-character typing limit
itself when text is set, and a read-only box takes no typing).
``tests/unit/ui/weather/test_plain_reading_boxes.py`` pins both.

**Sized to read.** A listener reported that the boxes showed only a few lines
as they arrowed down: each had a fixed pixel height that held two or three
lines of a report that runs to dozens. Now each box is at least about 80
characters wide and as many lines tall as its content deserves, measured from
the box's own font -- so it is right at every DPI without converting anything
twice (GATE-DPI: a size computed from a text extent is already in real pixels)
-- and is given the spare space in its window (proportion 1, ``wx.EXPAND``) by
its caller.

Why not :func:`quill.ui.read_only_text.reading_field`: it is plain by default
too, but it passes its text to the constructor (the 64 KB trap above) and sizes
by a different rule. Kept local so Weather's boxes change in one place.
"""

from __future__ import annotations

from typing import Any

__all__ = ["fit", "position", "size_window", "style"]


def style(wx: Any) -> int:
    """Multi-line, read-only and word-wrapped, in the plain EDIT control.

    Never ``TE_RICH2`` or ``TE_AUTO_URL``: see the module docstring.
    """
    return int(wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)


def position(box: Any, text: str, offset: int) -> int:
    """The box's own position for character *offset* of *text*.

    The plain EDIT control stores each line break as two characters, where
    RichEdit and a Python string count one, so a string offset put the caret
    one character early per line before it. Line and column do not help: the
    EDIT control counts wrapped lines. Windows also counts UTF-16 units, so
    each supplementary character in a location label takes two positions.
    GTK uses the same character offsets as the Python report.
    """
    import wx

    before = text[: max(0, offset)]
    if wx.Platform != "__WXMSW__":
        return len(before)
    units = len(before.encode("utf-16-le", errors="surrogatepass")) // 2
    if box.GetWindowStyleFlag() & (wx.TE_RICH | wx.TE_RICH2):
        return units
    return units + before.count("\n")


def fit(box: Any, *, columns: int = 80, lines: int = 22) -> None:
    """Make *box* at least *columns* characters wide and *lines* lines tall."""
    import wx

    from quill.ui.dpi import dip

    width, _height = box.GetTextExtent("x" * columns)
    margin = dip(box, 28)  # the scroll bar and the box's own border
    # Never larger than the screen allows: at a large text size 80 columns by 22
    # lines would push the window's edge, and the lines below the box, off it.
    area = wx.Display(max(0, wx.Display.GetFromWindow(box))).GetClientArea()
    width = min(width + margin, area.GetWidth() * 4 // 5)
    height = min(box.GetCharHeight() * lines + margin, area.GetHeight() // 2)
    box.SetMinSize((width, height))


def size_window(window: Any, fraction: float = 0.75) -> None:
    """Open *window* at *fraction* of its display's work area, centred."""
    import wx

    index = wx.Display.GetFromWindow(window) if window.GetParent() is not None else 0
    area = wx.Display(index if index >= 0 else 0).GetClientArea()
    window.SetSize(int(area.GetWidth() * fraction), int(area.GetHeight() * fraction))
    window.CentreOnScreen()
