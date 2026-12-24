"""Podcast Index credentials: where a key and a secret go, and where they do not.

Podcast Index is the second directory Add Podcast can search, and it is the one
that knows the Podcasting 2.0 tags. It needs a key and a secret, which anybody
can register for free at podcastindex.org -- and which most people never will,
which is exactly why iTunes stays the default and why this window is somewhere
you go rather than something you meet.

**The secrets never touch a settings file.** They go into the platform
credential store (DPAPI on Windows), like every other secret QUILL holds, and
``podcasts.json`` records nothing about them at all -- not even that they exist.

Keep the secret masked. Only its character count may reach announcements,
which can also appear in history, logs or a connected display. Show personal
credentials only, never the application's fallback key or secret.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids

__all__ = ["DirectoryCredentialsDialog", "open_directory_credentials"]

TITLE = "Podcast Index Credentials"

_INTRO = (
    "Podcast Index is a second podcast directory. It is free, and it carries "
    "the extra information some podcasts publish -- chapters, transcripts, and "
    "the moments a show marked as worth hearing. It needs a key and a secret, "
    "which you can get for nothing at api.podcastindex.org/signup. A key "
    "entered here works in QUILL Cast and Quill Radio alike. Leave these empty "
    "and finding podcasts uses Apple Podcasts, as it always has."
)


class DirectoryCredentialsDialog:
    """Returns ``(key, secret)`` on OK, or ``None`` on Cancel."""

    def __init__(
        self,
        parent: object,
        *,
        key: str = "",
        secret: str = "",
        announce_cb: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._result: tuple[str, str] | None = None

        self.dialog = wx.Dialog(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE)
        root = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(self.dialog, label=_INTRO)
        intro.Wrap(520)
        root.Add(intro, 0, wx.ALL | wx.EXPAND, 10)

        grid = wx.FlexGridSizer(cols=2, gap=(6, 8))
        grid.AddGrowableCol(1, 1)
        grid.Add(wx.StaticText(self.dialog, label="&Key:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self._key = wx.TextCtrl(self.dialog, value=key)
        self._key.SetName("Your Podcast Index API key")
        self._key.SetHelpText(
            "Paste the API key Podcast Index gave you when you signed up at "
            "api.podcastindex.org/signup. Leave it empty and finding podcasts uses "
            "Apple Podcasts only."
        )
        grid.Add(self._key, 1, wx.EXPAND)
        grid.Add(wx.StaticText(self.dialog, label="S&ecret:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self._secret = wx.TextCtrl(self.dialog, value=secret, style=wx.TE_PASSWORD)
        self._secret.SetName("Your Podcast Index API secret. Press Alt+R to check its length.")
        self._secret.SetHelpText(
            "Paste the API secret that came with your key. It stays hidden, and "
            "it is kept in the Windows credential store, never in a settings "
            "file. Press Alt+R to hear how many characters it has."
        )
        grid.Add(self._secret, 1, wx.EXPAND)
        root.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        review_btn = wx.Button(self.dialog, label="&Review Secret Length")
        review_btn.SetName("Review secret length without revealing its value")
        review_btn.SetHelpText(
            "Says how many characters the secret has, without reading it out, so "
            "you can check a paste arrived whole."
        )
        clear_btn = wx.Button(self.dialog, label="&Forget These")
        clear_btn.SetHelpText(
            "Empties both boxes. Choose Save afterwards to remove the key and "
            "secret from this computer."
        )
        buttons.Add(review_btn, 0, wx.RIGHT, 6)
        buttons.Add(clear_btn, 0)
        buttons.AddStretchSpacer()
        save_btn = wx.Button(self.dialog, wx.ID_OK, "&Save")
        save_btn.SetHelpText(
            "Stores the key and secret securely and closes this window. They "
            "work in QUILL Cast and Quill Radio alike."
        )
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText("Closes this window without changing the stored credentials.")
        buttons.Add(save_btn, 0, wx.RIGHT, 6)
        buttons.Add(cancel_btn, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.dialog.SetSizer(root)
        self.dialog.Fit()

        review_btn.Bind(wx.EVT_BUTTON, lambda _e: self._review_length())
        clear_btn.Bind(wx.EVT_BUTTON, lambda _e: self._forget())
        self.dialog.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)

    def _review_length(self) -> None:
        value = self._secret.GetValue().strip()
        if not value:
            self._announce("No secret entered.")
            return
        unit = "character" if len(value) == 1 else "characters"
        self._announce(f"Secret length is {len(value)} {unit}.")

    def _forget(self) -> None:
        self._key.SetValue("")
        self._secret.SetValue("")
        self._announce("Cleared. Saving now removes them from this computer.")

    def _on_ok(self, event: Any) -> None:
        self._result = (self._key.GetValue().strip(), self._secret.GetValue().strip())
        event.Skip()

    def show(self) -> tuple[str, str] | None:
        from quill.ui.dialog_contract import show_modal_dialog

        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK,
            affirmative_label="Save",
            cancel_id=self._wx.ID_CANCEL,
            escape_id=self._wx.ID_CANCEL,
        )
        try:
            answer = show_modal_dialog(self.dialog, TITLE, announce=self._announce)
            return self._result if answer == self._wx.ID_OK else None
        finally:
            self.dialog.Destroy()


def open_directory_credentials(host: Any) -> None:
    """The command: edit the credentials, and store them where secrets go."""
    from quill.core.podcasts.podcast_index import (
        CREDENTIAL_KEY,
        CREDENTIAL_KEY_SECRET,
        stored_credentials,
    )

    announce = getattr(host, "_announce", None) or (lambda _m: None)
    try:
        key, secret = stored_credentials()
    except (RuntimeError, OSError):
        announce("The secure credential store is unavailable.")
        return
    edited = DirectoryCredentialsDialog(
        getattr(host, "frame", None) or host,
        key=key,
        secret=secret,
        announce_cb=announce,
    ).show()
    if edited is None:
        return
    new_key, new_secret = edited
    if edited == (key, secret):
        announce("Podcast Index credentials unchanged.")
        return
    if bool(new_key) != bool(new_secret):
        announce("Enter both the key and secret, or clear both. Credentials unchanged.")
        return
    try:
        from quill.platform.windows.credential_manager import (
            delete_generic_credential,
            save_generic_credential,
        )
    except ImportError:
        announce("This computer has no secure place to keep those credentials.")
        return
    try:
        for name, value in (
            (CREDENTIAL_KEY, new_key),
            (CREDENTIAL_KEY_SECRET, new_secret),
        ):
            if value:
                save_generic_credential(name, value)
            else:
                delete_generic_credential(name)
    except (RuntimeError, OSError):
        announce("Those credentials could not be saved. Check the secure credential store.")
        return
    announce(
        "Podcast Index credentials saved."
        if new_key and new_secret
        else "Podcast Index credentials removed. Finding podcasts uses iTunes."
    )
