"""WriteFreely in both editors: Publish to WriteFreely, and Sign Out of WriteFreely.

One implementation. QUILL mixes :class:`WriteFreelyCommandsMixin` into its main
frame through ``quill/ui/main_frame_writefreely.py`` (Tools > Share), and QUILL
Lite hands the same class one of its windows through ``quill/apps/lite_writefreely.py``
(Tools > Share via WriteFreely). Neither adapter has commands of its own
(``tests/unit/ui/test_writefreely_shared_commands.py``).

The flow, for a listener: Publish asks for the instance address, username and
password the first time only; then fetches the account's blogs; then asks for
the title (the document's, ready to change) and where the post goes -- a blog,
or Drafts; then says where it went in a window that copies or opens the link.
An expired sign-in asks for the password again instead of failing.

Publishing goes through the publishing registry
(:func:`quill.core.publishing.create_publishing_remote_item`, provider
``writefreely``); signing in and out through :mod:`quill.core.writefreely.account`,
which keeps the token and never the password. Every network call runs on the
host's task manager and answers through ``wx.CallAfter``. Off in Safe Mode.

The host contract (``frame``, ``_task_manager``, ``_announce_result``,
``_blog_post_source`` and the rest) is :class:`quill.ui.blog_publish_commands.BlogCommandsBase`,
shared with the Micropub and Ghost commands.

Announcements (rule 12): each is *routine* or *worth knowing* and fires once
per press -- the busy line while blogs load or a post is sent, then one outcome.
The window that follows a success says where the post went, so success itself
is not spoken a second time.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.blog_publish_commands import BlogCommandsBase, split_title

__all__ = ["WRITEFREELY_ROWS", "WriteFreelyCommandsMixin", "split_title"]

#: ``(command id, menu label, handler)``, in Tools > Share after Mastodon, in
#: both editors. Keyless, with the reason in test_family_rules_and_gates:
#: publishing a post is occasional and opens a window that asks where it goes (rule 9).
WRITEFREELY_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.publish_to_writefreely", "Publish to &WriteFreely...", "publish_to_writefreely"),
    ("tools.writefreely_sign_out", "Sign &Out of WriteFreely", "writefreely_sign_out"),
)


class WriteFreelyCommandsMixin(BlogCommandsBase):
    """The two WriteFreely commands, for any host of :class:`BlogCommandsBase`."""

    # -- the commands ---------------------------------------------------------

    def publish_to_writefreely(self) -> None:
        """Tools > Share > Publish to WriteFreely: this document, as a post or a draft."""
        source = self._blog_source_or_say("WriteFreely publishing is off in Safe Mode.")
        if source is None:
            return
        from quill.core.writefreely import account

        session = account.saved_session()
        if session is None:
            self._writefreely_sign_in(lambda signed: self._writefreely_load_blogs(signed, source))
            return
        self._writefreely_load_blogs(session, source)

    def writefreely_sign_out(self) -> None:
        """Tools > Share > Sign Out of WriteFreely: end the sign-in there and here."""
        if self._safe_mode:
            self._announce_result("WriteFreely publishing is off in Safe Mode.")
            return
        from quill.core.writefreely import account

        session = account.saved_session()
        if session is None:
            self._announce_result("You are not signed in to WriteFreely.")
            return
        self._writefreely_sign_out_session(session)

    # -- the steps ------------------------------------------------------------

    def _writefreely_sign_in(
        self,
        then: Callable[[Any], None],
        *,
        instance: str = "",
        username: str = "",
        notice: str = "",
    ) -> None:
        """Open the sign-in window; *then* gets the session once the instance accepts."""
        from quill.core.writefreely import account
        from quill.core.writefreely.provider import error_sentence
        from quill.ui.writefreely_dialogs import WriteFreelySignInDialog

        saved = account.saved_account()
        if saved is not None:
            instance = instance or saved.site_url.removeprefix("https://")
            username = username or saved.account_identifier

        def _sign_in(
            address: str,
            user: str,
            password: str,
            done: Callable[[Any], None],
            failed: Callable[[str], None],
        ) -> None:
            self._blog_off_thread(
                "writefreely-sign-in",
                lambda: account.sign_in(address, user, password),
                done,
                lambda error: failed(error_sentence(error)),
                busy=f"Signing in to {address}.",
            )

        dialog = WriteFreelySignInDialog(
            self.frame,
            sign_in=_sign_in,
            announce=self._announce_result,
            instance=instance,
            username=username,
            notice=notice,
        )
        session = dialog.show(self._show_modal_dialog)
        if session is not None:
            then(session)

    def _writefreely_load_blogs(self, session: Any, source: tuple[str, str]) -> None:
        from quill.core.writefreely import api
        from quill.core.writefreely.provider import error_sentence

        def _failed(error: BaseException) -> None:
            if isinstance(error, api.WriteFreelySignInExpired):
                self._writefreely_expired(session, source)
                return
            self._announce_result(error_sentence(error))

        self._blog_off_thread(
            "writefreely-blogs",
            lambda: api.list_collections(session.instance_url, session.token),
            lambda blogs: self._writefreely_choose(session, source, blogs),
            _failed,
            busy=f"Getting your blogs from {session.host}.",
        )

    def _writefreely_expired(self, session: Any, source: tuple[str, str]) -> None:
        """The token was refused: forget it and ask for the password again."""
        from quill.core.writefreely import account

        account.forget_token(session.profile)
        # Said by the sign-in window as it opens, not announced: the window's own
        # speech would talk over an announcement made a moment before it.
        self._writefreely_sign_in(
            lambda signed: self._writefreely_load_blogs(signed, source),
            notice=f"Your sign-in to {session.host} has ended. Sign in again to publish.",
        )

    def _writefreely_choose(self, session: Any, source: tuple[str, str], blogs: Any) -> None:
        from quill.core.writefreely import account
        from quill.ui.writefreely_dialogs import WriteFreelyPublishDialog

        title, markdown = source
        dialog = WriteFreelyPublishDialog(
            self.frame,
            signed_in_as=f"Signed in as {session.username} on {session.host}.",
            title=title,
            blogs=blogs,
            destination=session.profile.destination,
            host=session.host,
        )
        answer = dialog.show(self._show_modal_dialog)
        if answer is None:
            return
        if answer == "sign_out":
            self._writefreely_sign_out_session(session)
            return
        chosen_title, alias, label = answer
        account.remember_destination(session.profile, alias)
        self._writefreely_send(session, chosen_title, markdown, alias, label)

    def _writefreely_send(
        self, session: Any, title: str, markdown: str, alias: str, label: str
    ) -> None:
        from quill.core.publishing import create_publishing_remote_item
        from quill.core.writefreely import api

        def _work() -> Any:
            ok, message, document = create_publishing_remote_item(
                session.profile,
                session.token,
                content_kind="post",
                title=title,
                document_text=markdown,
                authoring_surface="markdown",
                status="publish" if alias else "draft",
            )
            if not ok or document is None:
                raise api.WriteFreelyError(message)
            return message, document.remote_url

        where = f"{label} on {session.host}" if alias else f"your Drafts on {session.host}"
        self._blog_off_thread(
            "writefreely-publish",
            _work,
            lambda result: self._writefreely_show_result(*result),
            self._writefreely_send_failed,
            busy=f"Sending the post to {where}.",
        )

    def _writefreely_send_failed(self, error: BaseException) -> None:
        from quill.core.writefreely.provider import error_sentence

        self._announce_result(error_sentence(error))

    def _writefreely_show_result(self, message: str, url: str) -> None:
        from quill.ui import writefreely_dialogs

        self._blog_show_result(writefreely_dialogs.WriteFreelyResultDialog, message, url)

    def _writefreely_sign_out_session(self, session: Any) -> None:
        from quill.core.writefreely import account

        host = session.host

        def _done(confirmed: bool) -> None:
            if confirmed:
                self._announce_result(f"Signed out of WriteFreely on {host}.")
            else:
                self._announce_result(
                    f"Signed out on this computer. {host} could not be reached, so "
                    "its own record of the sign-in ends when it expires."
                )

        self._blog_off_thread(
            "writefreely-sign-out",
            lambda: account.sign_out(session),
            _done,
            lambda error: self._announce_result(f"Could not sign out: {error}"),
        )
