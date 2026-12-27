"""Micropub in both editors: Publish to Micro.blog or Micropub, and its Sign Out.

One implementation. QUILL mixes :class:`MicropubCommandsMixin` into its main
frame through ``quill/ui/main_frame_blogs.py`` (Tools > Share), and QUILL Lite
hands the same class one of its windows through ``quill/apps/lite_blogs.py``
(Tools > Share). Neither adapter has commands of its own
(``tests/unit/ui/test_blog_shared_commands.py``).

The flow, for a listener: Publish asks for the site's address and an app token
the first time only -- or signs in through the browser -- then reads the
site's configuration for its destinations, then asks for the title and where
the post goes (each destination published now, or as a draft), then says
where it went in a window that copies or opens the link. A refused token asks
to sign in again instead of failing.

Publishing goes through the publishing registry
(:func:`quill.core.publishing.create_publishing_remote_item`, provider
``micropub``); signing in and out through :mod:`quill.core.micropub.account`,
which keeps the token and never a password. Every network call runs on the
host's task manager and answers through ``wx.CallAfter``. Off in Safe Mode.

Announcements (rule 12): the busy line while the site is read or a post is
sent, then one outcome; the result window says where the post went, so
success is not spoken a second time.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.blog_publish_commands import BlogCommandsBase

__all__ = ["MICROPUB_ROWS", "MicropubCommandsMixin"]

#: ``(command id, menu label, handler)``, in Tools > Share after WriteFreely, in
#: both editors. Keyless, with the reason in test_family_rules_and_gates (rule 9).
MICROPUB_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.publish_to_micropub", "Publish to &Micro.blog or Micropub...", "publish_to_micropub"),
    ("tools.micropub_sign_out", "Sign O&ut of Micro.blog or Micropub", "micropub_sign_out"),
)

_SAFE_MODE = "Micro.blog and Micropub publishing is off in Safe Mode."


class MicropubCommandsMixin(BlogCommandsBase):
    """The two Micropub commands, for any host of :class:`BlogCommandsBase`."""

    # -- the commands ---------------------------------------------------------

    def publish_to_micropub(self) -> None:
        """Tools > Share > Publish to Micro.blog or Micropub: this document, posted or drafted."""
        source = self._blog_source_or_say(_SAFE_MODE)
        if source is None:
            return
        from quill.core.micropub import account

        session = account.saved_session()
        if session is None:
            self._micropub_sign_in(lambda signed: self._micropub_load_config(signed, source))
            return
        self._micropub_load_config(session, source)

    def micropub_sign_out(self) -> None:
        """Tools > Share > Sign Out of Micro.blog or Micropub: forget the token here."""
        if self._safe_mode:
            self._announce_result(_SAFE_MODE)
            return
        from quill.core.micropub import account

        session = account.saved_session()
        if session is None:
            self._announce_result("You are not signed in to Micro.blog or a Micropub site.")
            return
        self._micropub_sign_out_session(session)

    # -- the steps ------------------------------------------------------------

    def _micropub_sign_in(self, then: Callable[[Any], None], *, notice: str = "") -> None:
        """Open the sign-in window; *then* gets the session once the site accepts."""
        from quill.core.micropub import account
        from quill.core.micropub.provider import error_sentence
        from quill.ui.micropub_dialogs import MicropubSignInDialog

        saved = account.saved_account()
        site = saved.account_identifier.removeprefix("https://") if saved is not None else ""

        def _with_token(
            address: str, token: str, done: Callable[[Any], None], failed: Callable[[str], None]
        ) -> None:
            self._blog_off_thread(
                "micropub-sign-in",
                lambda: account.sign_in_with_token(address, token),
                done,
                lambda error: failed(error_sentence(error)),
                busy=f"Signing in to {_host_of(address)}.",
            )

        def _with_browser(
            address: str, done: Callable[[Any], None], failed: Callable[[str], None]
        ) -> Callable[[], None]:
            import webbrowser

            signing = account.BrowserSignIn(
                address, open_browser=lambda url: self._wx.CallAfter(webbrowser.open, url)
            )
            self._blog_off_thread(
                "micropub-browser-sign-in",
                signing.run,
                done,
                lambda error: failed(error_sentence(error)),
            )
            return signing.cancel

        dialog = MicropubSignInDialog(
            self.frame,
            sign_in=_with_token,
            browser_sign_in=_with_browser,
            announce=self._announce_result,
            site=site,
            notice=notice,
        )
        session = dialog.show(self._show_modal_dialog)
        if session is not None:
            then(session)

    def _micropub_load_config(self, session: Any, source: tuple[str, str]) -> None:
        from quill.core.micropub import api
        from quill.core.micropub.provider import error_sentence

        def _failed(error: BaseException) -> None:
            if isinstance(error, api.MicropubSignInExpired):
                self._micropub_expired(session, source)
                return
            self._announce_result(error_sentence(error))

        self._blog_off_thread(
            "micropub-config",
            lambda: api.get_config(session.endpoint, session.token),
            lambda config: self._micropub_choose(session, source, config),
            _failed,
            busy=f"Getting your blogs from {session.host}.",
        )

    def _micropub_expired(self, session: Any, source: tuple[str, str]) -> None:
        """The token was refused: forget it and ask to sign in again."""
        from quill.core.micropub import account

        account.forget_token(session.profile)
        # Said by the sign-in window as it opens, not announced over its opening.
        self._micropub_sign_in(
            lambda signed: self._micropub_load_config(signed, source),
            notice=f"Your sign-in to {session.host} has ended. Sign in again to publish.",
        )

    def _micropub_choose(self, session: Any, source: tuple[str, str], config: Any) -> None:
        from quill.core.micropub import account
        from quill.ui.micropub_dialogs import MicropubPublishDialog, micropub_places

        title, markdown = source
        dialog = MicropubPublishDialog(
            self.frame,
            signed_in_as=f"Signed in to {session.host}.",
            title=title,
            places=micropub_places(config.destinations, session.host),
            chosen=session.profile.destination,
        )
        answer = dialog.ask(self._show_modal_dialog)
        if answer is None:
            return
        if answer == "sign_out":
            self._micropub_sign_out_session(session)
            return
        chosen_title, place = answer
        account.remember_destination(session.profile, place.key)
        self._micropub_send(session, chosen_title, markdown, place, source)

    def _micropub_send(
        self, session: Any, title: str, markdown: str, place: Any, source: tuple[str, str]
    ) -> None:
        from quill.core.micropub import api
        from quill.core.publishing import create_publishing_remote_item

        def _work() -> Any:
            ok, message, document = create_publishing_remote_item(
                session.profile,
                session.token,
                content_kind="post",
                title=title,
                document_text=markdown,
                authoring_surface="markdown",
                status="publish" if place.public else "draft",
            )
            if not ok or document is None:
                if api.TOKEN_REFUSED in message:
                    raise api.MicropubSignInExpired(message)
                raise api.MicropubError(message)
            return message, document.remote_url

        def _failed(error: BaseException) -> None:
            from quill.core.micropub.provider import error_sentence

            if isinstance(error, api.MicropubSignInExpired):
                # As when the configuration is refused: sign in again, then carry on.
                self._micropub_expired(session, source)
                return
            self._announce_result(error_sentence(error))

        self._blog_off_thread(
            "micropub-publish",
            _work,
            lambda result: self._micropub_show_result(*result),
            _failed,
            busy=f"Sending the post to {place.spoken}.",
        )

    def _micropub_show_result(self, message: str, url: str) -> None:
        from quill.ui import micropub_dialogs

        self._blog_show_result(micropub_dialogs.MicropubResultDialog, message, url)

    def _micropub_sign_out_session(self, session: Any) -> None:
        from quill.core.micropub import account

        account.sign_out(session)
        where = (
            "Account, then App tokens"
            if session.host == "micro.blog" or session.host.endswith(".micro.blog")
            else "the site's settings"
        )
        # After the focus has gone back to the document: said at once, the focus
        # move would cut off its second half, which is the half that matters.
        self._wx.CallAfter(
            self._announce_result,
            f"Signed out of {session.host} on this computer. The token still works on "
            f"the site until you delete it there, in {where}.",
        )


def _host_of(address: str) -> str:
    """``example.com`` for whatever was typed, so the busy line is not read as a URL."""
    from quill.core.micropub import api

    try:
        return api.display_host(api.normalize_site_url(address))
    except api.MicropubError:
        return address
