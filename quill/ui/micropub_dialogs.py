"""The Micropub windows: sign in, where the post goes, and where it went.

Shared by QUILL and QUILL Lite through :mod:`quill.ui.micropub_commands`. The
windows' common half is :mod:`quill.ui.blog_publish_dialogs`; Micropub's own is
here: a site address and an app token, a second way in through the browser
(IndieAuth), and the site's destinations -- Micro.blog's blogs -- as the places a
post goes, each published now or kept as a draft.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.core.micropub.api import MicropubDestination
from quill.core.micropub.provider import place_key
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
    "MicropubPublishDialog",
    "MicropubResultDialog",
    "MicropubSignInDialog",
    "micropub_places",
]

SIGN_IN_TITLE = "Sign In to Micro.blog or Micropub"
PUBLISH_TITLE = "Publish to Micro.blog or Micropub"
RESULT_TITLE = "Micropub Post"

#: The browser way in: given the site, then the two ends; returns a cancel.
BrowserSignIn = Callable[[str, Callable[[Any], None], Callable[[str], None]], Callable[[], None]]


class MicropubSignInDialog(BlogSignInWindow):
    """A site address and an app token, or Sign In with Browser."""

    TITLE = SIGN_IN_TITLE

    def __init__(
        self,
        parent: Any,
        *,
        sign_in: Callable[..., None],
        browser_sign_in: BrowserSignIn,
        announce: Callable[[str], None],
        site: str = "",
        notice: str = "",
    ) -> None:
        self._site_value = site
        self._browser_sign_in = browser_sign_in
        self._cancel_browser: Callable[[], None] | None = None
        super().__init__(
            parent,
            sign_in=sign_in,
            announce=announce,
            notice=notice,
            intro=(
                "Paste an app token from your site, then press Sign In. On Micro.blog, "
                "tokens are under Account, then App tokens. Or press Sign In with Browser "
                "to approve QUILL on your site's own page. QUILL saves the token, never "
                "a password."
            ),
        )
        #: True while the browser way is pending; its answer may come while the
        #: person is still in the browser, and is then said once they come back.
        self._browser_pending = False
        self._heard_later = ""
        self.dialog.Bind(self._wx.EVT_ACTIVATE, self._on_activate)

    def _add_fields(self, wx: Any, root: Any) -> None:
        add_label(wx, self.dialog, root, "Site &address:")
        self.site = wx.TextCtrl(self.dialog, value=self._site_value or "micro.blog")
        self.site.SetHelpText(
            "Your site's address: micro.blog for Micro.blog, or your own site's "
            "address. QUILL finds where the site takes posts. https is added for you."
        )
        add_field(wx, self.dialog, root, self.site)

        add_label(wx, self.dialog, root, "App &token:")
        self.token = wx.TextCtrl(self.dialog, style=wx.TE_PASSWORD)
        self.token.SetHelpText(
            "A token your site made for QUILL. On Micro.blog it is under Account, then "
            "App tokens; on another site, look for app tokens or Micropub in its "
            "settings. Leave it empty and press Sign In with Browser instead."
        )
        add_field(wx, self.dialog, root, self.token)

        self._fields = [self.site, self.token]
        self._required = [(self.site, "your site's address"), (self.token, "your app token")]
        self._secrets = [self.token]

    def _add_buttons(self, wx: Any, buttons: Any) -> None:
        from quill.ui.dpi import dip

        self.browser_button = wx.Button(self.dialog, label="Sign In with &Browser")
        self.browser_button.SetHelpText(
            "Opens your site's sign-in page in your web browser, where you approve "
            "QUILL. Then come back here: once the site answers, QUILL says so. "
            "Escape stops waiting and closes this window."
        )
        buttons.Add(self.browser_button, 0, wx.RIGHT, dip(self.dialog, 8))
        self.browser_button.Bind(wx.EVT_BUTTON, lambda _e: self.sign_in_with_browser())

    def _values(self) -> tuple[str, ...]:
        return self.site.GetValue().strip(), self.token.GetValue().strip()

    def _field_for(self, message: str) -> Any:
        lowered = message.lower()
        if "address" in lowered:
            return self.site
        return self.token if "token" in lowered else self.site

    def sign_in_with_browser(self) -> None:
        """Sign In with Browser: only the site is needed; the token comes back."""
        if self._still_busy():
            return
        if not self.site.GetValue().strip():
            self._problem("Type your site's address, then press Sign In with Browser.", self.site)
            return
        self._start(
            "Waiting for you to approve QUILL in your browser. Press Escape to stop "
            "and close this window."
        )
        self._announce(self._status_text)
        self._browser_pending = True
        self._cancel_browser = self._browser_sign_in(
            self.site.GetValue().strip(), self._browser_succeeded, self._browser_failed
        )

    # The browser's answer usually arrives while the browser is in front: said
    # then, it is spoken over the browser and lost, and coming back reads only
    # the title and the focused field. So it waits for the person to come back.

    def _browser_succeeded(self, session: Any) -> None:
        self._browser_pending = False
        self._cancel_browser = None
        if not self.dialog.IsActive():
            self.session = session
            self._set_status("Signed in. Come back to QUILL to carry on.")
            self._heard_later = "signed_in"
            self.dialog.RequestUserAttention()
            return
        self._succeeded(session)

    def _browser_failed(self, message: str) -> None:
        self._browser_pending = False
        self._cancel_browser = None
        if not self.dialog.IsActive():
            self._set_busy(False)
            self._set_status(message)
            self._heard_later = message
            self.dialog.RequestUserAttention()
            return
        self._failed(message)

    def _on_activate(self, event: Any) -> None:
        event.Skip()
        if not event.GetActive() or not self._heard_later:
            return
        pending, self._heard_later = self._heard_later, ""
        if pending == "signed_in":
            # Closing now lets the Publish window open in front, where its
            # title and focus say the rest.
            self._succeeded(self.session)
        else:
            self._problem(pending, self._field_for(pending))

    def _on_close(self) -> None:
        if self._cancel_browser is not None:
            self._cancel_browser()
            self._cancel_browser = None


def micropub_places(destinations: Sequence[MicropubDestination], host: str) -> list[PostPlace]:
    """Each destination published now, then each one's drafts; or the site, twice."""
    if not destinations:
        return [
            PostPlace(f"{host}, publish now", place_key(False, ""), True, host),
            PostPlace(
                f"Drafts on {host}, only you can see it",
                place_key(True, ""),
                False,
                f"your drafts on {host}",
            ),
        ]
    published = [
        PostPlace(f"{d.name}, publish now", place_key(False, d.uid), True, d.name)
        for d in destinations
    ]
    drafts = [
        PostPlace(
            f"Drafts on {d.name}, only you can see it",
            place_key(True, d.uid),
            False,
            f"your drafts on {d.name}",
        )
        for d in destinations
    ]
    return published + drafts


class MicropubPublishDialog(BlogPublishWindow):
    """The post's title and where it goes: a destination, published or as a draft."""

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


class MicropubResultDialog(BlogResultWindow):
    """Where the post went, with its link to copy or open."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, window_title=RESULT_TITLE, **kwargs)
