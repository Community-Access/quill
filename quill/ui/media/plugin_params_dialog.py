"""A plugin's settings, in the plugin's own words (``winamp.md`` 5.4).

Player never needs a plugin's own window, which screen readers mostly cannot
read. Every VST3 plugin publishes its parameters, and this window builds one
control for each from :class:`~quill.core.media.plugin_host.params.ParameterEditorModel`:

* a **slider** for a continuous setting, whose spoken value is the plugin's own
  text ("-6.0 dB", "80%"), not a number from 0 to 1000;
* a **check box** for an on-or-off setting;
* a **choice list** of the plugin's own words for a setting with a few values.

Each control is named with the plugin's parameter name and carries generated
F1 help ("Band 1 Frequency: 10 Hz to 40000 Hz, now 80 Hz."), set inline where
the control is made. Generated controls take **no access key** (GATE-14): the
names come from the plugin, so collisions cannot be prevented; Tab and
Ctrl+Tab still arrive. The Filter field narrows a long list ("band 2"), and
Show hidden settings reveals the ones a listener rarely wants.

Changes are heard at once. OK keeps them; Escape (Cancel) puts back every
value from when the window opened. Nothing is announced when a value moves:
the reader already says the control's new value (GATE-13).

Presets are Player's own: the values plus the plugin's state, saved as JSON
(:mod:`quill.core.media.plugin_host.presets`).
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from typing import Any

import wx

from quill.core.media.plugin_host.errors import PluginHostError, PluginPresetError, plain
from quill.core.media.plugin_host.params import ParameterEditorModel, ParameterInfo, ParameterKind
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["PluginParamsDialog", "plain_label"]

_SLIDER_MAX = 1000


def plain_label(name: str) -> str:
    """A plugin's name as a label with no access key: every ``&`` is literal."""
    return name.replace("&", "&&")


def _slider_accessible(window: wx.Window, name: str, value: Callable[[], str]) -> Any:
    """An accessible whose name is the parameter's and whose value is the plugin's text."""
    try:
        ok = wx.ACC_OK
        base: Any = wx.Accessible
    except AttributeError:  # no accessibility in this wx build
        return None

    class _Accessible(base):  # type: ignore[misc, valid-type]
        def GetName(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            return ok, name

        def GetValue(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx API
            return ok, value()

    return _Accessible(window)


class PluginParamsDialog(wx.Dialog):
    """One plugin's parameters, a control each."""

    def __init__(
        self,
        parent: wx.Window | None,
        model: ParameterEditorModel,
        source: Any,
        *,
        announce: Callable[[str], None],
        show_modal: Callable[[wx.Dialog, str], int],
    ) -> None:
        super().__init__(
            parent,
            title=f"{model.plugin_name} Settings",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._model = model
        self._source = source
        self._announce = announce
        self._show_modal = show_modal
        self._controls: list[wx.Window] = []
        self._said_error = False
        self.SetMinSize(dip_size(self, 560, 480))
        self.SetHelpText(model.surface_help)

        root = wx.BoxSizer(wx.VERTICAL)
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(wx.StaticText(self, label="&Filter:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._filter = wx.TextCtrl(self)
        self._filter.SetHelpText(
            "Type part of a setting's name to show only the settings that match, such as "
            "band 2. Clear it to show them all."
        )
        self._filter.Bind(wx.EVT_TEXT, lambda _e: self._rebuild())
        top.Add(self._filter, 1)
        root.Add(top, 0, wx.EXPAND | wx.ALL, 10)
        self._hidden = wx.CheckBox(self, label="Show &hidden settings")
        self._hidden.SetHelpText(
            "Also show settings the plugin marks as not for automation, or that have no "
            "real name. Most listeners never need them."
        )
        self._hidden.Bind(wx.EVT_CHECKBOX, self._on_hidden)
        root.Add(self._hidden, 0, wx.LEFT | wx.RIGHT, 10)

        self._panel = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self._panel.SetScrollRate(0, 20)
        self._panel.SetHelpText(model.surface_help)
        root.Add(self._panel, 1, wx.EXPAND | wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        presets = wx.Button(self, label="&Presets...")
        presets.SetHelpText(
            "Save these settings under a name, or load or delete one you saved. Presets "
            "are kept for this plugin."
        )
        presets.Bind(wx.EVT_BUTTON, lambda _e: self._presets())
        ok = wx.Button(self, wx.ID_OK, label="OK")
        ok.SetHelpText("Keep these settings and close.")
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Put back every setting from when this opened, and close.")
        buttons.Add(presets, 0)
        buttons.AddStretchSpacer(1)
        buttons.Add(ok, 0, wx.RIGHT, 6)
        buttons.Add(cancel, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.SetSizer(root)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, cancel, modeless=False)
        self._rebuild()
        self.Layout()
        self._filter.SetFocus()

    # -- the generated controls ------------------------------------------------

    def _rebuild(self) -> None:
        self._panel.DestroyChildren()
        self._controls = []
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=10)
        grid.AddGrowableCol(1, 1)
        rows = self._model.parameters(self._filter.GetValue())
        if not rows:
            note = wx.StaticText(self._panel, label="No settings match.")
            grid.Add(note, 0)
            grid.Add((1, 1))
        for info in rows:
            self._add_control(grid, info)
        self._panel.SetSizer(grid)
        self._panel.FitInside()
        self._panel.Layout()

    def _add_control(self, grid: wx.FlexGridSizer, info: ParameterInfo) -> None:
        panel = self._panel
        kind = info.kind
        if kind is ParameterKind.SWITCH:
            grid.Add((1, 1))
            box = wx.CheckBox(panel, label=plain_label(info.name))
            box.SetValue(info.normalized >= 0.5)
            box.SetHelpText(info.help_text)
            box.Bind(
                wx.EVT_CHECKBOX, lambda e, k=info.key: self._set(k, 1.0 if e.IsChecked() else 0.0)
            )
            grid.Add(box, 0)
            self._controls.append(box)
            return
        if kind is ParameterKind.CHOICE:
            words = list(info.choices) or [f"Choice {n + 1}" for n in range(info.steps)]
            label = wx.StaticText(panel, label=plain_label(info.name) + ":")
            grid.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
            choice = wx.Choice(panel, choices=words)
            last = max(1, info.steps - 1)
            choice.SetSelection(min(len(words) - 1, round(info.normalized * last)))
            set_spoken_name(choice, info.name)
            choice.SetHelpText(info.help_text)
            choice.Bind(wx.EVT_CHOICE, lambda e, k=info.key: self._choose(k, e.GetSelection()))
            grid.Add(choice, 1, wx.EXPAND)
            self._controls.append(choice)
            return
        label = wx.StaticText(panel, label=plain_label(info.name) + ":")
        grid.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
        slider = wx.Slider(
            panel, minValue=0, maxValue=_SLIDER_MAX, value=round(info.normalized * _SLIDER_MAX)
        )
        from quill.ui.slider_keys import bind_up_means_more

        slider.SetLineSize(_SLIDER_MAX // 100)
        slider.SetPageSize(_SLIDER_MAX // 10)
        slider.SetHelpText(info.help_text)
        bind_up_means_more(slider, home_is_lowest=True)
        accessible = _slider_accessible(slider, info.name, lambda k=info.key: self._words(k))
        if accessible is not None:
            slider.SetAccessible(accessible)
        slider.Bind(wx.EVT_SLIDER, lambda e, k=info.key: self._set(k, e.GetInt() / _SLIDER_MAX))
        grid.Add(slider, 1, wx.EXPAND)
        self._controls.append(slider)

    def _words(self, key: str) -> str:
        try:
            return self._model.get(key).value_words
        except KeyError:
            return ""

    def _set(self, key: str, value: float) -> None:
        try:
            info = self._model.set_normalized(key, value)
        except PluginHostError as error:
            self._say_error(error)
            return
        self._update_help(key, info)

    def _choose(self, key: str, index: int) -> None:
        try:
            info = self._model.choose(key, index)
        except PluginHostError as error:
            self._say_error(error)
            return
        self._update_help(key, info)

    def _update_help(self, key: str, info: ParameterInfo) -> None:
        for control in self._controls:
            if control.GetHelpText().startswith(f"{info.name}:"):
                control.SetHelpText(info.help_text)

    def _say_error(self, error: Exception) -> None:
        if not self._said_error:  # once: the reader must not hear it on every arrow
            self._said_error = True
            self._announce(f"The plugin did not take the change: {plain(error)}")

    def _on_hidden(self, event: wx.CommandEvent) -> None:
        self._model.show_hidden = event.IsChecked()
        self._rebuild()

    def _on_char_hook(self, event: wx.KeyEvent) -> None:
        """Ctrl+Tab and Ctrl+Shift+Tab: the next or previous setting, from anywhere."""
        if event.GetKeyCode() == wx.WXK_TAB and event.ControlDown() and self._controls:
            focus = wx.Window.FindFocus()
            index = self._controls.index(focus) if focus in self._controls else -1
            step = -1 if event.ShiftDown() else 1
            target = self._controls[(index + step) % len(self._controls)]
            target.SetFocus()
            self._panel.ScrollChildIntoView(target)
            return
        event.Skip()

    # -- presets --------------------------------------------------------------

    def state_b64(self) -> str:
        """The plugin's state now, for the chain to keep ("" when it has none)."""
        getter = getattr(self._source, "get_state", None)
        if not callable(getter):
            return ""
        try:
            return base64.b64encode(getter()).decode("ascii")
        except (PluginHostError, ValueError):
            return ""

    def _presets(self) -> None:
        from quill.core.media.plugin_host.library import preset_root
        from quill.core.media.plugin_host.presets import list_presets

        root = preset_root()
        name = self._model.plugin_name
        presets = list_presets(root, name)
        rows: list[tuple[str, str, Any]] = [("Save these settings as a preset...", "save", None)]
        rows += [(f"Load {p.name}", "load", p) for p in presets]
        rows += [(f"Delete {p.name}...", "delete", p) for p in presets]
        with wx.SingleChoiceDialog(
            self,
            f"Your presets for {name}: its settings under your own names.",
            "Plugin Presets",
            [label for label, _what, _preset in rows],
        ) as dialog:
            dialog.SetHelpText("Save the settings as they are now, or load or delete a preset.")
            if self._show(dialog, "Plugin Presets") != wx.ID_OK:
                return
            _label, what, preset = rows[max(0, dialog.GetSelection())]
        if what == "save":
            self._save_preset(root)
        elif what == "load":
            self._load_preset(preset)
        else:
            self._delete_preset(root, preset)

    def _show(self, dialog: wx.Dialog, title: str) -> int:
        return int(self._show_modal(dialog, title))  # the host's _show_modal_dialog

    def _save_preset(self, root: Any) -> None:
        from quill.core.media.plugin_host.presets import PluginPreset, save_preset

        with wx.TextEntryDialog(self, "Name for this preset:", "Save Plugin Preset") as dialog:
            if self._show(dialog, "Save Plugin Preset") != wx.ID_OK:
                return
            name = dialog.GetValue().strip()
        if not name:
            self._announce("A preset needs a name. Nothing was saved.")
            return
        state = self.state_b64()
        preset = PluginPreset(
            name=name,
            plugin_name=self._model.plugin_name,
            values=self._model.snapshot(),
            state=base64.b64decode(state) if state else None,
        )
        try:
            save_preset(root, preset)
        except (PluginPresetError, OSError) as error:
            self._announce(f"{name} was not saved. {plain(error)}")
            return
        self._announce(f"{name} saved.")

    def _load_preset(self, preset: Any) -> None:
        try:
            if preset.state is not None and callable(getattr(self._source, "restore_state", None)):
                self._model.refresh(self._source.restore_state(preset.state))
            skipped = self._model.apply_values(preset.values)
        except PluginHostError as error:
            self._announce(f"{preset.name} could not be loaded. {plain(error)}")
            return
        self._rebuild()
        extra = (
            f" {len(skipped)} settings this version does not have were skipped." if skipped else ""
        )
        self._announce(f"{preset.name} loaded.{extra}")

    def _delete_preset(self, root: Any, preset: Any) -> None:
        from quill.core.media.plugin_host.presets import plugin_folder, preset_filename

        with wx.MessageDialog(
            self,
            f"Delete the preset {preset.name}? This cannot be undone.",
            "Delete Plugin Preset",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        ) as dialog:
            if self._show(dialog, "Delete Plugin Preset") != wx.ID_YES:
                return
        path = plugin_folder(root, preset.plugin_name) / preset_filename(preset.name)
        try:
            path.unlink()
        except OSError as error:
            self._announce(f"{preset.name} was not deleted. {plain(error)}")
            return
        self._announce(f"{preset.name} deleted.")
