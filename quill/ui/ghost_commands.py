"""Ghost in both editors: Publish to Ghost, and Sign Out of Ghost.

One implementation. QUILL mixes :class:`GhostCommandsMixin` into its main frame
through ``quill/ui/main_frame_blogs.py`` (Tools > Share), and QUILL Lite hands
the same class one of its windows through ``quill/apps/lite_blogs.py``
(Tools > Share). Neither adapter has commands of its own
(``tests/unit/ui/test_blog_shared_commands.py``).

The flow, for a listener: Publish asks for the site's address and an Admin API
key the first time only, then asks for the title and whether the post is
published now or kept as a draft, then says where it went in a window that
copies or opens the link -- the public post, or a draft's place in Ghost's
editor. A refused key asks to sign in again instead of failing.

Publishing goes through the publishing registry
(:func:`quill.core.publishing.create_publishing_remote_item`, provider
``ghost``), which turns the document into the HTML QUILL sends WordPress;
signing in and out through :mod:`quill.core.ghost.account`, which keeps the
key and nothing else. Every network call runs on the host's task manager and
answers through ``wx.CallAfter``. Off in Safe Mode.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.blog_publish_commands import BlogCommandsBase

__all__ = ["GHOST_ROWS", "GhostCommandsMixin"]

#: ``(command id, menu label, handler)``, in Tools > Share after Micropub, in
#: both editors. Keyless, with the reason in test_family_rules_and_gates (rule 9).
GHOST_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.publish_to_ghost", "Publish to &Ghost...", "publish_to_ghost"),
    ("tools.ghost_sign_out", "Sign Out of G&host", "ghost_sign_out"),
)

_SAFE_MODE = "Ghost publishing is off in Safe Mode."


class GhostCommandsMixin(BlogCommandsBase):
    """The two Ghost commands, for any host of :class:`BlogCommandsBase`."""

    # -- the commands ---------------------------------------------------------

    def publish_to_ghost(self) -> None:
        """Tools > Share > Publish to Ghost: this document, published or as a draft."""
        source = self._blog_source_or_say(_SAFE_MODE)
        if source is None:
            return
        from quill.core.ghost import account

        session = account.saved_session()
        if session is None:
            self._ghost_sign_in(lambda signed: self._ghost_choose(signed, source))
            return
        self._ghost_choose(session, source)

    def ghost_sign_out(self) -> None:
        """Tools > Share > Sign Out of Ghost: forget the key here."""
        if self._safe_mode:
            self._announce_result(_SAFE_MODE)
            return
        from quill.core.ghost import account

        session = account.saved_session()
        if session is None:
            self._announce_result("You are not signed in to a Ghost site.")
            return
        self._ghost_sign_out_session(session)

    # -- the steps ------------------------------------------------------------

    def _ghost_sign_in(self, then: Callable[[Any], None], *, notice: str = "") -> None:
        """Open the sign-in window; *then* gets the session once the site accepts."""
        from quill.core.ghost import account, api
        from quill.core.ghost.provider import error_sentence
        from quill.ui.ghost_dialogs import GhostSignInDialog

        saved = account.saved_account()
        site = saved.site_url.removeprefix("https://") if saved is not None else ""

        def _sign_in(
            address: str, key: str, done: Callable[[Any], None], failed: Callable[[str], None]
        ) -> None:
            self._blog_off_thread(
                "ghost-sign-in",
                lambda: account.sign_in(address, key),
                done,
                lambda error: failed(
                    error_sentence(error)
                    if isinstance(error, api.GhostError)
                    else "QUILL could not finish signing in on this computer. Try again."
                ),
                busy=f"Signing in to {_host_of(address)}.",
            )

        dialog = GhostSignInDialog(
            self.frame,
            sign_in=_sign_in,
            announce=self._announce_result,
            site=site,
            notice=notice,
        )
        session = dialog.show(self._show_modal_dialog)
        if session is not None:
            then(session)

    def _ghost_choose(self, session: Any, source: tuple[str, str]) -> None:
        from quill.core.ghost import account
        from quill.ui.ghost_dialogs import GhostPublishDialog, ghost_places

        title, markdown = source
        dialog = GhostPublishDialog(
            self.frame,
            signed_in_as=f"Signed in to {session.title} ({session.host}).",
            title=title,
            places=ghost_places(session.title),
            chosen=session.profile.destination,
        )
        answer = dialog.ask(self._show_modal_dialog)
        if answer is None:
            return
        if answer == "sign_out":
            self._ghost_sign_out_session(session)
            return
        chosen_title, place = answer
        account.remember_destination(session.profile, place.key)
        self._ghost_send(session, chosen_title, markdown, place, source)

    def _ghost_send(
        self, session: Any, title: str, markdown: str, place: Any, source: tuple[str, str]
    ) -> None:
        from quill.core.ghost import api
        from quill.core.publishing import create_publishing_remote_item

        def _work() -> Any:
            ok, message, document = create_publishing_remote_item(
                session.profile,
                session.key,
                content_kind="post",
                title=title,
                document_text=markdown,
                authoring_surface="markdown",
                status="publish" if place.public else "draft",
            )
            if not ok or document is None:
                if api.KEY_REFUSED in message:
                    raise api.GhostSignInExpired(message)
                raise api.GhostError(message)
            return message, document.remote_url

        def _failed(error: BaseException) -> None:
            from quill.core.ghost.provider import error_sentence

            if isinstance(error, api.GhostSignInExpired):
                self._ghost_expired(session, (title, markdown))  # the edited title too
                return
            self._announce_result(error_sentence(error))

        self._blog_off_thread(
            "ghost-publish",
            _work,
            lambda result: self._ghost_show_result(*result),
            _failed,
            busy=f"Sending the post to {place.spoken}.",
        )

    def _ghost_expired(self, session: Any, source: tuple[str, str]) -> None:
        """The key was refused: forget it and ask to sign in again."""
        from quill.core.ghost import account

        account.forget_key(session.profile)
        # Said by the sign-in window as it opens, not announced over its opening.
        self._ghost_sign_in(
            lambda signed: self._ghost_choose(signed, source),
            notice=(
                f"{session.host} no longer accepts your Admin API key. Sign in again to publish."
            ),
        )

    def _ghost_show_result(self, message: str, url: str) -> None:
        from quill.ui import ghost_dialogs

        self._blog_show_result(ghost_dialogs.GhostResultDialog, message, url)

    def _ghost_sign_out_session(self, session: Any) -> None:
        from quill.core.ghost import account

        account.sign_out(session)
        # After the focus has gone back to the document, so the focus move does
        # not cut off the second half, which is the half that matters.
        self._wx.CallAfter(
            self._announce_result,
            f"Signed out of {session.title} on this computer. The key still works until "
            "you delete the integration in Ghost Admin, under Settings, then Integrations.",
        )


def _host_of(address: str) -> str:
    """``example.com`` for whatever was typed, so the busy line is not read as a URL."""
    from quill.core.ghost import api

    try:
        return api.display_host(api.normalize_site_url(address))
    except api.GhostError:
        return address
