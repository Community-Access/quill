"""Read-only text boxes sized for reading, not for a glance.

A listener reported that Weather's read-only fields showed only a few lines as
they arrowed down: each was given a fixed pixel height (48, 140, 150) that held
two or three lines of a report that runs to dozens. A sighted listener and a
low-vision one saw a slot; braille and the review cursor still worked, but the
window was telling the eye the report was short.

Now every multi-line read-only box in Weather is:

* a plain EDIT box, not RichEdit, and word-wrapped (no horizontal scroll bar),
  so no line runs off the edge. Plain, because a braille tester's probe runs
  (2026-12-05/06, JAWS 2027, Structured mode) showed every RICHEDIT50W box blank
  on the display -- only a cursor -- while the same text in a plain EDIT box was
  right every time; no JAWS configuration change fixed RichEdit. NVDA brailles
  both kinds correctly, so plain loses nothing there. wx raises a plain box's
  text limit on its own as the text grows, so long reports are not cut off.
  Clickable links need RichEdit, so ``links=True`` alone still asks for it;
* at least about 80 characters wide and as many lines tall as its content
  deserves, measured from the box's own font -- so it is right at every DPI
  without converting anything twice (GATE-DPI: a size computed from a text
  extent is already in real pixels);
* given the spare space in its window (proportion 1, ``wx.EXPAND``) by its caller.

Kept small and local on purpose: a family-wide helper is coming, and this is
the one place Weather will switch over.
"""

from __future__ import annotations

from typing import Any

__all__ = ["fit", "size_window", "style"]


def style(wx: Any, *, links: bool = False) -> int:
    """Multi-line, read-only, plain EDIT and word-wrapped.

    Plain so JAWS shows the text on a braille display (it shows RichEdit
    boxes blank). Only *links* asks for RichEdit, because ``TE_AUTO_URL``
    needs it; no Weather window passes it today.
    """
    flags = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP
    return flags | wx.TE_RICH2 | wx.TE_AUTO_URL if links else flags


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
