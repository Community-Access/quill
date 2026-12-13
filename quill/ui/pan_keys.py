"""Slider keys for a stereo position spin box, and the position said in words.

A stereo position is a number from -100 (full left) through 0 (center) to 100
(full right). A spin box keeps the exact-number route -- type 35 and it is 35
-- and this module adds what a slider would give, without taking that away:

* Up and Down step by one, as the spin box always has. Up raises the number,
  which is towards the right.
* Page Up and Page Down step by ten, Page Up matching Up: towards the right.
* Home is full left (-100) and End full right (100), the way a horizontal
  slider's start and end lie. (A volume slider's Home is its top,
  :mod:`quill.ui.slider_keys`; a position has no top, only two sides.)

After a key moves the position, the new position is said in the words of
:func:`quill.core.demo_pan.pan_label` -- "30% left", "Center" -- because the
reader speaks only the digits, and "-30" read aloud is easy to mishear as
"30". Held keys are coalesced: each move restarts a short wait, and only the
position the keys came to rest on is said. Nothing is said when the box gets
focus or while digits are typed: the reader already speaks both (GATE-13).
The words go through the caller's ``announce``, which in every app is the
announcement service, so they are brailled as well (GATE-BRAILLE).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.demo_pan import pan_label
from quill.stability.wx_dispatch import call_later_safely
from quill.ui.spin_value import spin_value

__all__ = ["PAN_PAGE", "PAN_SETTLE_MS", "PanPositionKeys", "pan_key_target"]

PAN_LOW, PAN_HIGH = -100, 100
#: Page Up and Page Down move this far.
PAN_PAGE = 10
#: How long the keys must rest before the position is said.
PAN_SETTLE_MS = 300

_ARROWS = frozenset({wx.WXK_UP, wx.WXK_DOWN, wx.WXK_NUMPAD_UP, wx.WXK_NUMPAD_DOWN})
_PAGE_UP = frozenset({wx.WXK_PAGEUP, wx.WXK_NUMPAD_PAGEUP})
_PAGE_DOWN = frozenset({wx.WXK_PAGEDOWN, wx.WXK_NUMPAD_PAGEDOWN})
_HOME = frozenset({wx.WXK_HOME, wx.WXK_NUMPAD_HOME})
_END = frozenset({wx.WXK_END, wx.WXK_NUMPAD_END})


def pan_key_target(key_code: int, value: int) -> int | None:
    """Where Page Up, Page Down, Home or End take *value*; None for any other key."""
    if key_code in _PAGE_UP:
        return min(PAN_HIGH, value + PAN_PAGE)
    if key_code in _PAGE_DOWN:
        return max(PAN_LOW, value - PAN_PAGE)
    if key_code in _HOME:
        return PAN_LOW
    if key_code in _END:
        return PAN_HIGH
    return None


class PanPositionKeys:
    """Bind the slider keys to *spin* and say where they leave it."""

    def __init__(
        self,
        spin: Any,
        announce: Callable[[str], None] | None,
        *,
        schedule: Callable[[int, Callable[[], None]], Any] | None = None,
    ) -> None:
        self._spin = spin
        self._announce = announce
        self._schedule = schedule or self._call_later
        self._pending: Any = None
        spin.Bind(wx.EVT_CHAR_HOOK, self.on_key)

    @staticmethod
    def _call_later(delay_ms: int, func: Callable[[], None]) -> Any:
        return call_later_safely(delay_ms, func, name="Stereo position")

    def on_key(self, event: Any) -> None:
        """Move on Page Up, Page Down, Home and End; let Up and Down step natively."""
        if event.HasAnyModifiers():
            event.Skip()
            return
        code = event.GetKeyCode()
        if code in _ARROWS:
            event.Skip()  # the spin box steps by one itself; say where it lands
            self.moved()
            return
        target = pan_key_target(code, int(spin_value(self._spin)))
        if target is None:
            event.Skip()
            return
        self._spin.SetValue(target)
        self.moved()

    def moved(self) -> None:
        """The position moved by a key or a button: say it once the moves stop."""
        if self._announce is None:
            return
        pending, self._pending = self._pending, None
        if pending is not None:
            try:
                pending.Stop()
            except Exception:  # noqa: BLE001 - a timer already gone needs no stopping
                pass
        self._pending = self._schedule(PAN_SETTLE_MS, self._speak)

    def _speak(self) -> None:
        self._pending = None
        if self._announce is None:
            return
        try:
            value = int(spin_value(self._spin))
        except RuntimeError:  # the dialog closed before the keys came to rest
            return
        self._announce(pan_label(value))
