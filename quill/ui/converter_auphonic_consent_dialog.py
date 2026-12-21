"""The two small windows Save as Preset and Audition share: a consent text and a name.

**Consent** (:class:`ConsentDialog`) is a read-only text whose default button is
Cancel, never the action: Enter says No. It is the consent screen for Save as
Preset (it writes to the Auphonic account) and for Audition (it bills credit),
and each caller supplies its own words. **Save as** (:class:`SavePresetDialog`)
asks for the preset's name and whether to create a new preset or update the one
chosen. Nothing is contacted from either.

Access keys are unique within each window (GATE-14); OK and Cancel carry none.
Every control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

SAVE_TITLE = "Save as Auphonic Preset"


class ConsentDialog(wx.Dialog):
    """A read-only consent text whose default button is Cancel (never the action)."""

    def __init__(
        self,
        parent: Any,
        *,
        title: str,
        text: str,
        ok_label: str,
        ok_help: str,
        cancel_help: str,
        name: str,
        body_help: str,
    ) -> None:
        super().__init__(
            parent,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name=name,
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&What will happen:"), 0, wx.LEFT | wx.TOP, 8)
        self._body = wx.TextCtrl(
            self,
            value=text,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 560, 280),
        )
        set_accessible_name(self._body, "What will happen")
        self._body.SetHelpText(body_help)
        root.Add(self._body, 1, wx.EXPAND | wx.ALL, 8)
        root.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label=ok_label,
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        for button_id, help_text in ((wx.ID_OK, ok_help), (wx.ID_CANCEL, cancel_help)):
            button = self.FindWindow(button_id)
            if button is not None:
                button.SetHelpText(help_text)
        self.SetSizerAndFit(root)
        # Consent is never the default: Enter on this window says No.
        cancel = self.FindWindow(wx.ID_CANCEL)
        if cancel is not None:
            cancel.SetDefault()
        self._body.SetFocus()


def consent(
    parent: Any,
    show_modal: Callable[[wx.Dialog, str], int] | None,
    **kwargs: Any,
) -> bool:
    """True only when the person chose the action (not the default)."""
    dialog = ConsentDialog(parent, **kwargs)
    try:
        if show_modal is None:
            return False
        return bool(
            show_modal(dialog, kwargs["title"]) == wx.ID_OK
        )  # dialog_button_contract: exempt
    finally:
        dialog.Destroy()


class SavePresetDialog(wx.Dialog):
    """Name the preset and say whether to create it or update the one chosen."""

    def __init__(self, parent: Any, *, name: str, can_update: bool, update_name: str) -> None:
        super().__init__(
            parent,
            title=SAVE_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_save_preset",
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="Preset &name:"), 0, wx.ALL, 8)
        self._name = wx.TextCtrl(self, value=name)
        set_accessible_name(self._name, "Preset name")
        self._name.SetHelpText(
            "The name the new preset will have in your Auphonic account. An update keeps "
            "the preset's own name."
        )
        root.Add(self._name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self, label="&Save as:"), 0, wx.LEFT | wx.TOP, 8)
        options = ["A new preset"]
        if can_update:
            options.append(f"An update of {update_name}")
        self._kind = wx.Choice(self, choices=options)
        self._kind.SetSelection(0)
        set_accessible_name(self._kind, "Save as")
        self._kind.SetHelpText(
            "A new preset adds one to your account. An update, offered only after the "
            "preset chosen in Process with Auphonic has been read, replaces the settings "
            "it holds now; for a multitrack preset only the final mix and output change "
            "and its tracks stay."
        )
        root.Add(self._kind, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Continue",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        for button_id, help_text in (
            (wx.ID_OK, "Shows exactly what would be saved, and asks before anything is sent."),
            (wx.ID_CANCEL, "Saves nothing."),
        ):
            button = self.FindWindow(button_id)
            if button is not None:
                button.SetHelpText(help_text)
        self.SetSizerAndFit(root)
        self._name.SetFocus()
        self._name.SelectAll()

    def name(self) -> str:
        return str(self._name.GetValue()).strip()

    def updating(self) -> bool:
        return bool(self._kind.GetSelection() == 1)
