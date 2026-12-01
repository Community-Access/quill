"""Read-only text you read: reports, results, details, logs, help, transcripts.

Every multi-line read-only ``wx.TextCtrl`` in the family that holds something
to *read* is built here, by :func:`reading_field`, and added to its sizer by
:func:`add_reading_field`. ``tests/unit/ui/test_reading_field_gate.py`` fails
on a new one built any other way.

It exists because each of the 260-odd such boxes used to pick its own size, and
most picked a small one -- a fixed ``size=(420, 90)``, a sizer proportion of
0, or nothing at all, so the box was only as big as the buttons around it.
A screen-reader user arrowing through one heard every line; the sighted
person beside them saw three of them at a time (reported 2026-12-01: "the
read-only edit fields are not showing a lot of text as you arrow down"). One
constructor fixes all of them at the source:

- **Sized in characters, from the control's own font.** The minimum is
  ``min_chars`` average characters wide and ``min_lines`` lines tall, measured
  with ``GetCharWidth``/``GetCharHeight``, so a listener who has turned the
  system font up gets a bigger box rather than the same box with less in it.
  Those measurements are already in real pixels; only the fixed allowance for
  the border and scroll bar goes through :func:`quill.ui.dpi.dip` (GATE-DPI).
  The minimum is capped to a share of the display's work area, so a big font
  on a small screen never pushes a window off it.
- **Grows with its window.** :func:`add_reading_field` adds it with
  proportion 1 and ``wx.EXPAND``; the minimum is a floor, not the size.
- **Word-wrapped.** No horizontal scroll bar unless the caller asks for one
  (``wrap=False``) for text whose columns matter: a diff, code, a log.
- **Named.** The accessible name goes through
  :func:`quill.ui.spoken_name.set_spoken_name`, which reaches the Windows
  accessibility layer even when a caller has no visible label before the
  ``TextCtrl``. The existing window name stays available for F1 help.

``rich`` chooses the native control. ``False`` (the default) is the plain
multi-line EDIT control that most of these boxes already were; JAWS reads it
line by line (the Prompt Library preview was moved off RichEdit for that in
2026-06). ``True`` is RichEdit (``TE_RICH2``), which some boxes chose so the
value reaches UI Automation (the crash-recovery preview); ``urls=True``
implies it, since only RichEdit can detect links.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip, work_area
from quill.ui.spoken_name import set_spoken_name

if TYPE_CHECKING:
    import wx

#: How many lines a reading field shows before it scrolls, at its smallest.
READING_LINES = 20

#: How many average characters wide it is, at its smallest: a little wider
#: than a line of a book, so a sentence reads as a sentence.
READING_CHARS = 80

#: Room for the border, the inner margin and the vertical scroll bar, in DIPs.
_FRAME_ALLOWANCE = (28, 10)

#: The most of the display's work area one field's *minimum* may claim.
_MAX_WIDTH_SHARE = 0.8
_MAX_HEIGHT_SHARE = 0.5

#: How much of the work area :func:`size_window_for_reading` gives a window,
#: and the largest size it will give one (in DIPs) on a very big display.
READING_WINDOW_SHARE = 0.75
READING_WINDOW_MAX = (1280, 960)


def reading_style(*, rich: bool = False, urls: bool = False, wrap: bool = True) -> int:
    """The window style for a reading field (see the module docstring)."""
    import wx

    style = wx.TE_MULTILINE | wx.TE_READONLY
    if rich or urls:
        style |= wx.TE_RICH2
    if urls:
        style |= wx.TE_AUTO_URL
    style |= wx.TE_WORDWRAP if wrap else wx.HSCROLL | wx.TE_DONTWRAP
    return style


def _work_area_size(window: Any) -> tuple[int, int] | None:
    try:
        _x, _y, width, height = work_area(window)
    except Exception:  # noqa: BLE001 - sizing must never stop a window opening
        return None
    if width <= 0 or height <= 0:
        return None
    return width, height


def reading_min_size(
    ctrl: Any, *, min_lines: int = READING_LINES, min_chars: int = READING_CHARS
) -> wx.Size:
    """The smallest size that shows *min_lines* lines of *min_chars* characters.

    Measured from *ctrl*'s current font, so call it again after ``SetFont``.
    """
    import wx

    char_width = max(1, int(ctrl.GetCharWidth()))
    char_height = max(1, int(ctrl.GetCharHeight()))
    width = char_width * min_chars + dip(ctrl, _FRAME_ALLOWANCE[0])
    height = char_height * min_lines + dip(ctrl, _FRAME_ALLOWANCE[1])
    area = _work_area_size(ctrl)
    if area is not None:
        width = min(width, int(area[0] * _MAX_WIDTH_SHARE))
        height = min(height, int(area[1] * _MAX_HEIGHT_SHARE))
    return wx.Size(width, height)


def reading_field(
    parent: Any,
    value: str = "",
    *,
    name: str,
    min_lines: int = READING_LINES,
    min_chars: int = READING_CHARS,
    urls: bool = False,
    rich: bool = False,
    wrap: bool = True,
    monospace: bool = False,
    extra_style: int = 0,
) -> wx.TextCtrl:
    """A multi-line read-only box of text to read, sized to be read.

    *name* is its accessible name (a visible label's text is fine: the ``&``
    and trailing colon are dropped). *monospace* sets a fixed-pitch font of
    the same size before the box is measured. *extra_style* is OR'd in for
    the rare flag a caller needs (``wx.TE_NOHIDESEL``, a border).
    """
    import wx

    style = reading_style(rich=rich, urls=urls, wrap=wrap) | extra_style
    ctrl = wx.TextCtrl(parent, value=value, style=style)
    set_accessible_name(ctrl, name)
    set_spoken_name(ctrl, name)
    if monospace:
        font = ctrl.GetFont()
        ctrl.SetFont(wx.Font(wx.FontInfo(font.GetPointSize()).Family(wx.FONTFAMILY_TELETYPE)))
    ctrl.SetMinSize(reading_min_size(ctrl, min_lines=min_lines, min_chars=min_chars))
    return ctrl


def add_reading_field(sizer: Any, ctrl: Any, *, flag: int | None = None, border: int = 0) -> Any:
    """Add *ctrl* to *sizer* so it grows with the window: proportion 1, EXPAND.

    *flag* holds the border sides (``wx.ALL`` when omitted); ``wx.EXPAND`` is
    always added. *border* is in real pixels, as ``Sizer.Add`` takes it.
    """
    import wx

    sides = wx.ALL if flag is None else flag
    return sizer.Add(ctrl, 1, sides | wx.EXPAND, border)


def _needed_size(window: Any) -> wx.Size:
    """The size *window* needs to show everything in it.

    ``GetBestSize`` answers that only for a window with a sizer of its own; a
    frame holding one panel answers with the panel's current size instead, so
    the panel is asked, plus the frame's border and title bar.
    """
    import wx

    best = window.GetBestSize()
    if window.GetSizer() is not None:
        return best
    children = [c for c in window.GetChildren() if not isinstance(c, wx.TopLevelWindow)]
    children = [c for c in children if not isinstance(c, (wx.MenuBar, wx.StatusBar, wx.ToolBar))]
    if len(children) != 1:
        return best
    inner = children[0].GetBestSize()
    frame = window.GetSize() - window.GetClientSize()
    return wx.Size(
        max(best.width, inner.width + frame.width), max(best.height, inner.height + frame.height)
    )


def size_window_for_reading(
    window: Any,
    *,
    share: float = READING_WINDOW_SHARE,
    largest: tuple[int, int] = READING_WINDOW_MAX,
) -> None:
    """Give a window that holds a reading field a generous first size, centred.

    About three quarters of its display's work area, no bigger than *largest*
    DIPs and never smaller than what its sizer needs. Call it once, after the
    sizer is set, and only for a window with no saved size of its own.
    """
    import wx

    area = _work_area_size(window)
    if area is None:
        return
    width = min(int(area[0] * share), dip(window, largest[0]))
    height = min(int(area[1] * share), dip(window, largest[1]))
    best = _needed_size(window)
    floor = wx.Size(min(best.width, area[0]), min(best.height, area[1]))
    window.SetMinSize(floor)  # dragged smaller than this, its buttons would be cut off
    width = min(max(width, best.width), area[0])
    height = min(max(height, best.height), area[1])
    window.SetSize(wx.Size(width, height))
    window.CentreOnParent()
