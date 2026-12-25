"""Rain details dialog for QUILL Weather's Recent Rain view."""

from __future__ import annotations

from collections.abc import Callable

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, set_accessible_name
from quill.ui.dpi import dip_size
from quill.ui.weather import reading_box


class RainDetailsDialog:
    def __init__(
        self,
        parent: object,
        *,
        title: str,
        details: str,
        announce: Callable[[str], None],
        on_end_selected: Callable[[int | None], str],
    ) -> None:
        import wx

        self._wx = wx
        self.dialog = wx.Dialog(
            parent,
            title="Recent Rain Details",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        root = wx.BoxSizer(wx.VERTICAL)
        panel = wx.Panel(self.dialog)
        panel_root = wx.BoxSizer(wx.VERTICAL)

        end_label = wx.StaticText(panel, label="&24-hour window end:")
        panel_root.Add(end_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.end_choice = wx.Choice(
            panel,
            choices=[
                "Current latest available",
                "12 AM local",
                "7 AM local",
                "10 AM local",
            ],
        )
        set_accessible_name(self.end_choice, "24-hour window end")
        self.end_choice.SetHelpText(
            "Choose a 24-hour observation end in the weather location's local time."
        )
        panel_root.Add(self.end_choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        panel_root.Add(wx.StaticText(panel, label="&Rain details:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.details = wx.TextCtrl(
            panel,
            style=reading_box.style(wx),
        )
        set_accessible_name(self.details, "Rain details")
        self.details.SetHelpText(
            "Resolved place, coordinates, sources, products, accumulation windows, "
            "valid times, and raw values."
        )
        panel_root.Add(self.details, 1, wx.EXPAND | wx.ALL, 8)

        buttons = wx.StdDialogButtonSizer()
        self.copy_button = wx.Button(panel, label="&Copy Rain Details")
        self.copy_button.SetHelpText("Copy the complete rain details to the clipboard.")
        close_button = wx.Button(panel, wx.ID_CLOSE, label="&Close")
        close_button.SetHelpText("Close Rain Details and return to the Recent Rain view.")
        bind_close_button(self.dialog, close_button, modeless=False)
        buttons.AddButton(self.copy_button)
        buttons.AddButton(close_button)
        buttons.Realize()
        panel_root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(panel_root)
        root.Add(panel, 1, wx.EXPAND)
        self.dialog.SetSizer(root)
        self.dialog.SetMinSize(dip_size(self.dialog, 620, 420))

        apply_modal_ids(
            self.dialog,
            affirmative_id=close_button.GetId(),
            affirmative_label="Close",
            escape_id=close_button.GetId(),
            cancel_id=close_button.GetId(),
            cancel_label="Close",
        )
        close_button.SetDefault()
        self.end_choice.Bind(wx.EVT_CHOICE, lambda _e: self._selected(on_end_selected))
        self.copy_button.Bind(wx.EVT_BUTTON, lambda _e: self._copy())
        close_button.Bind(wx.EVT_BUTTON, lambda _e: self.dialog.EndModal(wx.ID_CLOSE))
        self.end_choice.SetSelection(0)
        self.set_details(details)
        self.details.SetFocus()
        self._announce = announce

    def set_details(self, details: str) -> None:
        if hasattr(self.dialog, "IsBeingDeleted") and self.dialog.IsBeingDeleted():
            return
        self.details.ChangeValue(details)
        self.details.SetInsertionPoint(0)

    def destroy(self) -> None:
        if hasattr(self.dialog, "Destroy") and not (
            hasattr(self.dialog, "IsBeingDeleted") and self.dialog.IsBeingDeleted()
        ):
            self.dialog.Destroy()

    def _selected(self, on_end_selected: Callable[[int | None], str]) -> None:
        index = self.end_choice.GetSelection()
        hour = {1: 0, 2: 7, 3: 10}.get(index)
        updated = on_end_selected(hour)
        if updated:
            self.set_details(updated)

    def _copy(self) -> None:
        from quill.ui.say_commands import set_clipboard_text

        text = self.details.GetValue()
        if set_clipboard_text(text):
            self._announce("Rain details copied to the clipboard.")
        else:
            self._announce("Could not copy. The clipboard is in use by another program. Try again.")
        self.copy_button.SetFocus()

    def show(self) -> int:
        from quill.ui.dialog_contract import show_modal_dialog

        return show_modal_dialog(
            self.dialog,
            "Rain Details",
            announce=self._announce,
        )
