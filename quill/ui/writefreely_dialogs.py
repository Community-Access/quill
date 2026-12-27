"""The three WriteFreely windows: sign in, choose where the post goes, and where it went.

Shared by QUILL and QUILL Lite through :mod:`quill.ui.writefreely_commands`.
What every blog provider's windows have in common -- the label-before-field
order, focus once shown, the read-only lock while signing in, errors spoken
after the focus move, Enter-only sending, the named result box -- is
:mod:`quill.ui.blog_publish_dialogs`; this module is WriteFreely's own half:
its three sign-in fields, and its blogs and Drafts as the places a post goes.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.core.writefreely.api import WriteFreelyCollection
from quill.ui.blog_publish_dialogs import (
    BlogPublishWindow,
    BlogResultWindow,
    BlogSignInWindow,
    PostPlace,
    add_field,
    add_label,
)

__all__ = [
    "DRAFTS_LABEL",
    "PUBLISH_TITLE",
    "RESULT_TITLE",
    "SIGN_IN_TITLE",
    "WriteFreelyPublishDialog",
    "WriteFreelyResultDialog",
    "WriteFreelySignInDialog",
]

SIGN_IN_TITLE = "Sign In to WriteFreely"
PUBLISH_TITLE = "Publish to WriteFreely"
RESULT_TITLE = "WriteFreely Post"
DRAFTS_LABEL = "Drafts (only you can see it)"

#: What a sign-in callable is given: the three fields, then the two ends.
SignIn = Callable[[str, str, str, Callable[[Any], None], Callable[[str], None]], None]


class WriteFreelySignInDialog(BlogSignInWindow):
    """Instance address, username and password, and a Sign In that runs off the UI thread."""

    TITLE = SIGN_IN_TITLE

    def __init__(
        self,
        parent: Any,
        *,
        sign_in: SignIn,
        announce: Callable[[str], None],
        instance: str = "",
        username: str = "",
        notice: str = "",
    ) -> None:
        self._initial = (instance, username)
        super().__init__(
            parent,
            sign_in=sign_in,
            announce=announce,
            notice=notice,
            intro=(
                "Sign in once. QUILL keeps only the sign-in WriteFreely gives back, "
                "never your password."
            ),
        )

    def _add_fields(self, wx: Any, root: Any) -> None:
        instance, username = self._initial
        add_label(wx, self.dialog, root, "&Instance address:")
        self.instance = wx.TextCtrl(self.dialog, value=instance or "write.as")
        self.instance.SetHelpText(
            "The address of your WriteFreely instance: write.as for Write.as itself, "
            "or your own instance's address. https is added for you."
        )
        add_field(wx, self.dialog, root, self.instance)

        add_label(wx, self.dialog, root, "&Username:")
        self.username = wx.TextCtrl(self.dialog, value=username)
        self.username.SetHelpText("Your WriteFreely username, the name you sign in with.")
        add_field(wx, self.dialog, root, self.username)

        add_label(wx, self.dialog, root, "&Password:")
        self.password = wx.TextCtrl(self.dialog, style=wx.TE_PASSWORD)
        self.password.SetHelpText(
            "Your WriteFreely password. It is sent once, to sign in, and never saved."
        )
        add_field(wx, self.dialog, root, self.password)

        self._fields = [self.instance, self.username, self.password]
        self._required = [
            (self.instance, "the instance address"),
            (self.username, "your username"),
            (self.password, "your password"),
        ]
        self._secrets = [self.password]

    def _values(self) -> tuple[str, ...]:
        return (
            self.instance.GetValue().strip(),
            self.username.GetValue().strip(),
            self.password.GetValue(),
        )

    def _field_for(self, message: str) -> Any:
        lowered = message.lower()
        if "address" in lowered or "reach" in lowered or "http" in lowered:
            return self.instance
        if "username" in lowered and "password" not in lowered:
            return self.username
        return self.password


class WriteFreelyPublishDialog(BlogPublishWindow):
    """The post's title and where it goes: one of the account's blogs, or Drafts."""

    def __init__(
        self,
        parent: Any,
        *,
        signed_in_as: str,
        title: str,
        blogs: Sequence[WriteFreelyCollection],
        destination: str = "",
        host: str = "",
    ) -> None:
        where = f" on {host}" if host else ""
        places = [
            PostPlace(f"{blog.title} (blog)", blog.alias, True, f"{blog.title}{where}")
            for blog in blogs
        ] + [PostPlace(DRAFTS_LABEL, "", False, f"your Drafts{where}")]
        super().__init__(
            parent,
            window_title=PUBLISH_TITLE,
            signed_in_as=signed_in_as,
            post_title=title,
            places=places,
            chosen=destination,
        )

    def chosen_alias(self) -> str:
        """The chosen blog's alias, or ``""`` for Drafts."""
        place = self.chosen_place()
        return place.key if place is not None else ""

    def chosen_label(self) -> str:
        place = self.chosen_place()
        return place.label.removesuffix(" (blog)") if place is not None and place.key else "Drafts"

    def show(self, show_modal: Callable[[Any, str], int]) -> tuple[str, str, str] | str | None:
        """``(title, alias, label)`` to send, ``"sign_out"``, or ``None`` for Cancel."""
        answer = self.ask(show_modal)
        if not isinstance(answer, tuple):
            return answer
        title, place = answer
        label = place.label.removesuffix(" (blog)") if place.key else "Drafts"
        return title, place.key, label


class WriteFreelyResultDialog(BlogResultWindow):
    """Where the post went, with its link to copy or open."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, window_title=RESULT_TITLE, **kwargs)
