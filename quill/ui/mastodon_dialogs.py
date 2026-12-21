"""Accessible dialogs for posting to Mastodon (compose + account management).

Thin wx surfaces over the wx-free ``quill.core.mastodon`` package. Plain stock
controls so screen readers handle them natively; every modal goes through
``dialog_contract`` (``show_modal_dialog`` + ``apply_modal_ids``).

Two surfaces:

* :class:`MastodonComposeDialog` -- edit the text (prefilled from the editor),
  pick which account to post from (by nickname), choose visibility, see a live
  character count, and Post.
* :class:`MastodonAccountsDialog` -- add an account (register QUILL on the
  instance + one-time browser authorization), remove one, or set the default.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable

from quill.core.mastodon import accounts as account_store
from quill.core.mastodon import client
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

#: Post language presets offered in the compose dialog (#922). The first entry
#: is the "let the instance decide" default (no language field sent). The rest
#: are common ISO 639-1 two-letter codes; Mastodon files a post under the chosen
#: language's preset so a post written in one language is not mis-shelved under
#: the account's default. Kept short on purpose -- the field is a hint, not a
#: full locale picker.
LANGUAGES: tuple[tuple[str | None, str], ...] = (
    (None, "Default (instance)"),
    ("en", "English"),
    ("it", "Italian"),
    ("fr", "French"),
    ("es", "Spanish"),
    ("de", "German"),
    ("pt", "Portuguese"),
    ("nl", "Dutch"),
    ("pl", "Polish"),
    ("ru", "Russian"),
    ("ja", "Japanese"),
    ("zh", "Chinese"),
    ("ar", "Arabic"),
    ("hi", "Hindi"),
)


class MastodonComposeDialog:
    """Compose-and-post dialog. After a Post, ``posted_url`` is set."""

    def __init__(
        self,
        parent: object,
        *,
        initial_text: str,
        accounts: list[account_store.MastodonAccount],
        default_account_id: str | None,
        announce=None,
        spell_review=None,
        media_path=None,
        media_alt: str = "",
        on_preview=None,
        initial_character_limit: int | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce or (lambda _m: None)
        # A clip's audio to attach (Cast, podcast PR 9): adds a content warning,
        # the alt text and a Preview button. Nothing is uploaded until Post.
        self._media_path = media_path
        self._on_preview = on_preview
        # Optional callable(text_ctrl) -> None that runs the F7 spelling review
        # over the post text. Provided by MainFrame; None in tests / headless use.
        self._spell_review = spell_review
        self._accounts = accounts
        self.posted_url: str | None = None
        # Per-instance character limit for the selected account (#922). Starts at
        # the classic default; _refresh_character_limit updates it from the
        # instance's own /api/v2/instance when an account is selected.
        self._character_limit = client.DEFAULT_CHARACTER_LIMIT

        self.dialog = wx.Dialog(
            parent,
            title="Post to Mastodon",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetSize(dip_size(self.dialog, 560, 520))
        root = wx.BoxSizer(wx.VERTICAL)

        root.Add(wx.StaticText(self.dialog, label="Post from &account:"), 0, wx.LEFT | wx.TOP, 12)
        self._account_choice = wx.Choice(self.dialog, choices=[a.display_name for a in accounts])
        self._account_choice.SetName("Post from account")
        if accounts:
            selected = next((i for i, a in enumerate(accounts) if a.id == default_account_id), 0)
            self._account_choice.SetSelection(selected)
        root.Add(self._account_choice, 0, wx.EXPAND | wx.ALL, 12)

        root.Add(wx.StaticText(self.dialog, label="Post &text:"), 0, wx.LEFT, 12)
        self._text = wx.TextCtrl(self.dialog, value=initial_text, style=wx.TE_MULTILINE)
        self._text.SetName("Post text")
        root.Add(self._text, 1, wx.EXPAND | wx.ALL, 12)

        self._count = wx.StaticText(self.dialog, label="")
        root.Add(self._count, 0, wx.LEFT | wx.BOTTOM, 12)

        # On-demand spell check (F7 or the button), not only the per-account
        # check-before-post: run the shared review, which speaks the misspelled
        # word first and never over-talks.
        spell_button = wx.Button(self.dialog, label="Check &Spelling (F7)")
        spell_button.SetName("Check the spelling of the post")
        spell_button.Bind(wx.EVT_BUTTON, self._on_spell_check)
        root.Add(spell_button, 0, wx.LEFT | wx.BOTTOM, 12)

        # Visibility and language sit side by side so the dialog does not grow
        # taller just for the new chooser (#922).
        options_row = wx.BoxSizer(wx.HORIZONTAL)

        options_row.Add(wx.StaticText(self.dialog, label="&Visibility:"), 0, wx.RIGHT, 8)
        self._visibility = wx.Choice(
            self.dialog, choices=[label for _, label in client.VISIBILITIES]
        )
        self._visibility.SetName("Visibility")
        self._visibility.SetSelection(0)
        options_row.Add(self._visibility, 1, wx.EXPAND | wx.RIGHT, 12)

        options_row.Add(wx.StaticText(self.dialog, label="&Language:"), 0, wx.RIGHT, 8)
        self._language = wx.Choice(self.dialog, choices=[label for _, label in LANGUAGES])
        self._language.SetName("Post language")
        self._language.SetSelection(0)
        options_row.Add(self._language, 1, wx.EXPAND)
        root.Add(options_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        self._warning = self._alt = None
        if media_path is not None:
            root.Add(
                wx.StaticText(self.dialog, label="Content &warning (optional):"), 0, wx.LEFT, 12
            )
            self._warning = wx.TextCtrl(self.dialog)
            self._warning.SetName("Content warning")
            self._warning.SetHelpText("Hides the post behind this line until a reader opens it.")
            root.Add(self._warning, 0, wx.EXPAND | wx.ALL, 12)
            root.Add(wx.StaticText(self.dialog, label="Alt te&xt for the audio:"), 0, wx.LEFT, 12)
            self._alt = wx.TextCtrl(self.dialog, value=media_alt, style=wx.TE_MULTILINE)
            self._alt.SetName("Alt text for the audio")
            self._alt.SetHelpText(
                "What is said in the clip, for people who cannot hear it. It is cut to the "
                "server's limit when you post."
            )
            root.Add(self._alt, 1, wx.EXPAND | wx.ALL, 12)
            if on_preview is not None:
                preview = wx.Button(self.dialog, label="Play the &Clip")
                preview.SetHelpText("Plays exactly the audio that will be attached.")
                preview.Bind(wx.EVT_BUTTON, lambda _e: on_preview())
                root.Add(preview, 0, wx.LEFT | wx.BOTTOM, 12)
        buttons = wx.StdDialogButtonSizer()
        post_button = wx.Button(self.dialog, wx.ID_OK, "&Post")
        cancel_button = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        buttons.AddButton(post_button)
        buttons.AddButton(cancel_button)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 12)

        self.dialog.SetSizer(root)
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Post",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
            escape_id=wx.ID_CANCEL,
        )
        self._text.Bind(wx.EVT_TEXT, lambda _e: self._update_count())
        self._account_choice.Bind(wx.EVT_CHOICE, lambda _e: self._refresh_character_limit())
        post_button.Bind(wx.EVT_BUTTON, self._on_post)
        # F7 runs the spelling review from anywhere in the dialog.
        spell_accel_id = wx.NewIdRef()
        self.dialog.Bind(wx.EVT_MENU, self._on_spell_check, id=spell_accel_id)
        self.dialog.SetAcceleratorTable(
            wx.AcceleratorTable([wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F7, spell_accel_id)])
        )
        # Clips already looked this up in a worker. Opening the dialog should
        # not repeat the request, even when the lookup fell back to a default.
        if initial_character_limit is None:
            self._refresh_character_limit()
        else:
            self._character_limit = initial_character_limit
            self._update_count()
        self._text.SetInsertionPointEnd()
        self._text.SetFocus()

    def _refresh_character_limit(self) -> None:
        """Look up the selected account's instance character limit (#922).

        Runs a one-time unauthenticated GET /api/v2/instance (cached per instance
        for the process lifetime) under a busy cursor so the live counter
        reflects e.g. poliversity.it's 9999 instead of the classic 500. Any
        failure leaves the default in place and never blocks posting.
        """
        account = self._selected_account()
        if account is None:
            self._character_limit = client.DEFAULT_CHARACTER_LIMIT
            self._update_count()
            return
        try:
            with self._wx.BusyCursor():
                self._character_limit = client.instance_character_limit(account.instance_url)
        except client.MastodonError:
            self._character_limit = client.DEFAULT_CHARACTER_LIMIT
        self._update_count()

    def _update_count(self) -> None:
        used = len(self._text.GetValue())
        remaining = self._character_limit - used
        limit = self._character_limit
        self._count.SetLabel(f"{used} characters, {remaining} remaining (limit {limit})")

    def _selected_account(self) -> account_store.MastodonAccount | None:
        if not self._accounts:
            return None
        index = max(0, self._account_choice.GetSelection())
        return self._accounts[index]

    def _on_spell_check(self, _event: object) -> None:
        """F7 / Check Spelling: run the shared spelling review over the post text
        now. The review speaks the misspelled word first, then spells it, and
        cancels pending speech so it never over-talks."""
        if self._spell_review is None:
            self._announce("Spell check is not available here.")
            return
        if not self._text.GetValue().strip():
            self._announce("Nothing to check: the post is empty.")
            self._text.SetFocus()
            return
        self._spell_review(self._text)

    def _on_post(self, _event: object) -> None:
        text = self._text.GetValue()
        if not text.strip():
            self._announce("Cannot post: the text is empty.")
            self._text.SetFocus()
            return
        account = self._selected_account()
        if account is None:
            self._announce("Add an account first.")
            return
        # Proofread before sending when this account opts in (off by default).
        # The review edits the post text in place; re-read it afterwards.
        if account.spell_check_before_post and self._spell_review is not None:
            self._spell_review(self._text)
            text = self._text.GetValue()
            if not text.strip():
                self._announce("Cannot post: the text is empty.")
                self._text.SetFocus()
                return
        visibility = client.VISIBILITIES[max(0, self._visibility.GetSelection())][0]
        # None (the first "Default (instance)" entry) omits the language field so
        # the instance keeps its default; any other choice sends the ISO 639-1
        # code so a post written in one language is not mis-shelved under the
        # account's default language (#922).
        language = LANGUAGES[max(0, self._language.GetSelection())][0]
        token = account_store.access_token_for(account.id)
        if not token:
            self._announce("That account is not signed in. Remove and re-add it.")
            return
        try:
            with self._wx.BusyCursor():
                self.posted_url = self._publish(account, token, text, visibility, language)
        except client.MastodonError as error:
            self._announce(f"Could not post: {error}")
            return
        self.dialog.EndModal(self._wx.ID_OK)

    def _publish(self, account, token, text, visibility, language) -> str:
        """Post the text, with the clip's audio attached when there is one."""
        if self._media_path is None:
            return client.post_status(
                account.instance_url, token, text, visibility, language=language
            )
        from quill.core.mastodon import media
        from quill.core.podcasts.clip_post import PostRequest, publish_clip

        if media.needs_media_scope(account.scopes):
            raise client.MastodonError(
                "This account needs to sign in again to attach audio. Remove it in the "
                "account list and add it back, or post the words and link without audio."
            )

        return publish_clip(
            PostRequest(
                account.instance_url,
                token,
                self._media_path,
                text,
                self._alt.GetValue() if self._alt is not None else "",
                visibility,
                language,
                self._warning.GetValue() if self._warning is not None else "",
            ),
            progress=self._announce,
        )

    def show(self) -> int:
        return show_modal_dialog(self.dialog, "Post to Mastodon", announce=self._announce)


class MastodonAccountsDialog:
    """Add, remove, and choose the default Mastodon account."""

    def __init__(self, parent: object, *, announce=None) -> None:
        import wx

        self._wx = wx
        self._parent = parent
        self._announce = announce or (lambda _m: None)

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
        try:
            with self._wx.BusyCursor():
                credentials = client.register_app(instance)
            url = client.authorize_url(instance, credentials.client_id)
            webbrowser.open(url)
        except client.MastodonError as error:
            self._announce(f"Could not connect to that server: {error}")
            return
        self._announce("Authorize QUILL in your browser, then paste the code here.")
        code = self._prompt(
            "Paste the authorization code from your browser:",
            "Add Account: Authorization Code",
        )
        if not code:
            return
        try:
            with self._wx.BusyCursor():
                token = client.exchange_code(instance, credentials, code)
        except client.MastodonError as error:
            self._announce(f"Authorization failed: {error}")
            return
        # The @handle is for display only; fetching it must never discard a
        # validly authorized account. If verify_credentials fails (e.g. an
        # older app registration without read scope), keep the account and
        # fall back to the nickname for its label.
        handle = ""
        try:
            with self._wx.BusyCursor():
                handle = client.verify_credentials(instance, token)
        except client.MastodonError:
            handle = ""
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
        return show_modal_dialog(self.dialog, "Mastodon Accounts", announce=self._announce)


__all__ = ["MastodonAccountsDialog", "MastodonComposeDialog"]
