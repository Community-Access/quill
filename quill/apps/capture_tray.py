"""Capture's opt-in, native notification-area menu and window lifecycle."""

from __future__ import annotations

import sys
from functools import partial

import wx
import wx.adv

from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic
from quill.ui.tray_restore import restore_window


class _CaptureIcon(wx.adv.TaskBarIcon):
    """Native popup, including the Windows keyboard notification-area route."""

    def __init__(self, tray):
        super().__init__()
        self.tray = tray
        for event in (wx.adv.EVT_TASKBAR_LEFT_UP, wx.adv.EVT_TASKBAR_LEFT_DCLICK):
            self.Bind(event, lambda _event: wx.CallAfter(tray.restore))

    def CreatePopupMenu(self):  # noqa: N802 - wx override
        menu = wx.Menu()
        for row in self.tray.rows():
            if row is None:
                menu.AppendSeparator()
                continue
            label, action, available = row
            item = menu.Append(wx.ID_ANY, label)
            item.Enable(available)
            # Run after the native menu closes; Exit must not destroy its own menu.
            menu.Bind(wx.EVT_MENU, lambda _event, action=action: wx.CallAfter(action), item)
        self.tray.owner._post_menu_speech_for().watch(menu)  # UX-013
        return menu


class CaptureTray:
    def __init__(self, owner):
        self.owner = owner
        self.frame = owner.frame
        self.path = app_data_dir() / "capture-tray.json"
        try:
            values = read_json(self.path, default={})
        except (OSError, ValueError):
            values = {}
        self.minimize = isinstance(values, dict) and values.get("minimize") is True
        self.icon = None
        self._bitmap = None
        self._tooltip = ""
        self._last_focus = None
        self._closed = False
        self.timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_ICONIZE, self._on_iconize)
        self.frame.Bind(wx.EVT_TIMER, self._poll, self.timer)
        self.frame.Bind(wx.EVT_CHILD_FOCUS, self._focus_changed)

    def view_commands(self):
        """Capture's View menu and command-palette rows."""
        return (
            ("minimize_tray", "&Minimize to system tray", self.hide, None),
            ("tray_settings", "System &tray preferences…", self.configure, None),
        )

    def _focus_changed(self, event):
        control = event.GetWindow()
        if control is not None and wx.GetTopLevelParent(control) is self.frame:
            self._last_focus = control
        event.Skip()

    def configure(self):
        self.owner._configure_capture_preferences(category="tray")

    def set_minimize_preference(self, enabled):
        try:
            write_json_atomic(self.path, {"minimize": enabled})
        except OSError:
            return False
        self.minimize = enabled
        if not enabled:
            self._remove_icon()
        return True

    def _status(self):
        owner = self.owner
        state = owner._state_word()
        if state == "Saving":
            return "Saving the recording."
        if state == "Starting":
            return "Starting the recording."
        if owner._busy:
            return "Busy. A recording operation is in progress."
        if state == "Error":
            return f"Ready to record. The last action did not work: {owner._last_failure}"
        if owner._session is None:
            return "Ready to record."
        if owner._session.paused:
            return "Paused. No picture or sound is being added."
        picture = ""
        if owner.hide_btn.IsEnabled():
            picture = " Screen hidden." if owner._hidden else " Screen visible."
        microphone = ""
        if owner.mute_btn.IsEnabled():
            microphone = " Microphone muted." if owner._muted else " Microphone recording."
        return "Recording." + picture + microphone

    def announce_status(self):
        self.owner._announce(self._status())

    def _invoke(self, action, control=None, *, restore=False):
        if self._closed:
            return
        if control is not None and not control.IsEnabled():
            self.owner._announce("That action is not available in the current recording state.")
            return
        if restore:
            self.restore()
        action()

    def _exit(self):
        if self.owner._session is not None or self.owner._busy:
            self.owner._announce("Stop and save before exiting QUILL Capture.")
            return
        self.restore()
        self.frame.Close()

    def rows(self):
        owner = self.owner

        def row(label, action, control=None, *, restore=False):
            return (
                label,
                partial(self._invoke, action, control, restore=restore),
                control is None or control.IsEnabled(),
            )

        return (
            row("&Open QUILL Capture", self.restore),
            row("Recording stat&us", self.announce_status),
            None,
            row("&Check sources", owner._check, owner.check_btn, restore=True),
            row("&Record checked setup", owner._global_start, owner.record_btn),
            row(
                "R&ehearse checked setup",
                partial(owner._global_start, rehearsal=True),
                owner.trial_btn,
            ),
            row(
                "&Resume" if owner._session is not None and owner._session.paused else "P&ause",
                owner._toggle_pause,
                owner.pause_btn,
            ),
            row("&Show screen" if owner._hidden else "&Hide screen", owner._hide, owner.hide_btn),
            row(
                "Un&mute microphone" if owner._muted else "&Mute microphone",
                owner._mute,
                owner.mute_btn,
            ),
            (
                "Mar&k this moment",
                partial(self._invoke, owner._mark),
                # Not in a rehearsal, where Mark refuses (it keeps no .cue).
                owner._session is not None
                and not owner._busy
                and getattr(owner, "_active_rehearsal", None) is None,
            ),
            row("Sto&p and save", owner._stop, owner.stop_btn),
            row("P&lay last file", owner._play, owner.play_btn),
            None,
            row("Tray pre&ferences…", self.configure, restore=True),
            ("E&xit QUILL Capture", self._exit, owner._session is None and not owner._busy),
        )

    def _tip(self):
        owner = self.owner
        state = owner._state_word()
        state = {"Active": "Recording", "Working": "Busy"}.get(state, state)
        return f"QUILL Capture — {state}"

    def _install(self):
        if sys.platform == "darwin" or not wx.adv.TaskBarIcon.IsAvailable():
            return False
        if self.icon is None:
            self.icon = _CaptureIcon(self)
        self._bitmap = getattr(self.owner, "_app_icon", None) or wx.ArtProvider.GetIcon(
            wx.ART_INFORMATION, wx.ART_OTHER, (16, 16)
        )
        self._tooltip = self._tip()
        return bool(self.icon.SetIcon(self._bitmap, self._tooltip) and self.icon.IsIconInstalled())

    def hide(self):
        if self._closed:
            return
        try:
            installed = self._install()
        except (RuntimeError, OSError):
            installed = False
        if not installed:
            self._unavailable()
            return
        self.frame.Hide()
        self.timer.Start(1500)
        self.owner._announce(f"QUILL Capture minimized to the system tray. {self._status()}")

    def restore(self):
        if self._closed:
            return

        def focus():
            if self._closed or not self.frame.IsShown():
                return
            control = self._last_focus
            if not control or not control.IsEnabled() or not control.IsShownOnScreen():
                control = (
                    self.owner.stop_btn if self.owner.stop_btn.IsEnabled() else self.owner.mode
                )
            self.owner._reveal(control)

        restore_window(self.frame, focus)

    def _on_iconize(self, event):
        if event.IsIconized() and self.minimize:
            wx.CallAfter(self._hide_if_minimized)
        event.Skip()

    def _hide_if_minimized(self):
        if not self._closed and self.minimize and self.frame.IsIconized():
            self.hide()

    def _poll(self, _event):
        if self.icon is None or self._closed:
            return
        try:
            active = self.icon.IsIconInstalled() and wx.adv.TaskBarIcon.IsAvailable()
            tip = self._tip()
            if active and tip != self._tooltip:
                active = self.icon.SetIcon(self._bitmap, tip)
                self._tooltip = tip
        except (RuntimeError, OSError):
            active = False
        if not active:
            self._unavailable()

    def _unavailable(self):
        self._remove_icon()
        self.restore()
        self.owner._announce(f"System tray unavailable. QUILL Capture is open. {self._status()}")

    def _remove_icon(self):
        self.timer.Stop()
        icon, self.icon = self.icon, None
        if icon is not None:
            for cleanup in (icon.RemoveIcon, icon.Destroy):
                try:
                    cleanup()
                except (RuntimeError, OSError):
                    pass

    def dispose(self):
        self._closed = True
        self._remove_icon()
