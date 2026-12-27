"""Community > Add an Audiobook Collection...: LibriVox books as podcasts.

The command, its window and its words are shared with Quill Cast
(:mod:`quill.ui.podcasts.audiobook_collections_command`). Radio's part is only
where the library lives -- the podcast file Radio and Cast share -- and where
the row sits: on the Community menu, beside Community Picks, because both are
lists somebody else has gathered for you.
"""

from __future__ import annotations

from typing import Any

from quill.ui.podcasts import audiobook_collections_command as audiobooks


def register(app: Any) -> None:
    """The command, so the Command Palette and the keyboard reach it too."""
    app.commands.try_register(
        audiobooks.COMMAND_ID,
        f"{audiobooks.COMMAND_TITLE}...",
        lambda: open_collections(app),
        app._binding_for(audiobooks.COMMAND_ID),
        feature_id="core.radio",
    )


def append_menu_item(host: Any, menu: Any, wx: Any) -> Any:
    """One row on the Community menu. The caller places it."""
    item_id = wx.NewIdRef()
    menu.Append(item_id, host._menu_label(audiobooks.MENU_LABEL, audiobooks.COMMAND_ID))
    host.frame.Bind(wx.EVT_MENU, lambda _e: open_collections(host), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def open_collections(host: Any) -> None:
    audiobooks.open_audiobook_collections(host, audiobooks.SharedFileStore(host))


__all__ = ["append_menu_item", "open_collections", "register"]
