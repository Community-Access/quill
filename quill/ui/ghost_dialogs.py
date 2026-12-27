"""The Ghost windows: sign in, where the post goes, and where it went.

Shared by QUILL and QUILL Lite through :mod:`quill.ui.ghost_commands`. The
windows' common half is :mod:`quill.ui.blog_publish_dialogs`; Ghost's own is
here: a site address and an Admin API key, and the site's one place, published
now or kept as a draft (Ghost has one site per key).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.ui.blog_publish_dialogs import (
    BlogPublishWindow,
    BlogResultWindow,
    BlogSignInWindow,
    PostPlace,
    add_field,
    add_label,
)

__all__ = [
    "PUBLISH_TITLE",
    "RESULT_TITLE",
    "SIGN_IN_TITLE",
    "GhostPublishDialog",
    "GhostResultDialog",
    "GhostSignInDialog",
    "ghost_places",
]

SIGN_IN_TITLE = "Sign In to Ghost"
PUBLISH_TITLE = "Publish to Ghost"
RESULT_TITLE = "Ghost Post"


class GhostSignInDialog(BlogSignInWindow):
    """A site address and an Admin API key, and a Sign In that runs off the UI thread."""

    TITLE = SIGN_IN_TITLE

    def __init__(
        self,
        parent: Any,
        *,
        sign_in: Callable[..., None],
        announce: Callable[[str], None],
        site: str = "",
        notice: str = "",
    ) -> None:
        self._site_value = site
        super().__init__(
            parent,
            sign_in=sign_in,
            announce=announce,
            notice=notice,
            intro=(
                "Type your Ghost site's address and paste an Admin API key, then press "
                "Sign In. Make the key in Ghost Admin under Settings, then Integrations, "
                "then Add custom integration. QUILL remembers the site's address and keeps "
                "the key in the Windows Credential Manager."
            ),
        )

    def _add_fields(self, wx: Any, root: Any) -> None:
        add_label(wx, self.dialog, root, "Site &address:")
        self.site = wx.TextCtrl(self.dialog, value=self._site_value)
        self.site.SetHelpText(
            "Your Ghost site's address, such as example.com. On Ghost(Pro), the API URL "
            "shown beside your key works too. https is added for you."
        )
        add_field(wx, self.dialog, root, self.site)

        add_label(wx, self.dialog, root, "Admin API &key:")
        self.key = wx.TextCtrl(self.dialog, style=wx.TE_PASSWORD)
        self.key.SetHelpText(
            "The Admin API key of a custom integration: two codes with a colon between "
            "them. In Ghost Admin it is under Settings, then Integrations. It is kept in "
            "the Windows Credential Manager, and Sign Out forgets it."
        )
        add_field(wx, self.dialog, root, self.key)

        self._fields = [self.site, self.key]
        self._required = [(self.site, "your site's address"), (self.key, "your Admin API key")]
        self._secrets = [self.key]

    def _values(self) -> tuple[str, ...]:
        return self.site.GetValue().strip(), self.key.GetValue().strip()

    def _field_for(self, message: str) -> Any:
        # By the phrases the key's own sentences use, never the bare word "key":
        # most sentences start with the host, and keystone.ghost.io contains it.
        if any(phrase in message for phrase in _KEY_PHRASES):
            return self.key
        return self.site


#: The words only a sentence about the Admin API key contains (quill/core/ghost/api.py).
_KEY_PHRASES = ("Admin API key", "Content API key", "this key publish")


def ghost_places(site_title: str) -> list[PostPlace]:
    """The site, published now, then its drafts."""
    return [
        PostPlace(f"{site_title}, publish now", "publish", True, site_title),
        PostPlace(
            f"Drafts on {site_title}, only you can see it",
            "draft",
            False,
            f"your drafts on {site_title}",
        ),
    ]


class GhostPublishDialog(BlogPublishWindow):
    """The post's title and whether it is published now or kept as a draft."""

    def __init__(
        self,
        parent: Any,
        *,
        signed_in_as: str,
        title: str,
        places: Sequence[PostPlace],
        chosen: str = "",
    ) -> None:
        super().__init__(
            parent,
            window_title=PUBLISH_TITLE,
            signed_in_as=signed_in_as,
            post_title=title,
            places=places,
            chosen=chosen,
        )


class GhostResultDialog(BlogResultWindow):
    """Where the post went, with its link to copy or open."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, window_title=RESULT_TITLE, **kwargs)
