"""Mastodon in both editors: post, accounts, view a profile, add a user to a list.

One implementation. QUILL mixes :class:`MastodonCommandsMixin` into its main
frame (``quill/ui/main_frame_mastodon_social.py`` re-exports it under its old
name), and QUILL Lite hands the same class one of its windows through a small
adapter (``quill/apps/lite_mastodon.py``). Neither editor has commands of its
own here, which is the point: a second implementation is how the two drift.

Thin wx wiring over :mod:`quill.core.mastodon`. Every network call -- the
lookups, the follow/unfollow toggle and the list change -- runs on the host's
task manager through ``run_off_thread``, and every one reports its failure
(#4706 row 7). Disabled in Safe Mode. A host provides ``frame`` (the parent
window), ``_wx``, ``_safe_mode``, ``_task_manager``, ``_announce_result`` and
``_show_modal_dialog``; ``editor`` and ``_spell_review_textctrl`` are used by
Post to Mastodon when the host has them.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.off_thread import run_off_thread

__all__ = ["MastodonCommandsMixin"]


class MastodonCommandsMixin:
    """Every Mastodon command, for any host that provides the six names below."""

    frame: Any
    _wx: Any
    _safe_mode: bool
    _task_manager: Any

    def _announce_result(self, message: str) -> None: ...  # provided by host

    def _show_modal_dialog(self, dialog: Any, label: str) -> int: ...  # provided by host

    def _mastodon_off_thread(
        self,
        name: str,
        work: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        """Run one Mastodon request on the host's task manager."""
        run_off_thread(
            work,
            done,
            failed=failed,
            name=name,
            submit=self._task_manager.submit,
            call_after=self._wx.CallAfter,
        )

    def _mastodon_creds(self) -> tuple[Any, str] | None:
        """The default account and its access token, or None (announcing why)."""
        from quill.core.mastodon import accounts as account_store

        if self._safe_mode:
            self._announce_result("Mastodon is disabled in Safe Mode.")
            return None
        accounts = account_store.list_accounts()
        if not accounts:
            self._announce_result("Add a Mastodon account first.")
            return None
        default_id = account_store.default_account_id()
        account = next((a for a in accounts if a.id == default_id), accounts[0])
        token = account_store.access_token_for(account.id)
        if not token:
            self._announce_result("That Mastodon account has no saved sign-in.")
            return None
        return account, token

    def _ask_handle(self, title: str) -> str:
        wx = self._wx
        with wx.TextEntryDialog(self.frame, "Mastodon handle (e.g. @name@server):", title) as dlg:
            dlg.SetName("Mastodon handle")
            from quill.ui.dialog_contract import apply_modal_ids

            apply_modal_ids(dlg, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            if self._show_modal_dialog(dlg, title) != wx.ID_OK:
                return ""
            return dlg.GetValue().strip()

    def view_mastodon_profile(self) -> None:
        """View a Mastodon account: your relationship both ways, with a
        Follow/Unfollow button."""
        creds = self._mastodon_creds()
        if creds is None:
            return
        account, token = creds
        handle = self._ask_handle("View Mastodon Profile")
        if not handle:
            return
        from quill.core.mastodon import social

        self._announce_result(f"Looking up {handle}...")

        def _work() -> object:
            who = social.lookup_account(account.instance_url, token, handle)
            rel = social.relationship(account.instance_url, token, who.id)
            # Recent posts are a bonus, not the point of the dialog: a private
            # account or an instance that refuses the endpoint must still open a
            # profile, so this failure is swallowed and the list is simply absent.
            try:
                posts = social.account_statuses(account.instance_url, token, who.id)
            except social.MastodonError:
                posts = []
            return (who, rel, posts)

        self._mastodon_off_thread(
            "mastodon-profile",
            _work,
            lambda result: self._open_profile_dialog(account, token, result),
            lambda error: self._open_profile_dialog(account, token, error),
        )

    def _open_profile_dialog(self, account: Any, token: str, result: object) -> None:
        from quill.core.mastodon import social
        from quill.ui.mastodon_social_dialogs import MastodonProfileDialog

        if isinstance(result, BaseException):
            self._announce_result(f"Could not open the profile: {result}")
            return
        who, rel, posts = result  # type: ignore[misc]

        def _toggle(follow: bool, finish: Callable[[Any], None]) -> None:
            def _failed(error: BaseException) -> None:
                verb = "follow" if follow else "unfollow"
                self._announce_result(f"Could not {verb} {who.label}: {error}")
                finish(None)

            self._mastodon_off_thread(
                "mastodon-follow",
                lambda: social.set_following(account.instance_url, token, who.id, follow=follow),
                finish,
                _failed,
            )

        MastodonProfileDialog(
            self.frame,
            account=who,
            relationship=rel,
            on_toggle_follow=_toggle,
            statuses=posts,
            announce=self._announce_result,
        ).show()

    def mastodon_add_user_to_list(self) -> None:
        """Look up an account and add it to one of your Mastodon lists (Mastodon
        requires that you follow the account first)."""
        creds = self._mastodon_creds()
        if creds is None:
            return
        account, token = creds
        handle = self._ask_handle("Add a User to a Mastodon List")
        if not handle:
            return
        from quill.core.mastodon import social

        self._announce_result(f"Looking up {handle} and your lists...")

        def _work() -> object:
            who = social.lookup_account(account.instance_url, token, handle)
            return (who, social.get_lists(account.instance_url, token))

        self._mastodon_off_thread(
            "mastodon-add-list",
            _work,
            lambda result: self._finish_add_to_list(account, token, result),
            lambda error: self._finish_add_to_list(account, token, error),
        )

    def _finish_add_to_list(self, account: Any, token: str, result: object) -> None:
        from quill.core.mastodon import social
        from quill.ui.mastodon_social_dialogs import choose_from_list

        if isinstance(result, BaseException):
            self._announce_result(f"Could not load your lists: {result}")
            return
        who, lists = result  # type: ignore[misc]
        if not lists:
            self._announce_result("You have no Mastodon lists yet.")
            return
        chosen = choose_from_list(self.frame, lists=lists, announce=self._announce_result)
        if chosen is None:
            return
        self._mastodon_off_thread(
            "mastodon-list-change",
            lambda: social.add_to_list(account.instance_url, token, chosen.id, [who.id]),
            lambda _result: self._announce_result(f"Added {who.label} to {chosen.title}."),
            lambda error: self._announce_result(
                f"Could not add {who.label} to {chosen.title}: {error}"
            ),
        )

    def post_to_mastodon(self) -> None:
        """Compose and publish the selection (or the whole document) to Mastodon.

        Grabs the editor selection if there is one, otherwise the whole document,
        then opens the compose dialog. If no account is set up yet, the accounts
        manager is offered first. Disabled in Safe Mode.
        """
        if self._safe_mode:
            self._announce_result("Mastodon posting is disabled in Safe Mode.")
            return
        editor = getattr(self, "editor", None)
        if editor is None:
            return
        selected = editor.GetStringSelection()
        self.compose_mastodon_post(selected if selected.strip() else editor.GetValue())

    def compose_mastodon_post(self, text: str) -> None:
        """Open the compose box holding *text*; nothing is sent until Post.

        Post to Mastodon hands it the document, and the listening apps hand it
        what is playing (``quill/ui/share_listening.py``).
        """
        if self._safe_mode:
            self._announce_result("Mastodon posting is disabled in Safe Mode.")
            return
        from quill.core.mastodon import accounts as _accounts
        from quill.ui.mastodon_dialogs import (
            MastodonAccountsDialog,
            MastodonComposeDialog,
        )

        accounts = _accounts.list_accounts()
        if not accounts:
            self._announce_result("Add a Mastodon account to post.")
            MastodonAccountsDialog(self.frame, announce=self._announce_result).show()
            accounts = _accounts.list_accounts()
            if not accounts:
                return
        dialog = MastodonComposeDialog(
            self.frame,
            initial_text=text,
            accounts=accounts,
            default_account_id=_accounts.default_account_id(),
            announce=self._announce_result,
            spell_review=getattr(self, "_spell_review_textctrl", None),
        )
        if dialog.show() == self._wx.ID_OK:
            url = dialog.posted_url or ""
            self._announce_result("Posted to Mastodon." + (f" {url}" if url else ""))

    def manage_mastodon_accounts(self) -> None:
        """Open the Mastodon account manager (add, remove, set default)."""
        from quill.ui.mastodon_dialogs import MastodonAccountsDialog

        MastodonAccountsDialog(self.frame, announce=self._announce_result).show()
