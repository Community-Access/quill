"""The Go Live window's newer parts: other servers, the saved copy's options, titles.

Split out of :mod:`quill.ui.studio_go_live` (2026-12-10) to keep that module
under the size cap. :class:`GoLiveExtrasMixin` builds the Other servers list
(Insert adds, Enter edits, Delete removes, Space turns a server on or off; each
server's password is kept by its Credential Manager name in
``extra_passwords``), the saved copy's format and parts, the list of titles,
and the now-playing file, and handles their keys and buttons. The dialog owns
``destinations``, ``extra_passwords``, ``_show_modal`` and ``_stale``.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import wx

from quill.core.streaming import StreamDestination, StreamSettings, credential_name
from quill.core.streaming_targets import ARCHIVE_FORMATS, SPLIT_CHOICES, target_for
from quill.ui.dialog_contract import set_accessible_name
from quill.ui.dpi import dip_size
from quill.ui.spin_value import spin_value

# a11y: needs manual verification -- screen-reader/braille announcements,
# keyboard focus order, high contrast, and layout at increased Windows scaling.

_NOT_CONNECTED = " (not connected)"
_NOWHERE = "Off"


class GoLiveExtrasMixin:
    """Other servers, saved-copy options and titles, for :class:`GoLiveDialog`."""

    destinations: list[StreamDestination]
    extra_passwords: dict[str, str]
    _show_modal: Any

    def _build_servers(self, panel: wx.Window, outer: wx.Sizer) -> None:
        outer.Add(
            wx.StaticText(panel, label="Ot&her servers, sent the same show at the same time"),
            0,
            wx.LEFT,
            10,
        )
        self.servers = wx.ListCtrl(
            panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, size=dip_size(panel, -1, 100)
        )
        set_accessible_name(self.servers, "Other servers, sent the same show at the same time")
        self.servers.SetHelpText(
            "More servers or mounts that get the same show, each with its own password and "
            "quality. Insert adds one, Enter edits, Delete removes, Space turns one on or off. "
            "Empty sends only to the server above."
        )
        for column, (title, width) in enumerate((
            ("Server", 200),
            ("Where", 260),
            ("State", 80),
            ("Quality", 160),
        )):
            self.servers.InsertColumn(column, title, width=width)
        self.servers.Bind(wx.EVT_KEY_DOWN, self._servers_key)
        self.servers.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.edit_server())
        outer.Add(self.servers, 0, wx.EXPAND | wx.ALL, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        # No access letters: this window has spent nearly every one; Insert,
        # Enter and Delete in the list do the same.
        for text, action, help_text in (
            ("Add a server...", self.add_server, "Add another server or mount for this show."),
            ("Edit the server...", self.edit_server, "Change the selected server."),
            ("Remove the server", self.remove_server, "Take the selected server off the list."),
        ):
            button = wx.Button(panel, label=text)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, action=action: action())
            buttons.Add(button, 0, wx.RIGHT, 8)
        outer.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

    def _build_copy_and_titles(
        self, panel: wx.Window, outer: wx.Sizer, settings: StreamSettings
    ) -> None:
        copy_row = wx.FlexGridSizer(cols=2, hgap=8, vgap=6)
        copy_row.AddGrowableCol(1)
        copy_row.Add(wx.StaticText(panel, label="Saved copy format"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.archive_format = wx.Choice(panel, choices=list(ARCHIVE_FORMATS.values()))
        set_accessible_name(self.archive_format, "Saved copy format")
        self.archive_format.SetHelpText(
            "FLAC keeps the full sound at about half the size of WAV. MP3 at 320 kilobits a "
            "second is smallest and plays everywhere."
        )
        keys = list(ARCHIVE_FORMATS)
        self.archive_format.SetSelection(
            keys.index(settings.archive_format) if settings.archive_format in keys else 0
        )
        copy_row.Add(self.archive_format, 1, wx.EXPAND)
        copy_row.Add(wx.StaticText(panel, label="Start a new file"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.split = wx.Choice(
            panel,
            choices=[
                "Never: one file for the whole show" if m == 0 else f"Every {m} minutes"
                for m in SPLIT_CHOICES
            ],
        )
        set_accessible_name(self.split, "Start a new file")
        self.split.SetHelpText(
            "Long shows can be saved in parts, each a complete file, numbered in order. "
            "Nothing is lost between parts."
        )
        self.split.SetSelection(
            SPLIT_CHOICES.index(settings.archive_split_minutes)
            if settings.archive_split_minutes in SPLIT_CHOICES
            else 0
        )
        copy_row.Add(self.split, 1, wx.EXPAND)
        outer.Add(copy_row, 0, wx.EXPAND | wx.ALL, 10)
        self.title_log = wx.CheckBox(
            panel, label="List every title, with its time in the show, beside the saved copy"
        )
        self.title_log.SetValue(settings.title_log)
        self.title_log.SetHelpText(
            "A text file next to the saved copy: each title sent and when, for show notes "
            "and music reporting."
        )
        outer.Add(self.title_log, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        outer.Add(wx.StaticText(panel, label="Now-playing te&xt file, optional"), 0, wx.LEFT, 10)
        file_row = wx.BoxSizer(wx.HORIZONTAL)
        self.title_file = wx.TextCtrl(panel, value=settings.title_file)
        set_accessible_name(self.title_file, "Now-playing text file, optional")
        self.title_file.SetHelpText(
            "A text file another program keeps up to date, such as a music player's now "
            "playing file. Its first line is sent as the title whenever it changes, to "
            "every server that takes titles."
        )
        file_row.Add(self.title_file, 1, wx.RIGHT, 8)
        browse = wx.Button(panel, label="Choose the file...")
        browse.SetHelpText("Find the now-playing text file.")
        browse.Bind(wx.EVT_BUTTON, self._choose_title_file)
        file_row.Add(browse, 0)
        outer.Add(file_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

    # -- the microphone and where to hear the broadcast (drop.md B3 and G3) ------------

    def _build_devices(
        self,
        panel: wx.Window,
        outer: wx.Sizer,
        settings: StreamSettings,
        microphones: list[tuple[str, str]],
        outputs: list[str],
    ) -> None:
        grid = wx.FlexGridSizer(cols=2, hgap=8, vgap=6)
        grid.AddGrowableCol(1)
        # No access letters: this window has spent nearly every one.
        self._mic_ids = {name: endpoint for name, endpoint in microphones}
        names = list(self._mic_ids)
        self._mic_missing = ""
        if settings.microphone and settings.microphone not in self._mic_ids:
            # Shown, never swapped for another: the check stops on it by name.
            self._mic_missing = settings.microphone
            names.append(f"{settings.microphone}{_NOT_CONNECTED}")
        grid.Add(
            wx.StaticText(panel, label="Microphone for the stream"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        self.microphone = wx.Choice(panel, choices=names or ["No microphone found"])
        set_accessible_name(self.microphone, "Microphone for the stream")
        self.microphone.SetHelpText(
            "The microphone listeners hear, kept by its name. If it is not connected when "
            "you check, the check stops rather than using a different microphone."
        )
        chosen = names.index(settings.microphone) if settings.microphone in names else -1
        if self._mic_missing:
            chosen = len(names) - 1
        self.microphone.SetSelection(max(0, chosen))
        # Kept enabled even with none found: a disabled choice is skipped by Tab,
        # and the check would then name a control nobody can reach.
        self._mic_saved_id = settings.microphone_id
        grid.Add(self.microphone, 1, wx.EXPAND)
        self._outputs = list(outputs)
        choices = [_NOWHERE, *outputs]
        if settings.monitor_device and settings.monitor_device not in outputs:
            choices.append(f"{settings.monitor_device}{_NOT_CONNECTED}")
        grid.Add(wx.StaticText(panel, label="Hear the broadcast on"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.monitor = wx.Choice(panel, choices=choices)
        set_accessible_name(self.monitor, "Hear the broadcast on")
        self.monitor.SetHelpText(
            "Plays exactly what listeners hear, a moment behind, while you are live. Choose "
            "headphones: on speakers the microphone picks it up again and listeners hear an "
            "echo. Hear the broadcast in the Broadcast menu turns it off and on."
        )
        where = settings.monitor_device
        if where in outputs:
            self.monitor.SetSelection(choices.index(where))
        else:  # off, or a remembered device that is not connected (the last row)
            self.monitor.SetSelection(len(choices) - 1 if where else 0)
        grid.Add(self.monitor, 1, wx.EXPAND)
        outer.Add(grid, 0, wx.EXPAND | wx.ALL, 10)

    def _device_fields(self) -> dict[str, str]:
        """The microphone and monitor choices, as :class:`StreamSettings` fields."""
        fields = {"microphone": "", "microphone_id": "", "monitor_device": ""}
        label = self.microphone.GetStringSelection()
        if label.endswith(_NOT_CONNECTED):
            fields["microphone"] = label.removesuffix(_NOT_CONNECTED)
            fields["microphone_id"] = self._mic_saved_id
        elif label in self._mic_ids:
            fields["microphone"] = label
            fields["microphone_id"] = self._mic_ids[label]
        where = self.monitor.GetStringSelection()
        if where and where != _NOWHERE:
            fields["monitor_device"] = where.removesuffix(_NOT_CONNECTED)
        return fields

    # -- other servers ---------------------------------------------------------------

    def _fill_servers(self, select: int = 0) -> None:
        from quill.ui.stream_server_dialog import QUALITY_KEYS, QUALITY_LABELS

        self.servers.DeleteAllItems()
        for row, server in enumerate(self.destinations):
            where = (
                f"{server.host}:{server.port}{server.mount}"
                if server.kind == "icecast"
                else f"{server.host}:{server.port}, SHOUTcast stream {server.stream_id}"
            )
            if server.secure:
                where += ", secure"
            quality = (
                QUALITY_LABELS[QUALITY_KEYS.index(server.quality)].split(":")[0]
                if server.quality in QUALITY_KEYS
                else "Custom"
            )
            self.servers.InsertItem(row, server.label or server.host or "Unnamed server")
            self.servers.SetItem(row, 1, where)
            self.servers.SetItem(row, 2, "On" if server.on else "Off")
            self.servers.SetItem(row, 3, quality)
        if self.destinations:
            self.servers.Select(min(select, len(self.destinations) - 1))

    def _server_row(self) -> int:
        row = self.servers.GetFirstSelected()
        return row if 0 <= row < len(self.destinations) else -1

    def _servers_key(self, event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if not event.HasAnyModifiers():
            if code == wx.WXK_SPACE:
                self.toggle_server()
                return
            if code in (wx.WXK_INSERT, wx.WXK_NUMPAD_INSERT):
                self.add_server()
                return
            if code in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
                self.remove_server()
                return
        event.Skip()

    @staticmethod
    def _key_for(server: StreamDestination) -> str:
        return credential_name(target_for(StreamSettings(), server))

    def _edit(self, server: StreamDestination, *, adding: bool) -> bool:
        from quill.ui.stream_server_dialog import StreamServerDialog

        dialog = StreamServerDialog(
            self, server, self.extra_passwords.get(self._key_for(server), ""), adding=adding
        )
        try:
            title = "Add a server" if adding else "Edit a server"
            answer = self._show_modal(dialog, title) if self._show_modal else wx.ID_CANCEL
            if answer != wx.ID_OK:
                return False
            changed, password = dialog.build(), dialog.password
        finally:
            dialog.Destroy()
        if adding:
            self.destinations.append(changed)
            row = len(self.destinations) - 1
        else:
            row = self.destinations.index(server)
            self.destinations[row] = changed
            self.extra_passwords.pop(self._key_for(server), None)
        if password:
            self.extra_passwords[self._key_for(changed)] = password
        self._fill_servers(row)
        self._stale(None)
        self.servers.SetFocus()
        return True

    def add_server(self) -> bool:
        """Add another server; it starts from the main server's address, on the next mount."""
        start = StreamDestination(
            kind="icecast" if self.kind.GetSelection() == 0 else "shoutcast",
            host=self.host.GetValue().strip(),
            port=spin_value(self.port),
            mount=f"/live{len(self.destinations) + 2}",
            user=self.user.GetValue().strip() or "source",
            secure=self.secure.GetValue(),
        )
        return self._edit(start, adding=True)

    def edit_server(self) -> bool:
        row = self._server_row()
        return row >= 0 and self._edit(self.destinations[row], adding=False)

    def remove_server(self) -> None:
        row = self._server_row()
        if row < 0:
            return
        server = self.destinations.pop(row)
        self.extra_passwords.pop(self._key_for(server), None)
        self._fill_servers(row)
        self._stale(None)

    def toggle_server(self) -> None:
        row = self._server_row()
        if row < 0:
            return
        self.destinations[row] = replace(self.destinations[row], on=not self.destinations[row].on)
        self.servers.SetItem(row, 2, "On" if self.destinations[row].on else "Off")
        self._stale(None)

    def _choose_title_file(self, _event: wx.Event) -> None:
        dialog = wx.FileDialog(
            self,
            "Choose the now-playing text file",
            wildcard="Text files (*.txt)|*.txt|All files (*.*)|*.*",
            style=wx.FD_OPEN,
        )
        try:
            answer = (
                self._show_modal(dialog, "Choose the now-playing text file")
                if self._show_modal
                else wx.ID_CANCEL
            )
            if answer == wx.ID_OK:
                self.title_file.SetValue(dialog.GetPath())
        finally:
            dialog.Destroy()
