"""QUILL Player's Play History window: what played, newest first.

A list and three buttons. Enter (or Play) reopens the chosen item; Remove
takes one row off, and Clear History all of them, which the window says
in words because nothing on screen moves focus to say it. Close leaves it.
The host passes its announcer, and reads :meth:`chosen_row` and
:meth:`removed_rows` afterwards.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["PlayHistoryDialog"]


class PlayHistoryDialog(wx.Dialog):
    """The history rows, ready to reopen."""

    def __init__(
        self,
        parent: wx.Window | None,
        rows: list[str],
        *,
        announce: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(
            parent, title="Play History", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.SetMinSize(dip_size(self, 460, 340))
        self._rows = list(rows)
        self._announce = announce or (lambda _text: None)
        self._removed: set[int] = set()
        self._shown = list(range(len(rows)))

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Recently played:"), 0, wx.LEFT | wx.TOP, 10)
        self._list = wx.ListBox(self, choices=self._rows, style=wx.LB_SINGLE)
        set_spoken_name(self._list, "Recently played")
        self._list.SetHelpText(
            "What you played, newest first: the title and when it started. "
            "Press Enter to play the item again, from where you left it. "
            "Delete removes the row."
        )
        if self._rows:
            self._list.SetSelection(0)
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.EndModal(wx.ID_OK))
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        play = wx.Button(self, wx.ID_OK, label="&Play")
        play.SetHelpText("Play the chosen item again, from where you left it.")
        remove = wx.Button(self, label="Re&move")
        remove.SetHelpText("Take the chosen row off the history. The file itself is untouched.")
        remove.Bind(wx.EVT_BUTTON, lambda _e: self._remove_chosen())
        clear = wx.Button(self, label="C&lear History")
        clear.SetHelpText("Take every row off the history. No file is touched.")
        clear.Bind(wx.EVT_BUTTON, lambda _e: self._clear())
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close the history without playing anything.")
        for button in (play, remove, clear):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.SetSizer(root)
        self.Layout()
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        bind_close_button(self, close, modeless=False)
        self._list.SetFocus()

    # -- what the host reads ---------------------------------------------------

    def chosen_row(self) -> int:
        """The history row chosen, counting the rows as they were; -1 for none."""
        shown = self._list.GetSelection()
        return self._shown[shown] if 0 <= shown < len(self._shown) else -1

    def removed_rows(self) -> set[int]:
        return set(self._removed)

    # -- editing ----------------------------------------------------------------

    def _on_list_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_DELETE and not event.HasAnyModifiers():
            self._remove_chosen()
            return
        event.Skip()

    def _remove_chosen(self) -> None:
        shown = self._list.GetSelection()
        if not 0 <= shown < len(self._shown):
            return
        self._removed.add(self._shown.pop(shown))
        self._list.Delete(shown)
        if self._shown:
            self._list.SetSelection(min(shown, len(self._shown) - 1))
        else:
            self._announce("Removed. The history is empty.")

    def _clear(self) -> None:
        count = len(self._shown)
        self._removed.update(self._shown)
        self._shown = []
        self._list.Clear()
        self._list.SetFocus()
        self._announce(f"History cleared: {count} item{'s' if count != 1 else ''}.")
