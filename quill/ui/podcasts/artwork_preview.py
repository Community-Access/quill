"""An explicitly requested publisher artwork preview, shared by Radio and Cast."""

from __future__ import annotations

import io
from typing import Any

import wx

from quill.core.podcasts.artwork import Artwork, ArtworkCache
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.podcasts.cast_ai_ask import _background
from quill.ui.podcasts.say_status import say_status


def show_artwork(host: Any, parent: Any, artwork: Artwork) -> None:
    """Show a dialog immediately; an asynchronous result never steals focus.

    Closing before the request completes suppresses its callback. One bounded
    session cache per host lets the listener review again while offline.
    """
    cache = getattr(host, "_publisher_artwork_cache", None)
    if cache is None:
        cache = ArtworkCache()
        host._publisher_artwork_cache = cache
    safe = bool(getattr(host, "_safe_mode", False))
    active = True
    with wx.Dialog(parent, title="Publisher Artwork") as dialog:
        panel = wx.Panel(dialog)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(panel, label=artwork.label), 0, wx.EXPAND | wx.ALL, 8)
        caption = wx.StaticText(panel, label="Publisher text:")
        root.Add(caption, 0, wx.LEFT | wx.RIGHT, 8)
        detail = wx.TextCtrl(
            panel,
            value=artwork.description,
            name="Publisher artwork text",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
        )
        detail.SetHelpText(
            "Read the publisher's text, if supplied. QUILL does not invent a description."
        )
        detail.SetMinSize(dip_size(panel, 420, 78))
        root.Add(detail, 0, wx.EXPAND | wx.ALL, 8)
        status = wx.StaticText(panel, label="Loading artwork from its publisher...")
        root.Add(status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        bitmap = wx.StaticBitmap(panel, name=artwork.label)
        bitmap.SetName(artwork.label)
        bitmap.Hide()
        root.Add(bitmap, 0, wx.ALIGN_CENTER | wx.ALL, 8)
        close = wx.Button(panel, wx.ID_CANCEL, label="&Close")
        close.SetHelpText(
            "Close the artwork preview and return to episode details. Playback is unchanged."
        )
        root.Add(close, 0, wx.EXPAND | wx.ALL, 8)
        close.Bind(wx.EVT_BUTTON, lambda _event: dialog.EndModal(wx.ID_CANCEL))
        apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, cancel_label="&Close")
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dialog.SetSizerAndFit(outer)
        dialog.CentreOnParent()
        close.SetFocus()

        def finish(payload: bytes) -> None:
            if not active or not dialog:
                return
            native = wx.Image(io.BytesIO(payload), wx.BITMAP_TYPE_PNG)
            if not native.IsOk():
                fail("Artwork could not be displayed.")
                return
            bitmap.SetBitmap(wx.Bitmap(native))
            bitmap.Show()
            say_status(status, "Publisher artwork loaded.", host._announce)
            root.Layout()
            outer.Fit(dialog)

        def fail(_message: str) -> None:
            if not active or not dialog:
                return
            message = (
                "Artwork is unavailable in Safe Mode."
                if safe
                else "Publisher artwork is unavailable. Your episode is unchanged."
            )
            say_status(status, message, host._announce)

        _background(
            host,
            "publisher-artwork",
            lambda: cache.get(artwork, safe_mode=safe),
            on_done=finish,
            on_error=fail,
        )
        try:
            show_modal_dialog(dialog, "Publisher Artwork")
        finally:
            active = False
