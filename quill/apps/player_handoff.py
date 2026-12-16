"""Ask before handing subscriptions or stations to their existing companion apps."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


def offer_link(host: Any, url: str, *, app: str = "") -> bool | None:
    """None means keep opening here. No guessing from a server response."""
    from quill.core.media.player_sources import valid_web_source

    if not valid_web_source(url):
        return False
    if not app:
        path = urlsplit(url).path.lower().rstrip("/")
        if path.endswith((".rss", ".atom", ".xml", "/feed", "/rss", "/atom")):
            app = "cast"
        elif path.endswith((".pls", ".m3u", ".asx", ".xspf")):
            app = "radio"
        else:
            return None
    return _offer(host, app, address=url, can_play=app == "radio")


def offer_file(host: Any, path: Path, *, online_playlist: bool = False) -> bool | None:
    from quill.core.windows_media import PLAYLIST_TYPES

    suffix = path.suffix.lower()
    if suffix == ".opml":
        return _offer(host, "cast", file=path, can_play=False)
    if online_playlist and suffix in PLAYLIST_TYPES:
        return _offer(host, "radio", file=path, can_play=True)
    return None


def _offer(
    host: Any, app: str, *, can_play: bool, address: str = "", file: Path | None = None
) -> bool | None:
    import wx

    from quill.core.app_launcher import launch_app
    from quill.ui.outcome_announce import write_clipboard_text

    if getattr(host, "_safe_mode", False):
        host._announce("Opening another app is off in Safe Mode.")
        return False
    name = "QUILL Cast" if app == "cast" else "Quill Radio"
    title = "Open in Cast" if app == "cast" else "Open in Radio"
    if file is not None:
        prompt = f"Open {file.name} in {name}?"
    else:
        # These apps accept OPML and station files on the command line, not
        # arbitrary feed and stream URLs. Never put a private link in argv.
        how = (
            "Press Ctrl+N in Cast to add the feed."
            if app == "cast"
            else "Paste it in Add Custom Station."
        )
        prompt = f"Replace the clipboard with this address and open {name}? {how}"
    if can_play:
        prompt += " Choose No to keep playing in QUILL Player."
    flags = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
    reply = host._show_message_box(prompt, title, flags | wx.CANCEL if can_play else flags)
    if reply == wx.NO and can_play:
        return None
    if reply != wx.YES:
        return False
    if address and not write_clipboard_text(wx, address):
        host._announce(f"Could not copy the address. {name} was not opened.")
        return False
    args = (str(file.absolute()),) if file is not None else ()
    try:
        opened = launch_app(app, extra_args=args)
    except OSError:
        opened = False
    prefix = "Address copied. " if address else ""
    if not opened:
        host._announce(f"{prefix}Could not open {name}. Check that it is installed.")
        return False
    host._announce(f"{prefix}Opening {name}.")
    return True
