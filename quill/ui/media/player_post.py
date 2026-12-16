"""Use the shared account picker and publishing path, with an offline draft."""

from __future__ import annotations

from typing import Any

from quill.core.mastodon import client
from quill.ui.mastodon_dialogs import MastodonComposeDialog


class PlayerPostDialog(MastodonComposeDialog):
    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, initial_character_limit=client.DEFAULT_CHARACTER_LIMIT, **kwargs)
        send = self.dialog.FindWindow(self._wx.ID_OK)
        send.SetLabel("S&end")
        send.SetName("Send")
        send.SetHelpText("Send this post from the chosen account. Escape cancels without posting.")
        self.dialog.FindWindow(self._wx.ID_CANCEL).SetDefault()
        self._text.SetHelpText(
            "Edit the draft. Check any episode link before sharing. "
            "Tab to Send when ready. Escape cancels."
        )

    def _update_count(self) -> None:
        self._count.SetLabel(
            f"{len(self._text.GetValue())} characters. Most accounts allow "
            f"{self._character_limit}. Your server may differ."
        )

    def _refresh_character_limit(self) -> None:
        # Account changes must not initiate a lookup, even for the public limit.
        self._character_limit = client.DEFAULT_CHARACTER_LIMIT
        self._update_count()
