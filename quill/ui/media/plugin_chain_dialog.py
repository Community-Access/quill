"""QUILL Player's Plugin Chain window (Sound > Plugins > Plugin Chain, Ctrl+Alt+G).

The plugins sound in the order they are listed, after Player's own effects and
before the limiter. A plain list -- no checkboxes in it (the family's rule for
wx lists) -- with buttons beside it: Add, Remove, Move Up, Move Down, Bypass
(its state is in the row's own words, "TDR Nova, bypassed") and Settings, the
plugin's parameters in words. Below them: Use plugins, and the ways to get a
plugin -- Get Plugins, Add a Plugin I Downloaded, Add a Plugin Folder.

The controls are built by :class:`ChainControls`, which Preferences > Plugins
uses too (over a host that keeps its changes only on OK), so there is one
implementation of the chain's window, not two. In this window every change
takes effect at once and is kept. The window says only what the
screen reader cannot see (GATE-13): a row that moved is focused and read by the
reader itself, so nothing is announced for it.

A button with nothing to act on is dimmed: Remove, Bypass and Settings with no
plugin chosen (or none in the chain), Move Up on the first row and Move Down on
the last. The reader says "unavailable" itself. When the focused button is the
one dimmed -- Move Up reaching the top -- focus moves to the list first, so it
never lands nowhere (:func:`enable_keeping_focus`).

The host (the Player's :class:`~quill.apps.player_plugins.PlayerPluginsMixin`)
does the work; this window only asks for it.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import wx

from quill.core.media.plugin_host.errors import PluginBundleError, PluginInstallError, plain
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["ChainControls", "PluginChainDialog", "enable_keeping_focus"]

_HELP = (
    "Your plugins, in the order they sound: after Player's own effects and before "
    "the limiter. Up and Down Arrow choose one; the buttons change it. A bypassed "
    "plugin stays in the chain but is not heard."
)
_EMPTY_ROW = "No plugins yet: Get Plugins finds some, and Add puts one here."


def enable_keeping_focus(states: Sequence[tuple[wx.Window, bool]], home: wx.Window) -> None:
    """Enable or dim each control in *states*, never stranding the focus.

    A focused control that is dimmed leaves focus nowhere, and the screen
    reader goes silent. So when the focused one is about to be dimmed, focus
    moves to *home* (the list) first, and the reader reads the list's row --
    the plugin in its new place. Nothing is announced (GATE-13).
    """
    focus = wx.Window.FindFocus()
    if any(control is focus and not on for control, on in states):
        home.SetFocus()
    for control, on in states:
        if control.IsEnabled() != on:
            control.Enable(on)


class PluginChainDialog(wx.Dialog):
    """The chain, and the buttons that change it."""

    def __init__(self, parent: wx.Window | None, host: Any) -> None:
        super().__init__(
            parent, title="Plugin Chain", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.SetMinSize(dip_size(self, 520, 460))
        self.SetHelpText(_HELP)
        root = wx.BoxSizer(wx.VERTICAL)
        self.controls = ChainControls(self, root, host)
        self._list = self.controls.list
        self._use = self.controls._use

        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close the chain. Every change is already kept.")
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.SetSizer(root)
        self.Layout()
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close", escape_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self._list.SetFocus()

    # The window's actions are the controls' (tests and the double-click reach them here).
    def _bypass(self) -> None:
        self.controls._bypass()

    def _remove(self) -> None:
        self.controls._remove()


class ChainControls:
    """Use plugins, the chain list and its buttons, the ways to get a plugin, and
    where plugins are heard -- built onto *parent* and added to *sizer*.

    *host* is the Player (:class:`~quill.apps.player_plugins.PlayerPluginsMixin`)
    or Preferences' staged copy of it; the controls only ask it for things.
    """

    def __init__(self, parent: wx.Window, sizer: wx.Sizer, host: Any) -> None:
        self._parent = parent
        self._host = host

        self._use = wx.CheckBox(parent, label="&Use plugins")
        self._use.SetValue(bool(host.plugins_enabled()))
        self._use.SetHelpText(
            "Plugins on or off; Ctrl+Alt+Shift+U does the same from anywhere in Player. "
            "With plugins off, Player plays exactly as it does without any."
        )
        self._use.Bind(wx.EVT_CHECKBOX, self._on_use)
        sizer.Add(self._use, 0, wx.ALL, 10)

        sizer.Add(wx.StaticText(parent, label="Plugins, in the &order they sound:"), 0, wx.LEFT, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._list = wx.ListBox(parent, style=wx.LB_SINGLE)
        set_spoken_name(self._list, "Plugins, in the order they sound")
        self._list.SetHelpText(_HELP)
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._edit())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        row.Add(self._list, 1, wx.EXPAND | wx.RIGHT, 8)

        side = wx.BoxSizer(wx.VERTICAL)
        add = wx.Button(parent, label="&Add...")
        add.SetHelpText("Add an installed plugin to the end of the chain.")
        add.Bind(wx.EVT_BUTTON, lambda _e: self._add())
        remove = wx.Button(parent, label="&Remove")
        remove.SetHelpText("Take the chosen plugin out of the chain. It stays installed.")
        remove.Bind(wx.EVT_BUTTON, lambda _e: self._remove())
        up = wx.Button(parent, label="Move U&p")
        up.SetHelpText(
            "Move the chosen plugin earlier in the chain, so it sounds before the one above."
        )
        up.Bind(wx.EVT_BUTTON, lambda _e: self._move(-1))
        down = wx.Button(parent, label="Move Do&wn")
        down.SetHelpText("Move the chosen plugin later in the chain.")
        down.Bind(wx.EVT_BUTTON, lambda _e: self._move(1))
        bypass = wx.Button(parent, label="&Bypass")
        bypass.SetHelpText(
            "Set the chosen plugin aside without removing it, or put it back. "
            "The row says when it is bypassed."
        )
        bypass.Bind(wx.EVT_BUTTON, lambda _e: self._bypass())
        edit = wx.Button(parent, label="&Settings...")
        edit.SetHelpText(
            "The chosen plugin's settings, in the plugin's own words. Plugins must be on, "
            "with something opened."
        )
        edit.Bind(wx.EVT_BUTTON, lambda _e: self._edit())
        for button in (add, remove, up, down, bypass, edit):
            side.Add(button, 0, wx.EXPAND | wx.BOTTOM, 6)
        self._remove_button, self._bypass_button, self._edit_button = remove, bypass, edit
        self._up_button, self._down_button = up, down
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self.update_buttons())
        row.Add(side, 0)
        sizer.Add(row, 1, wx.EXPAND | wx.ALL, 10)

        more = wx.BoxSizer(wx.HORIZONTAL)
        get = wx.Button(parent, label="&Get Plugins...")
        get.SetHelpText("Free plugins, each with what it does; some Player can install for you.")
        get.Bind(wx.EVT_BUTTON, lambda _e: self._get())
        downloaded = wx.Button(parent, label="Add a Plugin I &Downloaded...")
        downloaded.SetHelpText(
            "Install a plugin you downloaded yourself: choose its .vst3 file, or the zip it "
            "came in. Player copies it into its own plugin folder."
        )
        downloaded.Bind(wx.EVT_BUTTON, lambda _e: self._add_downloaded())
        folder = wx.Button(parent, label="Add a Plugin &Folder...")
        folder.SetHelpText(
            "Let Player use plugins from a folder you choose, such as the shared VST3 folder "
            "an installer put them in. Player loads plugins only from folders you chose."
        )
        folder.Bind(wx.EVT_BUTTON, lambda _e: self._add_folder())
        for button in (get, downloaded, folder):
            more.Add(button, 0, wx.RIGHT, 6)
        sizer.Add(more, 0, wx.LEFT | wx.RIGHT, 10)

        sizer.Add(wx.StaticText(parent, label="Where plugins are heard:"), 0, wx.LEFT | wx.TOP, 10)
        self._where = wx.TextCtrl(parent, style=wx.TE_READONLY)
        set_spoken_name(self._where, "Where plugins are heard")
        self._where.SetHelpText(
            "The sound card plugins play on. It follows Player's output device, and "
            "Windows' default device when that is what Player uses."
        )
        sizer.Add(self._where, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        self.refresh(0)

    @property
    def list(self) -> wx.ListBox:
        return self._list

    # -- the list ---------------------------------------------------------------

    def refresh(self, select: int) -> None:
        rows = self._host.plugin_chain_rows()
        # The list stays enabled when empty: it is where focus goes when a button
        # dims, and its one row says what to do. Nothing acts on that row.
        self._list.Set(rows or [_EMPTY_ROW])
        self._list.SetSelection(max(0, min(select, len(rows) - 1)) if rows else 0)
        self._use.SetValue(bool(self._host.plugins_enabled()))
        self._where.SetValue(self._host.plugin_device_words())
        self.update_buttons()

    def update_buttons(self) -> None:
        """Dim each button with nothing to act on; on every change and at open.

        Remove, Bypass and Settings need a chosen plugin; Move Up is dim on the
        first row and Move Down on the last. Nothing is announced (GATE-13): the
        reader says a dimmed button as unavailable when it gets there.
        """
        count = len(self._host.plugin_chain_rows())
        index = int(self._list.GetSelection()) if count else -1
        chosen = 0 <= index < count
        enable_keeping_focus(
            [
                (self._remove_button, chosen),
                (self._bypass_button, chosen),
                (self._edit_button, chosen),
                (self._up_button, chosen and index > 0),
                (self._down_button, chosen and index < count - 1),
            ],
            self._list,
        )

    def _chosen(self) -> int:
        if not self._host.plugin_chain_rows():
            return -1
        return int(self._list.GetSelection())

    def _on_list_key(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()
        if key == wx.WXK_DELETE and not event.HasAnyModifiers():
            self._remove()
            return
        if event.AltDown() and key in (wx.WXK_UP, wx.WXK_DOWN):
            self._move(-1 if key == wx.WXK_UP else 1)
            return
        event.Skip()

    # -- the buttons --------------------------------------------------------------

    def _on_use(self, _event: wx.CommandEvent) -> None:
        wanted = self._use.GetValue()
        if not self._host.set_plugins_enabled(wanted):
            self._use.SetValue(not wanted)

    def _add(self) -> None:
        installed: list[Path] = self._host.installed_plugins()
        if not installed:
            self._host._announce("No plugins are installed yet. Get Plugins finds some.")
            return
        names = [p.stem for p in installed]
        with wx.SingleChoiceDialog(
            self._parent, "Choose a plugin to add to the end of the chain:", "Add a Plugin", names
        ) as dialog:
            dialog.SetHelpText("Every plugin installed in Player's folder or a folder you chose.")
            if self._host._show_modal_dialog(dialog, "Add a Plugin") != wx.ID_OK:
                return
            picked = installed[max(0, dialog.GetSelection())]
        try:
            index = self._host.add_to_chain(picked)
        except (PluginBundleError, OSError) as error:
            self._host._announce(f"{picked.stem} could not be added: {plain(error)}")
            return
        self.refresh(index)
        self._list.SetFocus()

    def _remove(self) -> None:
        index = self._chosen()
        if index < 0:
            return
        self._host.remove_from_chain(index)
        self.refresh(index)
        # Nothing is said: the focused list reads the row now chosen, or, when the
        # chain is empty, the row that says so (GATE-13).
        self._list.SetFocus()

    def _move(self, delta: int) -> None:
        index = self._chosen()
        if index < 0:
            return
        moved = self._host.move_in_chain(index, delta)
        if moved == index:
            self._host._announce("Already at the top." if delta < 0 else "Already at the bottom.")
            return
        self.refresh(moved)
        self._list.SetFocus()

    def _bypass(self) -> None:
        index = self._chosen()
        if index < 0:
            return
        bypassed = self._host.toggle_bypass(index)
        self.refresh(index)
        # The row's text changed under the focus, which the reader does not say.
        name = self._host._plugin_settings().chain[index].name
        self._host._announce(f"{name} bypassed." if bypassed else f"{name} back on.")

    def _edit(self) -> None:
        index = self._chosen()
        if index >= 0:
            self._host.edit_plugin(index)
            self.refresh(index)

    def _get(self) -> None:
        self._host._on_get_plugins()
        self.refresh(self._chosen())

    def _add_downloaded(self) -> None:
        with wx.FileDialog(
            self._parent,
            "Choose a plugin you downloaded (its .vst3 file, or the zip it came in)",
            wildcard="VST3 plugins and zips (*.vst3;*.zip)|*.vst3;*.zip|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            picked = Path(picker.GetPath())
        try:
            installed = self._host.install_downloaded_plugin(picked)
        except (PluginInstallError, OSError) as error:
            self._host._announce(f"{picked.name} was not installed. {plain(error)}")
            return
        count = len(installed)
        self._host._announce(f"Installed: {count} plugin{'s' if count != 1 else ''}.")
        self._host.offer_to_chain(installed, parent=wx.GetTopLevelParent(self._parent))
        self._use.SetValue(bool(self._host.plugins_enabled()))
        self.refresh(len(self._host.plugin_chain_rows()) - 1)

    def _add_folder(self) -> None:
        with wx.DirDialog(self._parent, "Choose a folder Player may load plugins from") as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            folder = Path(picker.GetPath())
        self._host.add_plugin_folder(folder)
        found = [p for p in self._host.installed_plugins() if folder in p.parents]
        self._host._announce(
            f"Folder added: {len(found)} plugin{'s' if len(found) != 1 else ''} in it. "
            "Add puts one in the chain."
        )
