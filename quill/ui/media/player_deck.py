"""The Deck: QUILL Player's main control, which *is* the player (player.md 3.3).

Focus lands here when the Player opens. A screen reader reads it as a slider
whose name is what is playing and whose value is where it is, in words:
"The Return, Chapter 12, slider, 6 hours 42 minutes of 11 hours, paused".

**Why a custom window and not a ``wx.Slider``.** The plan asked to try a slider
subclass first. A native slider only says the right thing if its thumb moves
with the playhead, and every move of a focused slider's value is spoken by the
screen reader -- once a second while a book plays, and again on top of the
Player's own "Forward 5 seconds" sentence. That breaks the single-speaker rule
(the Player says the result of a key once, and nothing else says it too). A
plain window with its own accessible object has no native value to move, so
the reader speaks the name and value when focus arrives or when it is asked
(NVDA+Tab, JAWS Insert+Tab), and the Player's announcement is the only voice
after a key.

**The Deck holds no text** (owner, 2026-12-23). It used to draw the title and
the position as two lines, and JAWS reads drawn text on the arrow keys: Down
read a line of the Deck as well as the new volume. Now it draws only a bar for
how far through the item you are, and the focus ring, in the system colours,
so it reads in high contrast and at any DPI. Its accessible value is empty for
the same reason (see ``PlayerDeckMixin._deck_describe``); the words live in
the status bar, which F6 reads.

The keys are not here. The frame's character hook resolves them through the
shared map's Deck layer (:func:`quill.ui.radio.winamp_keys.resolve_player_action`)
when this window has focus, so the letters work the same from the Playlist, and
the Deck stays a self-contained panel another host could carry (player.md 15, R1).
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.ui.dpi import dip_size

__all__ = ["PlayerDeck"]

#: (name, value): what is playing, and (empty) the value.
Describe = Callable[[], tuple[str, str]]
#: How far through the item, 0 to 1, for the bar.
Progress = Callable[[], float]


def _accessible_class() -> type | None:
    """The Deck's accessible object, or None where wx has no accessibility."""
    accessible = getattr(wx, "Accessible", None)
    if accessible is None:
        return None

    class _DeckAccessible(accessible):  # type: ignore[misc, valid-type]
        def __init__(
            self, window: wx.Window, describe: Describe, help_text: Callable[[], str]
        ) -> None:
            super().__init__(window)
            self._describe = describe
            self._help = help_text

        def GetName(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            if child_id != wx.ACC_SELF:
                return wx.ACC_NOT_IMPLEMENTED, ""
            return wx.ACC_OK, self._describe()[0]

        def GetValue(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            if child_id != wx.ACC_SELF:
                return wx.ACC_NOT_IMPLEMENTED, ""
            return wx.ACC_OK, self._describe()[1]

        def GetRole(self, child_id: int) -> tuple[int, int]:  # noqa: N802 - wx API
            if child_id != wx.ACC_SELF:
                return wx.ACC_NOT_IMPLEMENTED, 0
            return wx.ACC_OK, wx.ROLE_SYSTEM_SLIDER

        def GetDescription(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            # No description: readers speak it on every arrival, and the Deck's
            # key list is a paragraph. F1 gives it on request (GATE-13: say less).
            return wx.ACC_NOT_IMPLEMENTED, ""

    return _DeckAccessible


class PlayerDeck(wx.Window):
    """One focusable window: the item as its name, the position as its value."""

    def __init__(
        self, parent: wx.Window, *, describe: Describe, progress: Progress | None = None
    ) -> None:
        super().__init__(parent, style=wx.BORDER_THEME | wx.FULL_REPAINT_ON_RESIZE, name="Deck")
        self._describe = describe
        self._progress = progress or (lambda: 0.0)
        # Tall enough to find and click at any text size, not only at any
        # DPI: "Make text bigger" grows the font alone.
        line = self.GetTextExtent("Ag")[1]
        self.SetMinSize(wx.Size(-1, max(dip_size(parent, -1, 36)[1], line + self.FromDIP(18))))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        accessible_cls = _accessible_class()
        if accessible_cls is not None and hasattr(self, "SetAccessible"):
            self.SetAccessible(accessible_cls(self, describe, self.GetHelpText))
        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_SET_FOCUS, self._on_focus_changed)
        self.Bind(wx.EVT_KILL_FOCUS, self._on_focus_changed)
        self.Bind(wx.EVT_LEFT_DOWN, self._on_click)

    def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802 - wx API
        return True

    def describe(self) -> tuple[str, str]:
        """What the reader is given: (name, value)."""
        return self._describe()

    def refresh_face(self) -> None:
        """Redraw for sighted listeners. Deliberately silent: no accessibility
        event is raised, so the reader is never told the clock moved."""
        self.Refresh(eraseBackground=False)

    def _on_click(self, event: wx.MouseEvent) -> None:
        self.SetFocus()
        event.Skip()

    def _on_focus_changed(self, event: wx.FocusEvent) -> None:
        self.refresh_face()
        event.Skip()

    def _on_paint(self, _event: wx.PaintEvent) -> None:
        dc = wx.AutoBufferedPaintDC(self)
        background = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)
        dc.SetBackground(wx.Brush(background))
        dc.Clear()
        # The bar: how far through the item. No text, by design (see above).
        margin = self.FromDIP(8)
        width, height = self.GetClientSize()
        room = max(0, width - 2 * margin)
        bar_height = max(4, height - 2 * margin)
        dc.SetPen(wx.Pen(wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT), 1))
        dc.SetBrush(wx.TRANSPARENT_BRUSH)
        dc.DrawRectangle(margin, margin, room, bar_height)
        done = int(room * max(0.0, min(1.0, float(self._progress()))))
        if done > 0:
            dc.SetBrush(wx.Brush(wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT)))
            dc.DrawRectangle(margin, margin, done, bar_height)
        if self.HasFocus():
            # A solid two-pixel ring in the highlight colour: the dotted focus
            # rectangle is too faint to find on a wide window.
            pen_width = max(2, self.FromDIP(2))
            dc.SetPen(wx.Pen(wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT), pen_width))
            dc.SetBrush(wx.TRANSPARENT_BRUSH)
            dc.DrawRectangle(
                pen_width // 2,
                pen_width // 2,
                width - pen_width + 1,
                height - pen_width + 1,
            )
