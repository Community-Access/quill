"""Verbosity Safe Mode / reset dialog (verbosity §29).

A one-stop escape hatch: temporarily disable custom verbosity, reset the selected
verb or chord, or restore built-in defaults (the user is offered an export first
if they want a backup). Backed by the pure :mod:`quill.core.verbosity.safe_mode`
helpers; the actual export is delegated to a callback. A11Y-4 hardened.

The dialog only *chooses*. It does not say an action happened, because it does
not perform one: the caller reads :attr:`VerbositySafeModeDialog.action`, does
the work and announces what actually changed (#4702 C102). The one exception is
Export, which runs here through ``export_cb`` and speaks that callback's own
outcome sentence -- and says nothing when the user cancelled the file picker.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_message_box

__all__ = ["VerbositySafeModeDialog"]

# Action ids the dialog returns to the caller via :attr:`action`.
ACTION_DISABLE_CUSTOM = "disable_custom"
ACTION_ENABLE_CUSTOM = "enable_custom"
ACTION_RESET_VERB = "reset_verb"
ACTION_RESET_CHORD = "reset_chord"
ACTION_RESTORE_BUILTIN = "restore_builtin"
ACTION_EXPORT = "export"


class VerbositySafeModeDialog:
    """Offer scoped, non-destructive verbosity resets."""

    def __init__(
        self,
        parent: object,
        *,
        announce_cb: Callable[[str], None] | None = None,
        export_cb: Callable[[], str | None] | None = None,
        custom_disabled: bool = False,
    ) -> None:
        self._announce = announce_cb or (lambda _m: None)
        self._export = export_cb
        self._action: str | None = None
        self._custom_disabled = custom_disabled

        self.dialog = wx.Dialog(parent, title="Verbosity Safe Mode", style=wx.DEFAULT_DIALOG_STYLE)
        root = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(
            self.dialog,
            label=(
                "Safe Mode falls back to built-in verbosity. Disabling keeps your\n"
                "customizations; the resets remove them. Export first if you want a backup."
            ),
        )
        root.Add(intro, 0, wx.ALL, 10)

        self._export_btn = wx.Button(self.dialog, label="&Export current settings first...")
        if export_cb is None:
            # No way to export from this caller: unavailable, not pretended.
            self._export_btn.Disable()
        # One button, labelled for what pressing it will do now. A fixed
        # "Disable" on a session that is already disabled offered no way back.
        self._disable_btn = wx.Button(
            self.dialog,
            label=(
                "Turn custom verbosity back &on"
                if custom_disabled
                else "&Disable custom verbosity temporarily"
            ),
        )
        self._reset_verb_btn = wx.Button(self.dialog, label="Reset selected &verb")
        self._reset_chord_btn = wx.Button(self.dialog, label="Reset selected &chord")
        self._restore_btn = wx.Button(self.dialog, label="&Restore built-in defaults")
        for b in (
            self._export_btn,
            self._disable_btn,
            self._reset_verb_btn,
            self._reset_chord_btn,
            self._restore_btn,
        ):
            root.Add(b, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        close_btn = wx.Button(self.dialog, id=wx.ID_CLOSE, label="Close")
        btns.AddStretchSpacer()
        btns.Add(close_btn)
        root.Add(btns, 0, wx.EXPAND | wx.ALL, 10)

        self.dialog.SetSizer(root)
        self.dialog.Fit()
        apply_modal_ids(self.dialog)

        self._export_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_export())
        self._disable_btn.Bind(
            wx.EVT_BUTTON,
            lambda _e: self._finish(
                ACTION_ENABLE_CUSTOM if self._custom_disabled else ACTION_DISABLE_CUSTOM
            ),
        )
        self._reset_verb_btn.Bind(wx.EVT_BUTTON, lambda _e: self._finish(ACTION_RESET_VERB))
        self._reset_chord_btn.Bind(wx.EVT_BUTTON, lambda _e: self._finish(ACTION_RESET_CHORD))
        self._restore_btn.Bind(wx.EVT_BUTTON, lambda _e: self._confirm_restore())
        close_btn.Bind(wx.EVT_BUTTON, lambda _e: self.dialog.EndModal(wx.ID_CLOSE))
        self.dialog.Bind(wx.EVT_CLOSE, lambda _e: self.dialog.EndModal(wx.ID_CLOSE))

    def _on_export(self) -> None:
        if self._export is None:
            return
        message = self._export()
        if not message:
            # The file picker was cancelled: nothing happened, nothing is said.
            return
        self._action = ACTION_EXPORT
        self._announce(message)

    def _confirm_restore(self) -> None:
        confirm = show_message_box(
            "Restore built-in verbosity defaults? This removes every custom announcement, "
            "per-chord wording, field order and saved template. Export first if you want "
            "a backup.",
            "Restore defaults",
            wx.YES_NO | wx.ICON_QUESTION | wx.NO_DEFAULT,
            self.dialog,
        )
        if confirm in (wx.YES, wx.ID_YES):
            self._finish(ACTION_RESTORE_BUILTIN)

    def _finish(self, action: str) -> None:
        self._action = action
        self.dialog.EndModal(wx.ID_OK)

    @property
    def action(self) -> str | None:
        """The reset action the user chose, or ``None`` if they just closed."""
        return self._action

    def show(self) -> int:
        result = self.dialog.ShowModal()
        self.dialog.Destroy()
        return result

    def close(self) -> None:
        self.dialog.EndModal(wx.ID_CLOSE)
