"""Keyboard-first chain editing. Preview on the current item and commit only on Save."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import wx

from quill.core.media.player_effects import DEFAULTS, EFFECTS, PRESETS, Chain, Effect, preset_name
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size

_SCOPES = ("item", "folder", "playlist", "everything")


class PlayerEffectsDialog(wx.Dialog):
    def __init__(self, host: Any, path: str, scope: str, chain: Chain) -> None:
        super().__init__(
            host.frame, title="Player Effects", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._host, self._path, self.chain = host, path, chain
        self._preview: Any = None
        self.clear_override = False
        self._last_summary = ""
        self._presets = {**PRESETS, **host._sound_state.presets}
        self.saved: dict[str, Chain] = {}
        root = wx.BoxSizer(wx.VERTICAL)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(
            wx.StaticText(self, label="&Effect to add:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6
        )
        self._plugins = dict(getattr(host, "_plugin_labels", {}))
        self._effect = wx.ComboBox(
            self,
            choices=[info[0] for info in EFFECTS.values()]
            + [name + " (plugin)" for name in self._plugins.values()],
            style=wx.CB_READONLY,
        )
        set_accessible_name(self._effect, "Effect to add")
        self._effect.SetHelpText(
            "Use the arrows to choose an effect. Alt+A adds it to the end of the list."
        )
        self._effect.SetSelection(0)
        row.Add(self._effect, 1, wx.RIGHT, 6)
        add = wx.Button(self, label="&Add")
        add.SetHelpText(
            "Append this effect. Each effect can appear once. Use Settings to adjust it."
        )
        add.Bind(wx.EVT_BUTTON, self._add)
        row.Add(add)
        root.Add(row, 0, wx.ALL | wx.EXPAND, 8)
        root.Add(wx.StaticText(self, label="Effects in &order:"), 0, wx.LEFT, 8)
        self._list = wx.ListBox(self)
        set_accessible_name(self._list, "Effects in order")
        self._list.SetHelpText(
            "The sound passes through the list from top to bottom. Up and Down read the rows. "
            "Enter opens Settings. Delete removes an effect. Alt+U and Alt+D move it."
        )
        self._list.SetMinSize(dip_size(self, 490, 135))
        self._list.Bind(wx.EVT_KEY_DOWN, self._key)
        apply_listbox_activation(self._list, self._settings)
        root.Add(self._list, 1, wx.ALL | wx.EXPAND, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._up = wx.Button(self, label="Move &Up")
        self._up.SetHelpText("Apply this effect one place earlier. Focus follows the row.")
        self._up.Bind(wx.EVT_BUTTON, lambda _e: self._move(-1))
        self._down = wx.Button(self, label="Move &Down")
        self._down.SetHelpText("Apply this effect one place later. Focus follows the row.")
        self._down.Bind(wx.EVT_BUTTON, lambda _e: self._move(1))
        self._remove = wx.Button(self, label="&Remove")
        self._remove.SetHelpText(
            "Take this effect out of the list. Remove every effect to turn effects off at this "
            "scope."
        )
        self._remove.Bind(wx.EVT_BUTTON, self._delete)
        self._options = wx.Button(self, label="Se&ttings...")
        self._options.SetHelpText(
            "Choose the selected effect's setting. For custom EQ bands use the Audio tab "
            "before opening this window."
        )
        self._options.Bind(wx.EVT_BUTTON, self._settings)
        for button in (self._up, self._down, self._remove, self._options):
            buttons.Add(button, 0, wx.RIGHT, 6)
        root.Add(buttons, 0, wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label="&Preset:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._preset = wx.ComboBox(self, choices=["Custom", *self._presets], style=wx.CB_READONLY)
        set_accessible_name(self._preset, "Preset")
        self._preset.SetHelpText(
            "Choose a named list of effects. Custom means your own mix. Escape restores your "
            "previous sound."
        )
        self._preset.Bind(wx.EVT_COMBOBOX, self._use_preset)
        row.Add(self._preset, 1, wx.RIGHT, 6)
        save_as = wx.Button(self, label="Sa&ve Preset As...")
        save_as.SetHelpText(
            "Give these effects a new name. Save keeps the new preset. Escape discards it."
        )
        save_as.Bind(wx.EVT_BUTTON, self._save_as)
        row.Add(save_as)
        root.Add(row, 0, wx.EXPAND | wx.ALL, 8)
        self._scope = GroupedRadioBox(
            self,
            label="On &for",
            choices=["This item", "This folder", "This playlist", "Everything"],
            majorDimension=2,
            style=wx.RA_SPECIFY_COLS,
        )
        set_accessible_name(self._scope, "On for")
        self._scope.SetSelection(_SCOPES.index(scope))
        self._scope.SetHelpText(
            "Choose where Save applies this list. Player checks the item, then playlist, "
            "folder and everything. Folder needs a local file."
        )
        root.Add(self._scope, 0, wx.EXPAND | wx.ALL, 8)
        inherit = wx.Button(self, label="Use &Wider Setting")
        inherit.SetHelpText(
            "Remove this override and save. The next wider setting takes over. For Everything "
            "this returns to the session sound."
        )
        inherit.Bind(wx.EVT_BUTTON, self._inherit)
        root.Add(inherit, 0, wx.LEFT | wx.RIGHT, 8)
        root.Add(self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="Save", cancel_id=wx.ID_CANCEL
        )
        self.Bind(wx.EVT_BUTTON, self._accept, id=wx.ID_OK)
        self._refresh(0, preview=False)

    @property
    def scope(self) -> str:
        return _SCOPES[self._scope.GetSelection()]

    def _refresh(self, index: int, *, preview: bool = True) -> None:
        labels = []
        for i, effect in enumerate(self.chain.rows, 1):
            label = (
                effect.label
                if effect.key in EFFECTS
                else effect.title(getattr(self, "_plugins", {}))
            )
            labels.append(f"{i}. {label}")
        self._list.Set(labels or ["No effects. Choose an effect and press Add."])
        self._list.SetSelection(max(0, min(index, len(labels) - 1)))
        self._preset.SetSelection(0)
        if self.chain.name in self._presets:
            self._preset.SetStringSelection(self.chain.name)
        for button in (self._up, self._down, self._remove, self._options):
            button.Enable(bool(labels))
        (self._list if labels else self._effect).SetFocus()
        if preview:
            self.stop_preview()
            self._preview = wx.CallLater(220, self._audition)

    def stop_preview(self) -> None:
        if self._preview is not None:
            self._preview.Stop()
            self._preview = None

    def _audition(self) -> None:
        self._preview = None
        host = self._host
        if self._path and host._sound_path() == self._path and host._player.has_media():
            if not host._apply_chain(self.chain, host._pitch):
                host._apply_chain(host._live_chain, host._pitch)
                host._announce("Could not preview these effects. Check the settings.")
                return
        bypassed = [
            row.title(getattr(self, "_plugins", {}))
            for row in self.chain.rows
            if row.key not in EFFECTS and row.key not in getattr(host, "_plugin_filters", {})
        ]
        summary = f"Effects: {len(self.chain.rows) - len(bypassed)} on."
        if bypassed:
            summary += " Skipped " + ", ".join(bypassed) + "."
        if self._last_summary != summary:
            host._announce(summary)
            self._last_summary = summary

    def _key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_DELETE:
            self._delete(event)
        else:
            event.Skip()

    def _add(self, _event: Any) -> None:
        available = (*EFFECTS, *getattr(self, "_plugins", {}))
        selected = self._effect.GetSelection()
        if not 0 <= selected < len(available):
            return
        key = available[selected]
        try:
            self.chain = Chain((*self.chain.rows, Effect(key, DEFAULTS.get(key, 0))))
        except ValueError as error:
            self._host._announce(str(error))
            return
        self._refresh(len(self.chain.rows) - 1)

    def _move(self, delta: int) -> None:
        index = self._list.GetSelection()
        changed = self.chain.move(index, delta)
        if changed is self.chain:
            self._host._announce("Already first." if delta < 0 else "Already last.")
            return
        self.chain = changed
        self._refresh(index + delta)

    def _delete(self, _event: Any) -> None:
        index = self._list.GetSelection()
        if 0 <= index < len(self.chain.rows):
            self.chain = self.chain.set(self.chain.rows[index].key, None)
            self._refresh(index)

    def _settings(self, _event: Any) -> None:
        index = self._list.GetSelection()
        if not 0 <= index < len(self.chain.rows):
            return
        current = self.chain.rows[index]
        if current.key not in EFFECTS:
            self._host._plugin_settings(current.key, self)
            return
        title = "Effect Settings"
        with wx.SingleChoiceDialog(
            self, EFFECTS[current.key][0], title, list(current.options)
        ) as dialog:
            dialog.SetHelpText(
                "Use the arrows to pick a setting. Enter applies it. Escape keeps the current "
                "value."
            )
            dialog.SetSelection(current.choice)
            if self._host._show_modal_dialog(dialog, title) != wx.ID_OK:
                return
            self.chain = self.chain.set(current.key, Effect(current.key, dialog.GetSelection()))
        self._refresh(index)

    def _use_preset(self, _event: Any) -> None:
        chosen = self._presets.get(self._preset.GetStringSelection())
        if chosen is not None:
            self.chain = chosen
            self._refresh(0)

    def _save_as(self, _event: Any) -> None:
        title = "Save Effect Preset"
        with wx.TextEntryDialog(self, "New preset &name:", title) as dialog:
            dialog.SetHelpText(
                "Give these effects a new name of up to 64 characters. Escape cancels."
            )
            if self._host._show_modal_dialog(dialog, title) != wx.ID_OK:
                return
            try:
                name = preset_name(dialog.GetValue())
            except ValueError as error:
                self._host._announce(str(error))
                return
        if name.casefold() in {n.casefold() for n in ("Custom", *self._presets)}:
            self._host._announce("That name is taken. Choose a new preset name.")
            return
        self.chain = replace(self.chain, name=name)
        self._presets[name] = self.saved[name] = self.chain
        self._preset.Append(name)
        self._preset.SetStringSelection(name)
        self._host._announce("Preset named. Choose Save to keep it.")

    def _inherit(self, event: Any) -> None:
        self._accept(event, clear=True)

    def _accept(self, _event: Any, *, clear: bool = False) -> None:
        error = self._host._effect_scope_error(self._path, self.scope)
        if error:
            self._host._announce(error)
            self._scope.SetFocus()
            return
        self.stop_preview()
        if clear:
            self.clear_override = True
        self.EndModal(wx.ID_OK)
