"""Native, transactional editor for safe local voice command aliases and review corrections."""

from __future__ import annotations

from collections.abc import Callable, Collection

import wx

from quill.core.ai.agent_voice_aliases import (
    SAFE_ALIAS_COMMANDS,
    add_alias,
    read_voice_aliases,
    write_voice_aliases,
)
from quill.core.ai.voice_commands import VoiceCommand
from quill.core.transcription_settings import EditorDictationSettings
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.read_only_text import size_window_for_reading


class AgentVoiceAliasDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        aliases: dict[str, VoiceCommand],
        corrections: bool,
        *,
        announce: Callable[[str], None],
        supported: Collection[VoiceCommand] = tuple(SAFE_ALIAS_COMMANDS),
    ) -> None:
        super().__init__(
            parent, title="My Voice Commands", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.aliases = dict(aliases)
        self._announce = announce
        self._keys: list[str] = []
        self._commands = tuple(command for command in SAFE_ALIAS_COMMANDS if command in supported)
        self.SetHelpText(
            "Customize exact phrasing for safe local commands. No phrase grants or sends anything."
        )
        pad = dip(self, 5)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="Your added voice phrases"), 0, wx.ALL, pad)
        self.rows = wx.ListBox(self, style=wx.LB_SINGLE, size=dip_size(self, 460, 140))
        set_accessible_name(self.rows, "Added local voice phrases")
        self.rows.SetHelpText(
            "Arrow through your assigned aliases. Remove deletes only that alias."
        )
        root.Add(self.rows, 1, wx.ALL | wx.EXPAND, pad)
        root.Add(wx.StaticText(self, label="Spoken &phrase"), 0, wx.ALL, pad)
        self.phrase = wx.TextCtrl(self)
        set_accessible_name(self.phrase, "Spoken phrase")
        self.phrase.SetHelpText("Enter a new whole-utterance phrase, up to 120 characters.")
        root.Add(self.phrase, 0, wx.ALL | wx.EXPAND, pad)
        root.Add(wx.StaticText(self, label="Local command &action"), 0, wx.ALL, pad)
        self.action = wx.Choice(self, choices=[SAFE_ALIAS_COMMANDS[c] for c in self._commands])
        if self._commands:
            self.action.SetSelection(0)
        set_accessible_name(self.action, "Safe local command action")
        self.action.SetHelpText(
            "Select an implemented safe local command. "
            "Fixed approval and send phrases cannot be changed."
        )
        root.Add(self.action, 0, wx.ALL | wx.EXPAND, pad)
        row = wx.BoxSizer(wx.HORIZONTAL)
        add = wx.Button(self, label="A&dd alias")
        add.SetHelpText(
            "Validate and add this exact phrase to the list, not the saved settings yet."
        )
        self.remove = wx.Button(self, label="&Remove alias")
        self.remove.SetHelpText("Remove the selected custom phrase only.")
        for button in (add, self.remove):
            row.Add(button, 0, wx.ALL, pad)
        root.Add(row, 0, wx.EXPAND)
        self.status = wx.StaticText(self, label="No changes saved yet.")
        root.Add(self.status, 0, wx.ALL, pad)
        self.corrections = wx.CheckBox(
            self, label="Enable spoken &corrections to the previous review"
        )
        self.corrections.SetValue(corrections)
        self.corrections.SetHelpText(
            "In manual voice command mode, change quoted words if uniquely present; "
            "scratch that discards this review; read it back reads the review. "
            "The actual composer remains unchanged until Append is pressed."
        )
        root.Add(self.corrections, 0, wx.ALL | wx.EXPAND, pad)
        ok = wx.Button(self, wx.ID_OK, "Save local commands")
        ok.SetHelpText("Save these aliases and review correction setting. Recording stays off.")
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Leave previous saved preferences unchanged.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, pad)
        self.SetSizerAndFit(root)
        size_window_for_reading(self)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Save local commands",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        cancel.SetDefault()
        add.Bind(wx.EVT_BUTTON, lambda _: self._add())
        self.remove.Bind(wx.EVT_BUTTON, lambda _: self._remove())
        self.rows.Bind(wx.EVT_LISTBOX, lambda _: self.remove.Enable(self.rows.GetSelection() >= 0))
        self._quill_owns_f1 = True
        self.Bind(wx.EVT_CHAR_HOOK, self._help)
        self._refresh()
        self.phrase.SetFocus()

    def _help(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() != wx.WXK_F1 or event.HasAnyModifiers():
            event.Skip()
            return
        focus = wx.Window.FindFocus()
        self._announce(
            (focus.GetHelpText() if focus and self.IsDescendant(focus) else "")
            or self.GetHelpText()
        )

    def _refresh(self) -> None:
        self._keys = sorted(self.aliases)
        self.rows.Set([
            f"{key}: {SAFE_ALIAS_COMMANDS[self.aliases[key]]}"
            + (" (not available in this window)" if self.aliases[key] not in self._commands else "")
            for key in self._keys
        ])
        self.remove.Enable(False)

    def _tell(self, text: str) -> None:
        self.status.SetLabel(text)
        self._announce(text)

    def _add(self) -> None:
        index = self.action.GetSelection()
        if not 0 <= index < len(self._commands):
            return
        try:
            self.aliases = add_alias(self.aliases, self.phrase.GetValue(), self._commands[index])
        except ValueError as error:
            self._tell(str(error))
            return
        self.phrase.ChangeValue("")
        self._refresh()
        self._tell("Alias added to the unsaved list.")

    def _remove(self) -> None:
        index = self.rows.GetSelection()
        if 0 <= index < len(self._keys):
            del self.aliases[self._keys[index]]
            self._refresh()
            self._tell("Alias removed from the unsaved list.")


def edit_voice_commands(
    parent: wx.Window,
    settings: EditorDictationSettings,
    *,
    save: Callable[[], None],
    announce: Callable[[str], None],
    supported: Collection[VoiceCommand] = tuple(SAFE_ALIAS_COMMANDS),
) -> bool:
    previous = (settings.agent_voice_aliases, settings.agent_voice_review_corrections)
    dialog = AgentVoiceAliasDialog(
        parent, read_voice_aliases(previous[0]), previous[1], announce=announce, supported=supported
    )
    try:
        if show_modal_dialog(dialog, "My Voice Commands") != wx.ID_OK:
            return False
        if previous != (settings.agent_voice_aliases, settings.agent_voice_review_corrections):
            announce("Voice command preferences changed elsewhere. Reopen the editor.")
            return False
        settings.agent_voice_aliases = write_voice_aliases(dialog.aliases)
        settings.agent_voice_review_corrections = dialog.corrections.GetValue()
        try:
            save()
        except Exception:  # noqa: BLE001
            settings.agent_voice_aliases, settings.agent_voice_review_corrections = previous
            announce("Voice commands could not be saved. Previous preferences kept.")
            return False
        announce("Local voice command preferences saved. No microphone started.")
        return True
    finally:
        dialog.Destroy()
