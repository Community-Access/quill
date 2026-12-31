"""Clipboard URL default used by Radio browse actions."""

from typing import Any

_URL_PREFIXES = ("http://", "https://", "www.")


def clipboard_url(wx: Any) -> str:
    """A URL sitting on the clipboard, or "". Never raises."""
    try:
        data = wx.TextDataObject()
        if not wx.TheClipboard.Open():
            return ""
        try:
            got = wx.TheClipboard.GetData(data)
        finally:
            wx.TheClipboard.Close()
    except Exception:  # noqa: BLE001 - a clipboard is never worth an exception
        return ""
    text = data.GetText().strip() if got else ""
    return text if text.lower().startswith(_URL_PREFIXES) else ""
