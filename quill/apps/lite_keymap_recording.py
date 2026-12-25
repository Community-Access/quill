"""Record a Key in QUILL Lite's Keyboard Manager: reading a chord, and leaving.

Two halves of one question -- "what does this key already do?" -- kept out of
``lite_keymap_editor.py``, which is at its size budget:

* :func:`chord_from_event` turns a key event into the chord it names.
* :class:`RecordingExitMixin` is how recording *ends*: by its button, by
  Escape, or by Tab, and what is said for each (#3176).
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["RecordingExitMixin", "chord_from_event"]


def _describe_modifiers(event: wx.KeyEvent) -> list[str]:
    modifiers = []
    if event.ControlDown():
        modifiers.append("Ctrl")
    if event.ShiftDown():
        modifiers.append("Shift")
    if event.AltDown():
        modifiers.append("Alt")
    return modifiers


#: wx key codes that are only ever a modifier, so a recorder must ignore them
#: rather than reporting "Ctrl" as a chord the moment Ctrl goes down.
_MODIFIER_CODES = frozenset({wx.WXK_CONTROL, wx.WXK_SHIFT, wx.WXK_ALT, wx.WXK_WINDOWS_LEFT})

#: Key codes whose name is not what ``chr()`` would give.
_SPECIAL_CODES: dict[int, str] = {
    wx.WXK_UP: "Up",
    wx.WXK_DOWN: "Down",
    wx.WXK_LEFT: "Left",
    wx.WXK_RIGHT: "Right",
    wx.WXK_HOME: "Home",
    wx.WXK_END: "End",
    wx.WXK_PAGEUP: "PageUp",
    wx.WXK_PAGEDOWN: "PageDown",
    wx.WXK_INSERT: "Insert",
    wx.WXK_DELETE: "Delete",
    wx.WXK_BACK: "Back",
    wx.WXK_TAB: "Tab",
    wx.WXK_RETURN: "Return",
    wx.WXK_NUMPAD_ENTER: "Return",
    wx.WXK_ESCAPE: "Escape",
    wx.WXK_SPACE: "Space",
}
_SPECIAL_CODES.update({getattr(wx, f"WXK_F{index}"): f"F{index}" for index in range(1, 25)})


def chord_from_event(event: wx.KeyEvent) -> str:
    """The chord a key event names, or "" while only modifiers are down.

    Reading the event rather than asking the user to type "ctrl plus shift plus
    k" is the whole point of Record: the chord you get is the chord the keyboard
    actually sends, including whichever of the two Alt keys and whatever the
    layout does with punctuation.
    """
    code = event.GetKeyCode()
    if code in _MODIFIER_CODES:
        return ""
    name = _SPECIAL_CODES.get(code)
    if name is None:
        if code < 32 or code > 0x10FFFF:
            return ""
        name = chr(code).upper()
    return "+".join([*_describe_modifiers(event), name])


class RecordingExitMixin:
    """Leaving Record a Key, mixed into the Keyboard Manager.

    The manager supplies ``search``, ``record``, ``status``, ``_recording``,
    ``_announce``, ``_say``, ``_refresh_list`` and ``_selected_handler``.
    """

    search: Any
    record: Any
    status: Any
    _recording: bool
    _announce: Any
    _say: Any
    _refresh_list: Any
    _selected_handler: Any

    def _on_char_hook(self, event: wx.KeyEvent) -> None:
        """Escape and Tab while recording: leave recording, and say so (#3176).

        A dialog takes Tab and Escape before any control's key handler sees
        them, so neither was ever "recorded". What happened instead was worse
        for being silent. Escape pressed its usual button and closed the whole
        Keyboard Manager, with every key changed in it thrown away -- pressed
        only to get out of recording. Tab moved on with recording still on, so
        the box, when you came back to it, swallowed your typing as keys to
        look up. Now both end recording and nothing else: Escape keeps the
        window and your changes, Tab moves to the next control as Tab does.

        Only while the box itself has the keys. Anywhere else in the window
        they are the dialog's, unchanged.
        """
        code = event.GetKeyCode()
        if (
            not self._recording
            or code not in (wx.WXK_ESCAPE, wx.WXK_TAB)
            or event.ControlDown()
            or event.AltDown()
            or not self._box_has_focus()
        ):
            event.Skip()
            return
        if code == wx.WXK_ESCAPE:
            # Not skipped: this Escape is spent on recording, not on the window.
            self._stop_recording()
            self._say("Recording off. No key was changed.")
            return
        self._stop_recording()
        self._say_after_focus("Recording off.")
        event.Skip()  # Tab still moves on, forwards or back

    def _box_has_focus(self) -> bool:
        return wx.Window.FindFocus() is self.search

    def _stop_recording(self) -> None:
        """Recording off, however it was left: the button, the box and the list agree.

        The button comes up, so a reader landing on it says "not pressed". The
        box is emptied, because it holds the last chord asked about, which is
        not a search; and the list shows every command again, still on the row
        it was on, so the command you were about to change is the one selected.
        """
        self._recording = False
        self.record.SetValue(False)
        self.search.ChangeValue("")  # no text event: nothing was searched for
        self._refresh_list("", keep=self._selected_handler())

    def _say_after_focus(self, message: str) -> None:
        """A result said once focus has moved, so the reader's own words come first.

        Tab is about to land on another control and the reader will name it;
        said now, this sentence would be cut off by that, or talk over it. The
        status line changes at once -- that is what braille and the eye read --
        and the speech follows, queued rather than interrupting.
        """
        from quill.ui.main_frame_first_task import SAY_AFTER_MS

        self.status.SetLabel(message)

        def say() -> None:
            try:
                self._announce(message, interrupt=False)
            except TypeError:  # a plain callable with no interrupt switch
                self._announce(message)

        wx.CallLater(SAY_AFTER_MS, say)
