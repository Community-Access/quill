"""QUILL Player's Get Plugins window (Sound > Plugins > Get Plugins, Ctrl+Alt+Shift+G).

A list of free plugins, each with what it does in one plain sentence, read
from the directory shipped in Player (no network to browse it). Beside it, the
details of the chosen one, and the ways to get it:

* **Download and Install**, only for a plugin whose licence lets anyone pass
  it on. Player asks first -- naming the plugin, its size and the author's site
  it comes from -- then downloads it from the author's own release, checks it
  against the SHA-256 the directory carries, unpacks it into Player's own
  plugin folder, and offers to add it to the chain.
* **Open Download Page** opens the author's page in your browser, for every
  plugin; for the ones Player may not fetch, that is the way.
* **Add a Plugin I Downloaded** installs what you fetched yourself.

A button that cannot act on the chosen plugin is dimmed, and updated as the
choice moves; the reader says it is unavailable, so nothing is announced.

Nothing is downloaded without that question (``network_egress_audit``:
``release_assets._download_resumable``, the Player plugins row).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core.media.plugin_host.directory import (
    DirectoryEntry,
    PluginDirectory,
    installed_paths,
)
from quill.core.media.plugin_host.errors import PluginInstallError, plain
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, dialog_alive
from quill.ui.dpi import dip_size
from quill.ui.media.plugin_chain_dialog import enable_keeping_focus
from quill.ui.spoken_name import set_spoken_name

__all__ = ["PluginDirectoryDialog", "download_question"]


def download_question(entry: DirectoryEntry) -> str:
    """The question asked before a download: what, how big, from where, and the risk."""
    direct = entry.direct
    if direct is None:
        return ""
    return (
        f"Download {entry.name} {direct.version} ({direct.size_words}) from {direct.host}, "
        f"its author's own release?\n\n"
        f"This plugin is native code from {entry.author}; it runs with your permissions. "
        "Player checks the download against the checksum it carries before installing it "
        "into its own plugin folder."
    )


class PluginDirectoryDialog(wx.Dialog):
    """The directory, the chosen plugin's details, and the ways to get it."""

    def __init__(self, parent: wx.Window | None, host: Any, directory: PluginDirectory) -> None:
        super().__init__(
            parent, title="Get Plugins", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._host = host
        self._entries = list(directory.entries)
        #: Ids installed: found in the plugin folder at open, and added on arrival.
        self._installed: set[str] = {e.id for e in self._entries if self._on_disk(e)}
        self.SetMinSize(dip_size(self, 640, 480))
        self.SetHelpText(
            "Free plugins for QUILL Player, each with what it does. Player can install the "
            "ones whose licence allows it; for the others, open the author's page and then "
            "use Add a Plugin I Downloaded."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Free plugins:"), 0, wx.LEFT | wx.TOP, 10)
        self._list = wx.ListBox(
            self, choices=[self._row(e) for e in self._entries], style=wx.LB_SINGLE
        )
        set_spoken_name(self._list, "Free plugins")
        self._list.SetHelpText(
            "Each plugin with what it does, and whether Player can install it for you. "
            "The details below say more about the chosen one."
        )
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._show_details())
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 10)

        root.Add(wx.StaticText(self, label="De&tails:"), 0, wx.LEFT, 10)
        self._details = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP | wx.TE_RICH2
        )
        set_spoken_name(self._details, "Details")
        self._details.SetHelpText(
            "The chosen plugin's author, licence, formats, how it is installed, and a note on "
            "using it with a screen reader. Read it with the arrow keys."
        )
        self._details.SetMinSize(dip_size(self, 600, 140))
        root.Add(self._details, 0, wx.EXPAND | wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._install = wx.Button(self, label="Download and &Install")
        self._install.SetHelpText(
            "Download the chosen plugin from its author, check it, and install it into "
            "Player's plugin folder. Player asks first. Only for plugins whose licence allows it."
        )
        self._install.Bind(wx.EVT_BUTTON, lambda _e: self._download())
        page = self._page = wx.Button(self, label="Open Download &Page")
        page.SetHelpText("Open the chosen plugin's download page in your web browser.")
        page.Bind(wx.EVT_BUTTON, lambda _e: self._open_page())
        downloaded = wx.Button(self, label="Add a Plugin I &Downloaded...")
        downloaded.SetHelpText(
            "Install a plugin you downloaded yourself: choose its .vst3 file, or the zip it "
            "came in."
        )
        downloaded.Bind(wx.EVT_BUTTON, lambda _e: self._add_downloaded())
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close the directory.")
        for button in (self._install, page, downloaded):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.SetSizer(root)
        self.Layout()
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close", escape_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        if self._entries:
            self._list.SetSelection(0)
        self._show_details()
        self._list.SetFocus()

    def _chosen(self) -> DirectoryEntry | None:
        index = self._list.GetSelection()
        return self._entries[index] if 0 <= index < len(self._entries) else None

    @staticmethod
    def _on_disk(entry: DirectoryEntry) -> bool:
        from quill.core.media.plugin_host.library import plugin_root

        try:
            return bool(installed_paths(entry, plugin_root()))
        except OSError:
            return False

    def _is_installed(self, entry: DirectoryEntry) -> bool:
        return entry.id in self._installed

    def _row(self, entry: DirectoryEntry) -> str:
        """The list row, saying Installed once it is (the reader reads the row)."""
        return entry.row(installed=self._is_installed(entry))

    def _show_details(self) -> None:
        entry = self._chosen()
        details = entry.details if entry is not None else ""
        installed = entry is not None and self._is_installed(entry)
        if installed:
            details = "Installed in Player's plugin folder.\n" + details
        self._details.SetValue(details)
        # Download and Install only for a plugin Player may fetch and has not yet;
        # a row with only its download page leaves it dimmed, and focus never
        # stays on a dimmed one.
        enable_keeping_focus(
            [
                (self._install, entry is not None and entry.can_install and not installed),
                (self._page, entry is not None),
            ],
            self._list,
        )

    def _download(self) -> None:
        entry = self._chosen()
        if entry is None or not entry.can_install:
            return
        with wx.MessageDialog(
            self,
            download_question(entry),
            "Download and Install",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        ) as dialog:
            if self._host._show_modal_dialog(dialog, "Download and Install") != wx.ID_YES:
                return
        self._host.install_from_directory(entry, lambda paths: self._arrived(entry, paths))

    def _arrived(self, entry: DirectoryEntry, installed: list[Path]) -> None:
        """A download finished: the row says Installed, then the question, then the list.

        The question belongs to this window, which is in front (on wxMSW a box
        owned by the disabled main window can open behind it). Afterwards focus
        is back on the list, on the same row. If this window closed meanwhile,
        the question still comes, from the Player.
        """
        if not dialog_alive(self):
            self._host.offer_to_chain(installed)
            return
        self._installed.add(entry.id)
        index = self._entries.index(entry) if entry in self._entries else -1
        if index >= 0:
            self._list.SetString(index, self._row(entry))
            self._list.SetSelection(index)  # keep the row chosen across the new text
        self._show_details()
        self._host.offer_to_chain(installed, parent=self)
        if dialog_alive(self):
            if index >= 0:
                self._list.SetSelection(index)
                self._show_details()
            self._list.SetFocus()

    def _open_page(self) -> None:
        entry = self._chosen()
        if entry is None:
            return
        import webbrowser

        webbrowser.open(entry.download_page)
        self._host._announce(f"Opened {entry.name}'s download page in your browser.")

    def _add_downloaded(self) -> None:
        with wx.FileDialog(
            self,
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
        self._host.offer_to_chain(installed, parent=self)
        if dialog_alive(self):
            self._list.SetFocus()
