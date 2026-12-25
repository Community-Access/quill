"""Closing QUILL Player: Exit or Minimize to Tray, with a persisted default.

QUILL Player's "When closing the window" setting (Preferences > General) has
the same three answers, in the same order and words, as Quill Radio's and
QUILL Cast's: Ask every time, Exit, Minimize to Tray. This is what Ask shows,
and only while something is playing -- with nothing to lose, Alt+F4 closes
straight away rather than asking whether it was meant.

**Its own dialog, not Cast's**, for the reason Cast's gives for not being
Radio's: the words are what the dialog is for, and they name the app.

**Exit is the default button**: Alt+F4 and the title bar's X are the "close
this window" gesture, so Enter gives the answer the gesture asked for.

Never shown from inside ``EVT_CLOSE`` -- ``AppShellFrame.handle_app_close``
vetoes and runs this deferred, because ShowModal from a close handler on wxMSW
can return without ever displaying (Quill Radio's "Alt+F4 does nothing while
playing").
"""

from __future__ import annotations

from collections.abc import Callable

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

__all__ = ["PlayerCloseConfirmDialog", "TITLE"]

TITLE = "Closing QUILL Player"


class PlayerCloseConfirmDialog:
    """Returns ``(action, dont_ask_again)`` where *action* is ``"exit"`` or
    ``"minimize"``, or ``None`` when the listener cancelled (the window stays
    open and nothing happens)."""

    def __init__(
        self,
        parent: object,
        *,
        announce_cb: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._result: tuple[str, bool] | None = None
        # Hold the IdRefs: int(wx.NewIdRef()) frees the id at once (Cast, 2026-09-25).
        self._id_refs = (wx.NewIdRef(), wx.NewIdRef())
        self._minimize_id, self._exit_id = (int(ref) for ref in self._id_refs)

        self.dialog = wx.Dialog(parent, title=TITLE)
        self.dialog.SetHelpText(
            "What closing the window should do while something is playing: exit, "
            "or keep playing with QUILL Player in the system tray."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self.dialog,
            label=(
                "Something is playing -- exiting now stops it. Your place is saved.\n\n"
                "Exit QUILL Player, or minimize it to the system tray and keep playing?"
            ),
        )
        intro.Wrap(360)
        root.Add(intro, 0, wx.EXPAND | wx.ALL, 10)

        self._dont_ask_check = wx.CheckBox(self.dialog, label="&Don't ask me again")
        self._dont_ask_check.SetHelpText(
            "Stops this question appearing and always does what you choose here. "
            "Preferences > General can set it back to Ask every time."
        )
        root.Add(self._dont_ask_check, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        exit_btn = wx.Button(self.dialog, self._exit_id, "E&xit")
        exit_btn.SetHelpText(
            "Quits QUILL Player. Your place is saved, so the book resumes where you left it."
        )
        minimize_btn = wx.Button(self.dialog, self._minimize_id, "&Minimize to Tray")
        minimize_btn.SetHelpText(
            "Keeps playing with the window tucked into the system tray; the tray "
            "icon brings it back."
        )
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText("Returns to QUILL Player with everything as it was.")
        buttons.Add(exit_btn, 0, wx.RIGHT, 6)
        buttons.Add(minimize_btn, 0, wx.RIGHT, 6)
        buttons.Add(cancel_btn)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        self.dialog.SetSizerAndFit(root)
        # Focus starts on Exit, the answer the gesture asked for, not on the check box.
        exit_btn.SetFocus()
        self.dialog._quill_keep_initial_focus = True
        self._exit_btn = exit_btn

        minimize_btn.Bind(wx.EVT_BUTTON, lambda _e: self._choose("minimize"))
        exit_btn.Bind(wx.EVT_BUTTON, lambda _e: self._choose("exit"))

    def _choose(self, action: str) -> None:
        self._result = (action, self._dont_ask_check.GetValue())
        self.dialog.EndModal(self._minimize_id if action == "minimize" else self._exit_id)

    def show(self) -> tuple[str, bool] | None:
        wx = self._wx
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._exit_id,
            affirmative_label="Exit",
            cancel_id=wx.ID_CANCEL,
            escape_id=wx.ID_CANCEL,
        )
        try:
            answer = show_modal_dialog(self.dialog, TITLE, announce=self._announce)
            return self._result if answer in (self._minimize_id, self._exit_id) else None
        finally:
            self.dialog.Destroy()
