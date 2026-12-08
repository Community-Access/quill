"""Scan's opt-in notification-area window lifecycle."""

import json
import sys

import wx
import wx.adv

from quill.core.atomic_io import atomic_output
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.tray_restore import restore_window


class ScanIcon(wx.adv.TaskBarIcon):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        for event in (wx.adv.EVT_TASKBAR_LEFT_UP, wx.adv.EVT_TASKBAR_LEFT_DCLICK):
            self.Bind(event, lambda e: owner.restore())

    def CreatePopupMenu(self):  # noqa: N802
        frame = self.owner.frame
        menu = wx.Menu()
        first = menu.Append(wx.ID_ANY, "Open QUILL Scan")
        menu.Bind(wx.EVT_MENU, lambda e: self.owner.restore(), first)
        menu.AppendSeparator()
        for key in ("scan", "raw", "refresh", "cancel", "status", "tray_settings", "guide", "exit"):
            command = frame.commands[key]
            item = menu.Append(wx.ID_ANY, command.GetItemLabelText())

            def invoke(event, cmd=command):
                # Every row runs: a command that cannot says why (run_or_explain).
                self.owner.restore()
                wx.CallAfter(frame.ProcessCommand, cmd.GetId())

            menu.Bind(wx.EVT_MENU, invoke, item)
        return menu


class ScanTray:
    def __init__(self, frame):
        self.frame = frame
        self.path = frame.settings_path.with_name("tray.json")
        self.icon = None
        self.last_focus = None
        self.tooltip = ""
        self.minimize = self.start = False
        try:
            values = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(values, dict):
                self.minimize = values.get("minimize") is True
                self.start = values.get("start") is True
        except (ValueError, OSError):
            pass
        self.timer = wx.Timer(frame)
        frame.Bind(wx.EVT_TIMER, self.check, self.timer)
        frame.Bind(wx.EVT_ICONIZE, self.iconized)
        frame.Bind(wx.EVT_CHILD_FOCUS, self.focused)

    def focused(self, event):
        window = event.GetWindow()
        if window in (self.frame.editor, self.frame.scanners, self.frame.page_list):
            self.last_focus = window
        event.Skip()

    def view_commands(self):
        """The View menu's tray entries, as (id, label, handler) rows."""
        return [
            ("tray_settings", "System tray pr&eferences...", self.configure),
            ("tray_hide", "&Minimize to tray", self.hide),
        ]

    def configure(self):
        from quill.platform.windows.scan_startup import (
            is_launch_at_startup_enabled,
            set_launch_at_startup,
        )

        labels = [
            "Minimize to system tray",
            "Start QUILL Scan in the system tray",
            "Start QUILL Scan quietly when I sign in to Windows",
        ]
        signed_in = is_launch_at_startup_enabled()
        with wx.MultiChoiceDialog(
            self.frame,
            "Choose notification area settings.",
            "QUILL Scan tray settings",
            labels,
        ) as dlg:
            dlg.SetHelpText("Space selects each option independently. Press OK to save.")
            chosen = (self.minimize, self.start, signed_in)
            dlg.SetSelections([i for i, v in enumerate(chosen) if v])
            if show_modal_dialog(dlg, "QUILL Scan tray settings") != wx.ID_OK:
                return
            selected = dlg.GetSelections()
        values = {"minimize": 0 in selected, "start": 1 in selected}
        try:
            with atomic_output(self.path) as temp:
                temp.write_text(json.dumps(values), encoding="utf-8")
        except OSError:
            self.frame.say("Could not save tray preferences.")
            return
        self.minimize, self.start = values["minimize"], values["start"]
        wanted = 2 in selected
        if wanted != signed_in and not set_launch_at_startup(wanted):
            self.frame.say("Tray settings saved, but Windows sign-in could not be changed.")
            return
        self.frame.say("Tray settings saved.")

    def install(self):
        if not wx.adv.TaskBarIcon.IsAvailable():
            return False
        if self.icon is None:
            self.icon = ScanIcon(self)
        bitmap = wx.ArtProvider.GetBitmap(wx.ART_INFORMATION, wx.ART_MENU, (16, 16))
        self.bitmap = wx.Icon(bitmap)
        if wx.Platform == "__WXMSW__" and getattr(sys, "frozen", False):
            embedded = wx.Icon(wx.IconLocation(sys.executable, 0))
            if embedded.IsOk():
                self.bitmap = embedded
        self.tooltip = "QUILL Scan"
        return self.icon.SetIcon(self.bitmap, self.tooltip) and self.icon.IsIconInstalled()

    def hide(self):
        try:
            installed = self.install()
        except (RuntimeError, OSError):
            installed = False
        if not installed:
            self.dispose()
            self.restore()
            self.frame.say("Notification area unavailable. QUILL Scan is open.")
            return
        current = wx.Window.FindFocus()
        if current in (self.frame.editor, self.frame.scanners, self.frame.page_list):
            self.last_focus = current
        self.frame.Hide()
        self.timer.Start(1500)

    def restore(self):
        if self.frame.closed:
            return

        previous = self.last_focus

        def focus():
            if self.frame.closed or not self.frame.IsShown():
                return
            control = previous
            if control is None or not control.IsEnabled():
                control = self.frame.editor if self.frame.current else self.frame.page_list
            control.SetFocus()

        restore_window(self.frame, focus)

    def iconized(self, event):
        if event.IsIconized() and self.minimize:
            wx.CallAfter(self.hide_if_minimized)
        event.Skip()

    def hide_if_minimized(self):
        if not self.frame.closed and self.frame.IsIconized():
            self.hide()

    def check(self, event):
        if self.icon is None:
            return
        try:
            active = self.icon.IsIconInstalled() and wx.adv.TaskBarIcon.IsAvailable()
            tip = "QUILL Scan — " + ("Busy" if self.frame.busy else "Ready")
            if active and tip != self.tooltip:
                active = self.icon.SetIcon(self.bitmap, tip)
                self.tooltip = tip
        except (RuntimeError, OSError):
            active = False
        if not active:
            self.dispose()
            self.restore()
            self.frame.say("Notification area unavailable. QUILL Scan is open.")

    def dispose(self):
        self.timer.Stop()
        if self.icon:
            try:
                self.icon.RemoveIcon()
            finally:
                self.icon.Destroy()
                self.icon = None

    def launch(self, hidden=False):
        if self.start or hidden:
            self.hide()
        else:
            self.frame.Show()
