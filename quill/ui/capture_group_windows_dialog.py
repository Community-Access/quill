"""Choose which windows of an app QUILL Capture records (Capture PRD, app groups).

"All windows from" an app records every reviewed window of it. This window
lets the person leave some out, in the family's list pattern rather than a
list of check boxes: **Recorded windows** with **Leave out**, then **Left out**
with **Include**. At least one window stays recorded.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import wx

from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.spoken_name import set_spoken_name

__all__ = ["GroupWindowsDialog"]


class GroupWindowsDialog(wx.Dialog):
    """``titles`` are the reviewed windows; ``left_out`` the indexes left out now."""

    def __init__(
        self,
        parent: wx.Window | None,
        app_name: str,
        titles: Sequence[str],
        left_out: set[int],
        *,
        announce: Callable[[str], None] | None = None,
    ) -> None:
        ensure_help_provider()
        super().__init__(parent, title=f"Windows from {app_name}")
        self.SetHelpText(
            "Choose which of this app's windows are recorded. The windows left out "
            "are black in the recording while they are in front."
        )
        self.titles = list(titles)
        self.left_out = set(left_out)
        self._announce = announce or (lambda _text: None)
        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(wx.StaticText(self, label="&Recorded windows"), 0, wx.LEFT | wx.TOP, 8)
        self.recorded = wx.ListBox(self, style=wx.LB_SINGLE)
        set_spoken_name(self.recorded, "Recorded windows")
        self.recorded.SetHelpText(
            "The windows of this app that are recorded, by title. Leave out, after the "
            "list, stops recording the selected one."
        )
        outer.Add(self.recorded, 1, wx.EXPAND | wx.ALL, 8)
        self.leave_out = wx.Button(self, label="&Leave out")
        self.leave_out.SetHelpText(
            "Stop recording the selected window. At least one window stays recorded."
        )
        self.leave_out.Bind(wx.EVT_BUTTON, lambda _e: self._move(self.recorded, include=False))
        outer.Add(self.leave_out, 0, wx.LEFT | wx.RIGHT, 8)

        outer.Add(wx.StaticText(self, label="Lef&t out"), 0, wx.LEFT | wx.TOP, 8)
        self.skipped = wx.ListBox(self, style=wx.LB_SINGLE)
        set_spoken_name(self.skipped, "Left out")
        self.skipped.SetHelpText(
            "Windows of this app that are not recorded: each is black in the recording "
            "while it is in front. Include, after the list, records the selected one again."
        )
        outer.Add(self.skipped, 1, wx.EXPAND | wx.ALL, 8)
        self.include = wx.Button(self, label="&Include")
        self.include.SetHelpText("Record the selected window again.")
        self.include.Bind(wx.EVT_BUTTON, lambda _e: self._move(self.skipped, include=True))
        outer.Add(self.include, 0, wx.LEFT | wx.RIGHT, 8)

        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(self, wx.ID_OK)
        ok.SetHelpText("Keep this choice for the recording.")
        cancel = wx.Button(self, wx.ID_CANCEL)
        cancel.SetHelpText("Close without changing which windows are recorded.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetSizerAndFit(outer)
        self._fill()
        self.recorded.SetFocus()

    def _indexes(self, include: bool) -> list[int]:
        return [i for i in range(len(self.titles)) if (i not in self.left_out) == include]

    def _fill(self, *, recorded: int = 0, skipped: int = 0) -> None:
        for box, include, keep in (
            (self.recorded, True, recorded),
            (self.skipped, False, skipped),
        ):
            rows = [self.titles[i] for i in self._indexes(include)]
            box.Set(rows or ["(none)"])
            box.SetSelection(min(keep, len(rows) - 1) if rows else 0)
            box.Enable(bool(rows))
        self.leave_out.Enable(len(self._indexes(True)) > 1)
        self.include.Enable(bool(self._indexes(False)))

    def _move(self, box: wx.ListBox, *, include: bool) -> None:
        rows = self._indexes(not include)
        position = box.GetSelection()
        if not 0 <= position < len(rows):
            return
        index = rows[position]
        if not include and len(self._indexes(True)) <= 1:
            self._announce("At least one window stays recorded.")
            return
        if include:
            self.left_out.discard(index)
        else:
            self.left_out.add(index)
        self._fill(recorded=position if not include else 0, skipped=position if include else 0)
        count = len(self._indexes(True))
        recorded = f"{count} window{'s' if count != 1 else ''} recorded"
        verb = "Included" if include else "Left out"
        # The moved row leaves the focused list; say where it went (GATE-13).
        self._announce(f"{verb}: {self.titles[index]}. {recorded}.")
