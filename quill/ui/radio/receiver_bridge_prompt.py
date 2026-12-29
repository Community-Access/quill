"""Explicit, session-only manual bridge setup. A directory never calls this."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.radio.receiver_bridge import BRIDGE_MODES, confirmed_phantom_bridge
from quill.core.radio.receivers import RemoteReceiver, parse_frequency
from quill.ui.dialog_contract import show_modal_dialog


def prompt_phantom_bridge(parent: Any, receiver: RemoteReceiver, announce: Any) -> RemoteReceiver:
    with wx.MessageDialog(
        parent,
        "Did this operator explicitly publish this exact HTTPS address as a guest-accessible "
        "PhantomSDR-Plus Kiwi bridge on a real (not IQ) input, and explicitly permits guest "
        "access without credentials or an access challenge? Only if the operator permits "
        "a receive frequency request, choose Yes to set up one native listening session. "
        "Otherwise Radio will use its website. It cannot verify the applied frequency or retune.",
        "Operator-confirmed Kiwi bridge",
        style=wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
    ) as question:
        if show_modal_dialog(question, "Operator-confirmed Kiwi bridge") != wx.ID_YES:
            return receiver
    with wx.TextEntryDialog(
        parent,
        "Enter the operator-permitted initial receive frequency, e.g. 7100 kHz:",
        "Initial bridge frequency",
    ) as frequency:
        if show_modal_dialog(frequency, "Initial bridge frequency") != wx.ID_OK:
            return receiver
        value = parse_frequency(frequency.GetValue(), default_khz=True)
    if value is None:
        announce("No valid frequency entered. The receiver remains website-only.")
        return receiver
    with wx.SingleChoiceDialog(
        parent,
        "Choose the operator-permitted receive mode:",
        "Bridge receive mode",
        list(BRIDGE_MODES),
    ) as mode:
        mode.SetSelection(0)
        if show_modal_dialog(mode, "Bridge receive mode") != wx.ID_OK:
            return receiver
        choice = BRIDGE_MODES[mode.GetSelection()]
    try:
        return confirmed_phantom_bridge(receiver, value, choice)
    except ValueError as error:
        announce(str(error))
        return receiver
