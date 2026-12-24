"""Mark All as Played's confirmation, with a way to stop being asked.

Marking a show played can clear hundreds of unheard badges and, in Cast,
remove downloads according to the show's retention settings. Radio and Cast
share the listener's Don't ask me again preference.

The shared confirmation helper reads the preference before constructing a
dialog. Only an explicit confirmation can change that preference.
"""

from __future__ import annotations

from collections.abc import Callable

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog


def confirm_cast_played(
    parent: object,
    *,
    library: PodcastLibrary,
    show: PodcastShow,
    unplayed: list[PodcastEpisode],
    announce: Callable[[str], None],
    cancel_default: bool = False,
) -> bool:
    """Warn about the same retention rule both Cast commands apply."""
    from quill.core.podcasts.retention import wants_delete_after_play

    count = len(unplayed)
    what = "1 unplayed episode" if count == 1 else f"all {count} unplayed episodes"
    message = f"Mark {what} of {show.title} as played? The episodes stay in your library."
    downloads = sum(bool(episode.downloaded_path) for episode in unplayed)
    if downloads and wants_delete_after_play(library.effective_settings(show)):
        copies = "1 downloaded copy" if downloads == 1 else f"{downloads} downloaded copies"
        message += (
            f" Your settings tell Cast to delete {copies} when you mark these episodes played."
        )
        cancel_default = True
    return confirm_mark_all_played(
        parent, message=message, announce=announce, cancel_default=cancel_default
    )


def confirm_mark_all_played(
    parent: object, *, message: str, announce, cancel_default: bool = False
) -> bool:
    """The whole gate in one call: pref, question, remembered answer.

    True means proceed. Reads the shared ask-pref first (quiet in both apps
    once anyone checked the box), shows the dialog otherwise, and persists
    Don't ask me again only alongside a Yes. Both apps call this so the gate
    can never drift between them.
    """
    from quill.core.paths import app_data_dir
    from quill.core.podcasts import ask_prefs

    data_dir = app_data_dir()
    if not ask_prefs.ask_before_mark_all_played(data_dir):
        return True
    confirmed, dont_ask = MarkPlayedConfirmDialog(
        parent, message=message, announce_cb=announce, cancel_default=cancel_default
    ).show()
    if confirmed and dont_ask:
        ask_prefs.set_ask_before_mark_all_played(data_dir, False)
    return confirmed


class MarkPlayedConfirmDialog:
    """Returns ``(confirmed, dont_ask_again)``; Escape/Cancel is ``(False, False)``."""

    def __init__(
        self,
        parent: object,
        *,
        message: str,
        announce_cb: Callable[[str], None] | None = None,
        cancel_default: bool = False,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._cancel_default = cancel_default

        self.dialog = wx.Dialog(parent, title="Mark All as Played")
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self.dialog, label=message)
        intro.Wrap(380)
        root.Add(intro, 0, wx.EXPAND | wx.ALL, 10)

        self._dont_ask_check = wx.CheckBox(self.dialog, label="&Don't ask me again")
        self._dont_ask_check.SetName(
            "Don't ask me again -- future Mark All as Played runs without this question, "
            "in Quill Radio and Quill Cast alike"
        )
        self._dont_ask_check.SetHelpText(
            "Check this to stop being asked before Mark All as Played, in Quill "
            "Radio and QUILL Cast alike. It takes effect only if you choose Mark Played."
        )
        root.Add(self._dont_ask_check, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        mark_btn = wx.Button(self.dialog, wx.ID_OK, "Mark &Played")
        mark_btn.SetHelpText(
            "Marks every episode the message above describes as played, so they "
            "no longer count as unplayed."
        )
        self._cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        self._cancel_btn.SetHelpText("Closes this question and changes nothing.")
        if not cancel_default:
            mark_btn.SetDefault()
        buttons.Add(mark_btn, 0, wx.RIGHT, 6)
        buttons.Add(self._cancel_btn)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        self.dialog.SetSizerAndFit(root)

    def show(self) -> tuple[bool, bool]:
        wx = self._wx
        self.dialog.CentreOnParent()
        apply_modal_ids(self.dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        if self._cancel_default:
            self._cancel_btn.SetDefault()
            self._cancel_btn.SetFocus()
        try:
            answer = show_modal_dialog(self.dialog, "Mark All as Played", announce=self._announce)
            confirmed = answer == wx.ID_OK
            # The checkbox only counts alongside a Yes: cancelling with it
            # checked must not silently disable a confirmation that was, in
            # that same gesture, declined rather than answered.
            return (confirmed, confirmed and self._dont_ask_check.GetValue())
        finally:
            self.dialog.Destroy()
