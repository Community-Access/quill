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

The accounts window lives in ``mastodon_accounts_dialog`` and is re-exported
here. Every network call (the instance's character limit and the post itself
here, the three sign-in requests there) runs through :func:`quill.ui.off_thread.run_off_thread`,
so the window keeps answering the keyboard and the screen reader while a slow
server thinks (#4709 row 5). Each waits behind one flag, so a second press says
the first is still going instead of sending twice.
"""

from __future__ import annotations

from quill.core.mastodon import accounts as account_store
from quill.core.mastodon import client
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.mastodon_accounts_dialog import MastodonAccountsDialog
from quill.ui.off_thread import LatestOnly, run_off_thread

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
        self._posting = False
        self._closed = False
        self._limit_requests = LatestOnly()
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

        A one-time unauthenticated GET /api/v2/instance (cached per instance for
        the process lifetime), made off the UI thread, so the live counter
        reflects e.g. poliversity.it's 9999 instead of the classic 500. The
        counter shows the classic limit until the answer arrives; an answer for
        an account the person has since moved off is dropped. Any failure leaves
        the default in place and never blocks posting.
        """
        current = self._limit_requests.issue()
        self._character_limit = client.DEFAULT_CHARACTER_LIMIT
        self._update_count()
        account = self._selected_account()
        if account is None:
            return
        instance_url = account.instance_url

        def _apply(limit: object) -> None:
            self._character_limit = int(limit) if limit else client.DEFAULT_CHARACTER_LIMIT
            self._update_count()

        run_off_thread(
            lambda: client.instance_character_limit(instance_url),
            _apply,
            failed=lambda _error: None,
            name="mastodon-character-limit",
            alive=lambda: not self._closed,
            current=current,
        )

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
        if self._posting:
            self._announce("Still posting.")
            return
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
        # Everything the post needs is read from the controls here, on the UI
        # thread; the worker touches no window.
        alt = self._alt.GetValue() if self._alt is not None else ""
        warning = self._warning.GetValue() if self._warning is not None else ""
        self._posting = True

        def _posted(url: object) -> None:
            self._posting = False
            if self._closed:
                # Cancel does not recall a request already sent: the post went
                # out, so say so instead of leaving it unreported.
                self._announce("Posted to Mastodon." + (f" {url}" if url else ""))
                return
            self.posted_url = str(url or "")
            self.dialog.EndModal(self._wx.ID_OK)

        def _failed(error: BaseException) -> None:
            self._posting = False
            self._announce(f"Could not post: {error}")

        run_off_thread(
            lambda: self._publish(account, token, text, visibility, language, alt, warning),
            _posted,
            failed=_failed,
            name="mastodon-post",
            announce=self._announce,
            busy="Posting...",
        )

    def _publish(self, account, token, text, visibility, language, alt="", warning="") -> str:
        """Post the text, with the clip's audio attached when there is one.

        Runs on a worker: it is handed values, never controls, and its progress
        lines go back to the UI thread before they are spoken.
        """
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
                alt,
                visibility,
                language,
                warning,
            ),
            progress=lambda message: self._wx.CallAfter(self._announce, message),
        )

    def show(self) -> int:
        try:
            return show_modal_dialog(self.dialog, "Post to Mastodon", announce=self._announce)
        finally:
            self._closed = True
            # The window was never destroyed before 2026-12-25; every late
            # answer checks _closed first, so nothing touches it afterwards.
            self.dialog.Destroy()


__all__ = ["MastodonAccountsDialog", "MastodonComposeDialog"]
