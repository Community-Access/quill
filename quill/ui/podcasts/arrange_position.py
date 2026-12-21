"""Keyboard-first Move to Position dialog shared by the Cast row surfaces."""

from __future__ import annotations

from typing import Any

TITLE = "Move to Position"


def choose_position(parent: Any, name: str, current: int, total: int) -> int | None:
    import wx

    from quill.ui.accessible_names import set_accessible_name
    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
    from quill.ui.spin_value import spin_value

    dialog = wx.Dialog(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    try:
        root = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(dialog, label=f"{name.replace('&', '&&')}, {current} of {total}")
        label.Wrap(dialog.FromDIP(380))
        root.Add(label, 0, wx.ALL, 10)
        root.Add(wx.StaticText(dialog, label="&Move to:"), 0, wx.LEFT | wx.RIGHT, 10)
        choice = wx.Choice(dialog, choices=["Top", "Bottom", "Position number"])
        choice.SetSelection(2)
        set_accessible_name(choice, "Move to")
        choice.SetHelpText(
            "Choose Top, Bottom or Position number. Tab to enter the number, or press "
            "Enter to move. Escape leaves the order unchanged."
        )
        root.Add(choice, 0, wx.EXPAND | wx.ALL, 10)
        prompt = f"Position, 1 to {total}"
        root.Add(wx.StaticText(dialog, label=f"&{prompt}:"), 0, wx.LEFT | wx.RIGHT, 10)
        number = wx.SpinCtrl(dialog, min=1, max=total, initial=current)
        set_accessible_name(number, prompt)
        number.SetHelpText(
            "The current position is selected. Type the new position and press Enter."
        )
        number.SetSelection(-1, -1)
        root.Add(number, 0, wx.EXPAND | wx.ALL, 10)
        choice.Bind(wx.EVT_CHOICE, lambda _event: number.Enable(choice.GetSelection() == 2))
        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(dialog, wx.ID_OK, label="Move")
        ok.SetHelpText("Moves this row to the chosen position in the same list.")
        cancel = wx.Button(dialog, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Returns to the selected row without changing its position.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        dialog.SetSizerAndFit(root)
        apply_modal_ids(
            dialog, affirmative_id=wx.ID_OK, affirmative_label="Move", cancel_id=wx.ID_CANCEL
        )
        ok.SetDefault()
        choice.SetFocus()
        if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
            return None
        selected = choice.GetSelection()
        return int(spin_value(number)) if selected == 2 else (1, total)[selected]
    finally:
        dialog.Destroy()
