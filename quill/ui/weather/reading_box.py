"""Read-only text boxes sized for reading, not for a glance.

A listener reported that Weather's read-only fields showed only a few lines as
they arrowed down: each was given a fixed pixel height (48, 140, 150) that held
two or three lines of a report that runs to dozens. A sighted listener and a
low-vision one saw a slot; braille and the review cursor still worked, but the
window was telling the eye the report was short.

Now every multi-line read-only box in Weather is:

* rich (``TE_RICH2``), so long text is not truncated at 64 KB and a screen
  reader's review cursor walks it by line, and word-wrapped (no horizontal
  scroll bar), so no line runs off the edge;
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
    """Multi-line, read-only, rich and word-wrapped; links clickable when asked."""
    flags = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.TE_WORDWRAP
    return flags | wx.TE_AUTO_URL if links else flags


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
