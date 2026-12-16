"""Move To...: QUILL Player's way across a long list (M, player.md 10.5).

One field. Type a place -- "1", "top", "last" -- or part of a title, with
"after" or "before" in front if it matters ("after storm"). The matching places
are listed below it as you type; a moment after typing stops, how many there
are and the first one is said, because the list is not where focus is. Enter
moves the item to the first place, or Down goes into the list, where the screen
reader reads each place itself (one speaker: the field's own Up and Down would
re-read the typed line over anything said here), and Enter there moves it to
the highlighted one.

What a place is, and its words, is decided in
:func:`quill.core.media.list_moves.find_places`; this dialog only asks and
shows. It is shown through the host's ``_show_modal_dialog`` (GATE-16).
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.media.list_moves import Place
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name

__all__ = ["MoveToDialog"]


class MoveToDialog(wx.Dialog):
    """Ask where the selected item goes; :meth:`chosen` answers the place."""

    def __init__(
        self,
        parent: wx.Window,
        *,
        what: str,
        find: Callable[[str], list[Place]],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, title="Move To")
        self._find = find
        self._announce = announce
        self._places: list[Place] = []

        outer = wx.BoxSizer(wx.VERTICAL)
        shown = what.replace("&", "&&")  # a title's & is not an access key
        prompt = wx.StaticText(self, label=f"&Move {shown} to (a place, or part of a title):")
        outer.Add(prompt, 0, wx.ALL, 8)
        self._field = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self._field, f"Move {what} to")
        self._field.SetHelpText(
            "Type a place -- 1 for the top, last for the bottom, or any number -- or "
            "part of a title, with after or before in front, such as after storm. "
            "Enter moves it to the first place that matches; Down goes to the list "
            "of matching places to choose another."
        )
        self._field.Bind(wx.EVT_TEXT, self._on_text)
        self._field.Bind(wx.EVT_TEXT_ENTER, self._on_enter)
        self._field.Bind(wx.EVT_KEY_DOWN, self._on_key)
        outer.Add(self._field, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        outer.Add(wx.StaticText(self, label="Matching &places:"), 0, wx.LEFT | wx.TOP, 8)
        self._list = wx.ListBox(self, name="Matching places")
        set_accessible_name(self._list, "Matching places")
        self._list.SetHelpText(
            "Every place that matches what you typed, as its position and the "
            "item it would follow. Enter moves the item to the highlighted one."
        )
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, self._on_enter)
        self._list.Bind(wx.EVT_CHAR, self._on_list_char)
        self._pending: wx.CallLater | None = None
        outer.Add(self._list, 1, wx.EXPAND | wx.ALL, 8)

        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(outer)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="Move", cancel_id=wx.ID_CANCEL
        )
        # The Move button, and Enter from the list, go through the same check as
        # Enter in the field: with no place chosen it says so instead of closing.
        self.Bind(wx.EVT_BUTTON, self._on_enter, id=wx.ID_OK)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
        self._field.SetFocus()

    # -- typing -----------------------------------------------------------

    def _on_text(self, _event: object = None) -> None:
        self._places = self._find(self._field.GetValue())
        self._list.Set([place.said for place in self._places])
        if self._places:
            self._list.SetSelection(0)
        if self._pending is not None:
            self._pending.Stop()
            self._pending = None
        if self._field.GetValue().strip():
            # Once typing rests: the list is not where focus is, so nothing else
            # would say what matched.
            self._pending = wx.CallLater(400, self._say_matches)

    def _on_destroy(self, event: wx.WindowDestroyEvent) -> None:
        if self._pending is not None and event.GetEventObject() is self:
            self._pending.Stop()
            self._pending = None
        event.Skip()

    def _say_matches(self) -> None:
        self._pending = None
        if not self._places:
            self._announce("No place matches.")
            return
        count = len(self._places)
        many = f"{count} places. " if count > 1 else ""
        self._announce(f"{many}{self._places[0].said}")

    def _on_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() != wx.WXK_DOWN or not self._places:
            event.Skip()
            return
        if self._pending is not None:
            self._pending.Stop()
            self._pending = None
        self._list.SetFocus()  # the reader reads the highlighted place itself

    def _on_list_char(self, event: wx.KeyEvent) -> None:
        """Typing in the list goes on typing in the field."""
        code = event.GetUnicodeKey()
        if code >= 32 and not (event.ControlDown() or event.AltDown()):
            self._field.SetFocus()
            self._field.AppendText(chr(code))
            return
        event.Skip()

    def _on_enter(self, _event: object = None) -> None:
        if self._pending is not None:
            self._pending.Stop()
            self._pending = None
        if self.chosen() is None:
            self._announce("No place matches. Type a number, last, or part of a title.")
            return
        self.EndModal(wx.ID_OK)

    # -- the answer --------------------------------------------------------

    def chosen(self) -> Place | None:
        index = self._list.GetSelection()
        if 0 <= index < len(self._places):
            return self._places[index]
        return None

    def type_text(self, text: str) -> None:
        """Type *text* as the listener would (tests, and a host's first guess)."""
        self._field.SetValue(text)
        self._on_text()
