"""Share Now Playing hands a local draft to QUILL's Post to Mastodon dialog."""

from __future__ import annotations

from typing import Any

from quill.core.media.player_sharing import EpisodeDraft
from quill.core.media.player_tools import short_text


def stream_tags(player: Any) -> dict[str, str]:
    """Take a snapshot of existing ICY data on the UI thread, with no fetch."""
    mpv = getattr(getattr(player, "_engine", None), "_mpv", None)
    query = getattr(mpv, "get_str", None)
    if not callable(query):
        return {}
    result = {}
    for key, names in (
        ("station", ("metadata/by-key/icy-name", "metadata/by-key/station")),
        ("title", ("metadata/by-key/icy-title", "metadata/by-key/title")),
        ("artist", ("metadata/by-key/artist",)),
    ):
        for name in names:
            try:
                value = short_text(query(name))
            except (RuntimeError, OSError):
                return result
            if value:
                result[key] = value
                break
    return result


def review_share(host: Any, draft: str, episode: EpisodeDraft | None) -> None:
    """Resolve local account labels only after an explicit Share request."""
    if host._safe_mode:
        host._announce("Sharing is off in Safe Mode.")
        return
    text = short_text(draft, 450)
    if not text:
        host._announce("No track title is available to share.")
        return

    from quill.core.mastodon import accounts
    from quill.ui.media.player_post import PlayerPostDialog

    choices = accounts.list_accounts()
    if not choices:
        host._show_message_box(
            "Add an account in QUILL's Mastodon Accounts, then choose Share Now Playing again.",
            "Share Now Playing",
        )
        return
    wx = host._wx
    if episode and episode.link:
        answer = host._show_message_box(
            "Include a Cast link to this moment? It shares the feed address below and the "
            "episode ID. Choose Yes only for a public feed. No keeps the text alone. "
            "Cancel closes the draft.\n\n" + episode.feed,
            "Include the Episode Link",
            wx.YES_NO | wx.NO_DEFAULT | wx.CANCEL | wx.ICON_QUESTION,
        )
        if answer == wx.YES:
            text += "\n" + episode.link
        elif answer != wx.NO:
            return
    compose = PlayerPostDialog(
        host.frame,
        initial_text=text,
        accounts=choices,
        default_account_id=accounts.default_account_id(),
        announce=host._announce,
    )
    try:
        if compose.show() == wx.ID_OK:
            host._announce("Posted to Mastodon.")
        else:
            host._announce("Draft closed. Nothing was sent.")
    finally:
        compose.dialog.Destroy()
