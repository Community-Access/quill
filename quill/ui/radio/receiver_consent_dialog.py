"""The question asked before Radio first connects to a remote receiver.

Listening to a receiver is a new kind of outbound connection: it reaches a
server run by a stranger, who can see the listener's address.  So the first
connection to any receiver asks, the answer defaults to **No** (Enter on the
dialog declines), and the choice is remembered for that one receiver only when
the person ticks the box.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import wx

from quill.core.radio.receivers import RemoteReceiver
from quill.ui import dpi
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog

__all__ = ["ReceiverConsentDialog", "ask_receiver_consent", "consent_text"]


def consent_text(receiver: RemoteReceiver) -> str:
    host = urlsplit(receiver.address).hostname or receiver.address
    if receiver.bridge_initial is not None:
        identity = (
            "Radio identifies itself as QUILL Radio. "
            if receiver.receiver_type.value == "UberSDR"
            else ""
        )
        return (
            f"Quill Radio is about to connect to {receiver.name} at {host} for one session. "
            f"It requests {receiver.bridge_initial.frequency_mhz:f} MHz "
            f"{receiver.bridge_initial.mode}; "
            "the applied frequency cannot be confirmed. The operator sees your internet address. "
            f"{identity}No account or password is sent, and no connection is remembered. "
            "You can stop at any time."
        )
    return (
        f"Quill Radio is about to connect to {receiver.name} at {host}. "
        "It is a public receiver run by someone else, and its operator can see "
        "your internet address while you listen. They may limit how many people "
        "listen or for how long. Radio sends no account, no files and no "
        "personal details, only the request to listen and, if guests may tune, "
        "the frequency you choose. You can stop at any time."
    )


class ReceiverConsentDialog(wx.Dialog):
    """Connect or Don't Connect, with an optional "remember for this receiver"."""

    def __init__(self, parent: Any, receiver: RemoteReceiver) -> None:
        super().__init__(parent, title="Connect to Receiver")
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(outer)
        outer.Add(wx.StaticText(panel, label="About this connection"), 0, wx.ALL, 6)
        self._text = wx.TextCtrl(
            panel,
            value=consent_text(receiver),
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
            size=dpi.dip_size(panel, 460, 140),
        )
        self._text.SetHelpText(
            "What connecting to this public receiver shares, and who can see it. "
            "Read it, then choose Connect or Don't Connect."
        )
        outer.Add(self._text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        self._remember = wx.CheckBox(panel, label="&Remember my choice for this receiver")
        self._remember.SetValue(False)
        self._remember.Enable(receiver.bridge_initial is None)
        self._remember.SetHelpText(
            "When checked, Radio will not ask again before connecting to this one receiver. "
            "Other receivers still ask."
        )
        outer.Add(self._remember, 0, wx.ALL, 6)
        connect = wx.Button(panel, wx.ID_OK, "Connect")
        decline = wx.Button(panel, wx.ID_CANCEL, "Don't Connect")
        connect.SetHelpText("Connect to this receiver and start listening.")
        decline.SetHelpText("Do not connect. Nothing is sent to the receiver.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(connect)
        buttons.AddButton(decline)
        buttons.Realize()
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Connect",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Don't Connect",
        )
        bind_close_button(self, decline, modeless=False)
        # Default is No: Enter declines, so a reflexive keypress never connects.
        decline.SetDefault()
        decline.SetFocus()

    @property
    def remember(self) -> bool:
        return bool(self._remember.GetValue())


def ask_receiver_consent(parent: Any, receiver: RemoteReceiver, announce: Any) -> tuple[bool, bool]:
    """``(connect, remember)``; a dismissed dialog is a No."""
    dialog = ReceiverConsentDialog(parent, receiver)
    try:
        answer = show_modal_dialog(dialog, "Connect to Receiver", announce=announce)
        return answer == wx.ID_OK, dialog.remember and answer == wx.ID_OK
    finally:
        dialog.Destroy()
