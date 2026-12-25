"""The Mastodon Accounts window: add, remove, and choose the default account.

Split out of ``mastodon_dialogs`` on 2026-12-25 when moving the sign-in requests
off the UI thread took that module past its size budget. Adding an account is
three steps (register QUILL on the instance, authorize in the browser, exchange
the code), and each network step runs through
:func:`quill.ui.off_thread.run_off_thread` behind one ``_adding`` flag, so the
window keeps answering while a slow server thinks and a second press of Add
starts nothing (#4709 row 5).
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable

from quill.core.mastodon import accounts as account_store
from quill.core.mastodon import client
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.off_thread import run_off_thread


class MastodonAccountsDialog:
    """Add, remove, and choose the default Mastodon account."""

    def __init__(self, parent: object, *, announce=None) -> None:
        import wx

        self._wx = wx
        self._parent = parent
        self._announce = announce or (lambda _m: None)
        self._adding = False
        self._closed = False

        self.dialog = wx.Dialog(
            parent,
            title="Mastodon Accounts",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetSize(dip_size(self.dialog, 520, 360))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label="Acc&ounts:"), 0, wx.LEFT | wx.TOP, 12)
        self._list = wx.ListBox(self.dialog)
        self._list.SetName("Mastodon accounts")
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 12)

        self._spellcheck_check = wx.CheckBox(
            self.dialog, label="Spell-check &posts before sending (selected account)"
        )
        self._spellcheck_check.SetName("Spell-check posts before sending")
        root.Add(self._spellcheck_check, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        row = wx.BoxSizer(wx.HORIZONTAL)
        add_button = wx.Button(self.dialog, label="&Add Account...")
        self._remove_button = wx.Button(self.dialog, label="&Remove")
        self._default_button = wx.Button(self.dialog, label="Set as &Default")
        for button in (add_button, self._remove_button, self._default_button):
            row.Add(button, 0, wx.RIGHT, 8)
        root.Add(row, 0, wx.LEFT | wx.BOTTOM, 12)

        buttons = wx.StdDialogButtonSizer()
        close_button = wx.Button(self.dialog, wx.ID_OK, "&Close")
        buttons.AddButton(close_button)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 12)

        self.dialog.SetSizer(root)
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Close",
            escape_id=wx.ID_OK,
        )
        add_button.Bind(wx.EVT_BUTTON, lambda _e: self._on_add())
        self._remove_button.Bind(wx.EVT_BUTTON, lambda _e: self._on_remove())
        self._default_button.Bind(wx.EVT_BUTTON, lambda _e: self._on_set_default())
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._update_button_states())
        self._spellcheck_check.Bind(wx.EVT_CHECKBOX, lambda _e: self._on_toggle_spellcheck())
        self._refresh()
        self._list.SetFocus()

    def _update_button_states(self) -> None:
        """Enable Remove / Set as Default and sync the spell-check box to selection."""
        account = self._selected_account_obj()
        has_selection = account is not None
        self._remove_button.Enable(has_selection)
        self._default_button.Enable(has_selection)
        # Read the flag fresh from the store so it is always correct regardless of
        # toggles, and never resets the list selection (unlike _refresh).
        self._spellcheck_check.Enable(has_selection)
        self._spellcheck_check.SetValue(bool(account and account.spell_check_before_post))

    def _selected_account_obj(self) -> account_store.MastodonAccount | None:
        account_id = self._selected_id()
        return account_store.get_account(account_id) if account_id else None

    def _on_toggle_spellcheck(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        enabled = bool(self._spellcheck_check.GetValue())
        if not self._changed(
            lambda: account_store.set_spell_check_before_post(account_id, enabled)
        ):
            return
        self._announce(
            "Spell-check before posting turned on for this account."
            if enabled
            else "Spell-check before posting turned off for this account."
        )

    def _refresh(self, select: str | None = None) -> None:
        """Rebuild the list, staying on the account the person was working with.

        *select* names an account to land on (the one just added); otherwise the
        selection stays where it was, or, when its account is gone, on the row
        that took its place, never back at the top.
        """
        before = list(getattr(self, "_account_ids", []))
        wanted = select or (self._selected_id() if before else None)
        index = max(self._list.GetSelection(), 0)
        accounts = account_store.list_accounts()
        default_id = account_store.default_account_id()
        labels = []
        for account in accounts:
            mark = "  (default)" if account.id == default_id else ""
            labels.append(f"{account.display_name}{mark}")
        self._list.Set(labels)
        self._account_ids = [a.id for a in accounts]
        if labels:
            if wanted in self._account_ids:
                index = self._account_ids.index(wanted)
            elif before:
                index = min(index, len(labels) - 1)
            else:
                index = 0
            self._list.SetSelection(index)
        self._update_button_states()

    def _selected_id(self) -> str | None:
        index = self._list.GetSelection()
        if index < 0 or index >= len(self._account_ids):
            return None
        return self._account_ids[index]

    def _prompt(self, message: str, caption: str, default: str = "") -> str | None:
        # Stock wx.TextEntryDialog already ships accessible OK/Cancel buttons and
        # native Escape handling, so it needs no apply_modal_ids (the dialog
        # button contract is for custom dialogs).
        wx = self._wx
        entry = wx.TextEntryDialog(self.dialog, message, caption, value=default)
        result = show_modal_dialog(entry, caption, announce=self._announce)
        value = entry.GetValue().strip() if result == wx.ID_OK else None
        entry.Destroy()
        return value

    def _on_add(self) -> None:
        if self._adding:
            self._announce("Still adding the last account.")
            return
        instance = self._prompt(
            "Your Mastodon server (for example mastodon.social):",
            "Add Account: Server",
        )
        if not instance:
            return
        nickname = self._prompt(
            "A friendly name for this account (shown in the account list):",
            "Add Account: Nickname",
        )
        if nickname is None:
            return
        self._adding = True

        def _failed(error: BaseException) -> None:
            self._adding = False
            self._announce(f"Could not connect to that server: {error}")

        run_off_thread(
            lambda: client.register_app(instance),
            lambda credentials: self._authorize(instance, nickname, credentials),
            failed=_failed,
            name="mastodon-register",
            announce=self._announce,
            busy=f"Connecting to {instance}...",
            alive=self._still_open,
        )

    def _still_open(self) -> bool:
        """False once the window has closed; a late answer then changes nothing."""
        if self._closed:
            self._adding = False
        return not self._closed

    def _authorize(self, instance: str, nickname: str, credentials) -> None:
        """Step two of Add: the browser authorization, then the code."""
        try:
            webbrowser.open(client.authorize_url(instance, credentials.client_id))
        except client.MastodonError as error:
            self._adding = False
            self._announce(f"Could not connect to that server: {error}")
            return
        self._announce("Authorize QUILL in your browser, then paste the code here.")
        code = self._prompt(
            "Paste the authorization code from your browser:",
            "Add Account: Authorization Code",
        )
        if not code:
            self._adding = False
            return

        def _sign_in() -> tuple[str, str]:
            token = client.exchange_code(instance, credentials, code)
            # The @handle is for display only; fetching it must never discard a
            # validly authorized account. If verify_credentials fails (e.g. an
            # older app registration without read scope), keep the account and
            # fall back to the nickname for its label.
            try:
                handle = client.verify_credentials(instance, token)
            except client.MastodonError:
                handle = ""
            return token, handle

        def _failed(error: BaseException) -> None:
            self._adding = False
            self._announce(f"Authorization failed: {error}")

        run_off_thread(
            _sign_in,
            lambda signed: self._store_added(instance, nickname, credentials, *signed),
            failed=_failed,
            name="mastodon-sign-in",
            announce=self._announce,
            busy="Finishing sign-in...",
        )

    def _store_added(
        self, instance: str, nickname: str, credentials, token: str, handle: str
    ) -> None:
        """Step three of Add: save the account and land on it.

        Runs even when the window closed while the server answered: the person
        authorized the account, so it is kept and announced, not thrown away.
        """
        self._adding = False
        known = {a.id for a in account_store.list_accounts()}
        try:
            account_store.add_account(
                nickname=nickname,
                instance_url=client.normalize_instance_url(instance),
                handle=handle,
                client_id=credentials.client_id,
                client_secret=credentials.client_secret,
                access_token=token,
                scopes=client.SCOPES,
            )
        except (OSError, account_store.StoreUnreadableError) as error:
            # The sign-in could not be stored (#2427), or the accounts file
            # could not be read and was not rewritten (#2764): nothing was added, and
            # saying "Added" would leave an account that fails at the next post.
            from quill.core.error_codes import user_facing_message

            self._announce(
                f"{handle or nickname} was not added: its sign-in could not be saved. "
                f"{user_facing_message(error)}"
            )
            return
        added = [a.id for a in account_store.list_accounts() if a.id not in known]
        if not self._closed:
            self._refresh(select=added[-1] if added else None)
        self._announce(f"Added {handle or nickname}.")

    def _on_remove(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        account = account_store.get_account(account_id)
        wx = self._wx
        confirm = wx.MessageDialog(
            self.dialog,
            f"Remove the account {account.display_name if account else ''}? "
            "This deletes its saved sign-in from this computer.",
            "Remove Account",
            wx.YES_NO | wx.ICON_WARNING | wx.NO_DEFAULT,
        )
        # Stock MessageDialog: native Yes/No + Escape, no apply_modal_ids needed.
        result = show_modal_dialog(confirm, "Remove Account", announce=self._announce)
        confirm.Destroy()
        if result != wx.ID_YES:
            return
        if not self._changed(lambda: account_store.remove_account(account_id)):
            return
        self._refresh()
        self._announce("Account removed.")

    def _on_set_default(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        if not self._changed(lambda: account_store.set_default_account(account_id)):
            return
        self._refresh()
        self._announce("Default account set.")

    def _changed(self, change: Callable[[], object]) -> bool:
        """Run one accounts change; say so and return False when it was refused.

        A file that could not be read is never rewritten (#2764, family #3843).
        """
        try:
            change()
        except account_store.StoreUnreadableError as error:
            self._announce(f"{error.args[0]} Nothing was changed.")
            return False
        return True

    def show(self) -> int:
        try:
            return show_modal_dialog(self.dialog, "Mastodon Accounts", announce=self._announce)
        finally:
            self._closed = True


__all__ = ["MastodonAccountsDialog"]
