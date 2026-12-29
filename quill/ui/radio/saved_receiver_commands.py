"""Explicit saved receiver controls, using public origins only."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.radio.saved_receivers import SOURCE, forget_receiver, remember_receiver


def save_selected_receiver(dialog: Any) -> None:
    receiver = dialog._selected
    if receiver is None:
        dialog._announce("Select a receiver first.")
        return
    if remember_receiver(app_data_dir(), receiver):
        dialog._announce(
            f"Saved receiver {receiver.name}. Connection and tuning permissions are not saved."
        )
    else:
        dialog._announce(
            "Could not save this receiver. Only a public HTTPS origin without "
            "session-specific details can be saved."
        )


def forget_selected_receiver(dialog: Any) -> None:
    receiver = dialog._selected
    if receiver is None:
        dialog._announce("Select a receiver first.")
        return
    if not forget_receiver(app_data_dir(), receiver.identity):
        dialog._announce(
            "That receiver is not saved, or the saved receiver file could not be updated."
        )
        return
    if receiver.source == SOURCE:
        dialog._cache = replace(
            dialog._cache,
            receivers=tuple(
                item for item in dialog._cache.receivers if item.identity != receiver.identity
            ),
        )
        dialog._apply_filters()
    dialog._announce(
        f"Forgot saved receiver {receiver.name}. A public directory may still list it."
    )


def add_saved_receiver_controls(dialog: Any, panel: Any, outer: Any) -> None:
    import wx

    actions = wx.BoxSizer(wx.HORIZONTAL)
    save = wx.Button(panel, label="Save Receiver")
    save.SetHelpText(
        "Save the highlighted public HTTPS receiver address for future listening and optional sync."
    )
    forget = wx.Button(panel, label="Forget Saved Receiver")
    forget.SetHelpText(
        "Remove the selected saved receiver identity. Does not interrupt playback "
        "or delete presets."
    )
    save.Bind(wx.EVT_BUTTON, lambda _event: save_selected_receiver(dialog))
    forget.Bind(wx.EVT_BUTTON, lambda _event: forget_selected_receiver(dialog))
    actions.Add(save, 0, wx.ALL, 3)
    actions.Add(forget, 0, wx.ALL, 3)
    outer.Add(actions, 0, wx.ALIGN_LEFT | wx.LEFT | wx.RIGHT, 3)
