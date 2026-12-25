"""The layout probe for AI dialogs: geometry as data, at 100, 150 and 200 percent (#2590).

A low-vision developer needs the approval and review windows to stay readable
when Windows scales them, and nobody on the project can look. So this probe
looks with arithmetic instead of eyes: it builds a window on made-up data,
lays it out, and records every control's rectangle. :func:`problems` then
names any control that

- **overlaps** another control,
- is **cut off** (smaller than the text it has to show), or
- lies **outside its window**.

No picture is taken and no pixel is compared: this is layout only, so it has
no baseline to go stale.

**Scale.** A test cannot change the monitor's scale, so the probe reproduces
what a larger scale does to a layout: every size that goes through
``FromDIP`` or :mod:`quill.ui.dpi` is multiplied (GATE-DPI is what makes every
size go through one of them), and every control's font is enlarged by the same
factor. The sizers then do exactly the work they would do on a 150 or 200
percent display.

**High Contrast.** A theme repaints a control only when the control has not
chosen its own colours, so the probe records every control that set a
foreground or background colour of its own, and :func:`contrast_problems`
fails on any. High Contrast changes colours, not metrics, so its geometry is
the 100 percent geometry.

What this cannot see -- what is actually drawn, a focus rectangle, a real
theme, a window moved between two monitors -- is a written check for a person
in ``docs/qa/screen-reader-checks-2026-10.md``.

Idea from Kelly Ford's The Chat Place (``tools/ui_probe.py`` and
``tests/test_ui_probe.py``, MIT). Re-implemented for wxPython; no code copied.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import wx

SCALES: tuple[float, ...] = (1.0, 1.5, 2.0)

#: Windows that only hold other windows: they overlap their children by design.
_CONTAINERS = (wx.Panel, wx.StaticBox, wx.Notebook, wx.SplitterWindow, wx.TopLevelWindow)
#: Controls whose whole label must fit: a clipped one cannot be read.
_LABELLED = (wx.Button, wx.CheckBox, wx.RadioButton, wx.ToggleButton)
_TOLERANCE = 2


@contextmanager
def at_scale(scale: float) -> Iterator[None]:
    """Multiply every DIP conversion by *scale* while a window is built."""
    from quill.ui import dpi

    if scale == 1.0:
        yield
        return
    real_factor = dpi.scale_factor
    real_from_dip = vars(wx.Window)["FromDIP"]

    def factor(window: Any = None) -> float:
        return real_factor(window) * scale

    def from_dip(*args: Any) -> Any:
        value = real_from_dip(*args)
        if isinstance(value, wx.Size):
            return wx.Size(round(value.width * scale), round(value.height * scale))
        if isinstance(value, wx.Point):
            return wx.Point(round(value.x * scale), round(value.y * scale))
        return round(value * scale)

    dpi.scale_factor = factor  # type: ignore[assignment]
    wx.Window.FromDIP = from_dip  # type: ignore[method-assign]
    try:
        yield
    finally:
        dpi.scale_factor = real_factor  # type: ignore[assignment]
        wx.Window.FromDIP = real_from_dip  # type: ignore[method-assign]


def _descendants(window: Any) -> Iterator[Any]:
    for child in window.GetChildren():
        if isinstance(child, wx.TopLevelWindow):
            continue  # a window of its own, probed on its own
        yield child
        yield from _descendants(child)


def _enlarge_fonts(top: Any, scale: float) -> None:
    for window in (top, *_descendants(top)):
        font = window.GetFont()
        if font.IsOk():
            font.SetFractionalPointSize(font.GetFractionalPointSize() * scale)
            window.SetFont(font)


def _visible(window: Any, top: Any) -> bool:
    """Shown, and so is every window between it and *top* (which is never on screen here)."""
    while window is not None and window is not top:
        if not window.IsShown():
            return False
        window = window.GetParent()
    return True


def _scrolled(window: Any, top: Any) -> bool:
    parent = window.GetParent()
    while parent is not None and parent is not top:
        if isinstance(parent, wx.ScrolledWindow) or hasattr(parent, "SetupScrolling"):
            return True
        parent = parent.GetParent()
    return False


def _name(window: Any) -> str:
    label = ""
    try:
        label = window.GetLabel()
    except Exception:  # noqa: BLE001 - a control with no label has a name instead
        label = ""
    return (label or window.GetName() or type(window).__name__).replace("&", "")


def _needed(window: Any) -> tuple[int, int]:
    """The least room *window* needs to show what it holds, or ``(0, 0)`` for any size."""
    if isinstance(window, _LABELLED):
        best = window.GetBestSize()
        return best.width, best.height
    line = window.GetCharHeight()
    if isinstance(window, wx.StaticText):
        label = window.GetLabelText()  # without the access key's ampersand
        size = window.GetSize()
        if "\n" in label or size.height >= 2 * line:  # wrapped: its width is its own
            return 0, line
        return window.GetTextExtent(label).width, line
    if isinstance(window, (wx.TextCtrl, wx.ListBox, wx.Choice, wx.ComboBox)):
        return 0, line
    return 0, 0


def measure(top: Any, surface: str, scale: float) -> dict[str, Any]:
    """Lay *top* out as it would be at *scale* and return its geometry as plain data.

    *top* must have been built inside :func:`at_scale` for the same scale.
    """
    fitted = top.GetSize() == top.GetBestSize()  # the window sized itself to its content
    if scale != 1.0:
        _enlarge_fonts(top, scale)
        if fitted and top.GetSizer() is not None:
            top.Fit()
        else:  # a fixed size is a floor, as SetInitialSize makes it: content can widen it
            best, size = top.GetBestSize(), top.GetSize()
            top.SetSize(wx.Size(max(best.width, size.width), max(best.height, size.height)))
    top.Layout()
    for child in _descendants(top):
        if isinstance(child, wx.Panel):
            child.Layout()
    client = top.GetClientSize()
    origin = top.ClientToScreen(wx.Point(0, 0))
    controls: list[dict[str, Any]] = []
    for window in _descendants(top):
        rect = window.GetScreenRect()
        needed = _needed(window)
        controls.append({
            "class": type(window).__name__,
            "name": _name(window)[:60],
            "rect": [rect.x - origin.x, rect.y - origin.y, rect.width, rect.height],
            "needs": [needed[0], needed[1]],
            "visible": _visible(window, top),
            "container": isinstance(window, _CONTAINERS),
            "scrolled": _scrolled(window, top),
            "own_colours": bool(window.UseForegroundColour() or window.UseBackgroundColour()),
        })
    return {
        "surface": surface,
        "scale": scale,
        "title": top.GetTitle(),
        "client": [client.width, client.height],
        "controls": controls,
    }


def _intersects(a: list[int], b: list[int]) -> bool:
    width = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    height = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return width > _TOLERANCE and height > _TOLERANCE


def problems(report: dict[str, Any]) -> list[str]:
    """Every overlap, cut-off and off-window control in one :func:`measure` report."""
    found: list[str] = []
    where = f"{report['surface']} at {round(report['scale'] * 100)} percent"
    width, height = report["client"]
    leaves = [
        c
        for c in report["controls"]
        if c["visible"] and not c["container"] and not c["scrolled"] and c["rect"][2] > 0
    ]
    for control in leaves:
        x, y, w, h = control["rect"]
        label = f"{control['class']} '{control['name']}'"
        if x < -_TOLERANCE or y < -_TOLERANCE:
            found.append(f"{where}: {label} starts outside the window at {x},{y}")
        if x + w > width + _TOLERANCE or y + h > height + _TOLERANCE:
            found.append(
                f"{where}: {label} runs outside the window "
                f"(ends {x + w},{y + h}; the window is {width} by {height})"
            )
        need_w, need_h = control["needs"]
        if w + _TOLERANCE < need_w or h + _TOLERANCE < need_h:
            found.append(f"{where}: {label} is cut off ({w} by {h}, needs {need_w} by {need_h})")
    for index, first in enumerate(leaves):
        for second in leaves[index + 1 :]:
            if _intersects(first["rect"], second["rect"]):
                found.append(
                    f"{where}: {first['class']} '{first['name']}' overlaps "
                    f"{second['class']} '{second['name']}'"
                )
    return found


def contrast_problems(report: dict[str, Any]) -> list[str]:
    """Controls a High Contrast theme cannot repaint: they chose their own colours."""
    return [
        f"{report['surface']}: {c['class']} '{c['name']}' sets its own colours"
        for c in report["controls"]
        if c["own_colours"]
    ]


def probe(build: Callable[[], Any], surface: str, scale: float) -> dict[str, Any]:
    """Build one window at *scale*, measure it, destroy it."""
    with at_scale(scale):
        top = build()
        try:
            return measure(top, surface, scale)
        finally:
            top.Destroy()


def capture_modal(run: Callable[[], Any]) -> Callable[[], Any]:
    """A builder for a dialog that a function builds and shows itself.

    *run* is called with ``ShowModal`` replaced: the dialog it would have shown
    is handed back instead, still alive, and the function is told Cancel.
    """

    def build() -> Any:
        seen: list[Any] = []
        own = vars(wx.Dialog)
        real_show, real_destroy = own["ShowModal"], own.get("Destroy")

        def show_modal(dialog: Any) -> int:
            seen.append(dialog)
            return wx.ID_CANCEL

        wx.Dialog.ShowModal = show_modal  # type: ignore[method-assign]
        wx.Dialog.Destroy = lambda _dialog: True  # type: ignore[method-assign]
        try:
            run()
        finally:
            wx.Dialog.ShowModal = real_show  # type: ignore[method-assign]
            if real_destroy is None:
                del wx.Dialog.Destroy  # inherited again, as it was
            else:
                wx.Dialog.Destroy = real_destroy  # type: ignore[method-assign]
        if not seen:
            raise AssertionError("the function showed no dialog to probe")
        return seen[-1]

    return build
