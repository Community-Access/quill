"""Accessible app-only device visibility controls for QUILL Capture."""

from __future__ import annotations

import wx

from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip, dip_size
from quill.ui.spoken_name import set_spoken_name


class CaptureDevicesDialog(wx.Dialog):
    def __init__(self, parent, devices, hidden, *, announce):
        super().__init__(parent, title="Capture Device Visibility", size=dip_size(parent, 520, 420))
        self.hidden = dict(hidden)
        self._announce = announce
        self._devices = {device.key: device for device in devices}
        rows = dict(hidden)
        rows.update(self._devices)
        self._rows = sorted(rows.values(), key=lambda d: (d.kind, d.label.casefold(), d.identity))
        layout = wx.BoxSizer(wx.VERTICAL)
        note = wx.StaticText(
            self, label="Hide devices in QUILL Capture only. This does not change Windows settings."
        )
        note.Wrap(dip(self, 460))
        layout.Add(note, 0, wx.EXPAND | wx.ALL, 10)
        self._list = wx.ListBox(self)
        self._list.SetName("Audio and video devices")
        set_spoken_name(self._list, "Audio and video devices")
        self._list.SetHelpText(
            "Arrow through the devices. Space or the context menu changes visibility."
        )
        layout.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        self._toggle_button = wx.Button(self, label="Hide in Capture")
        self._toggle_button.SetHelpText(
            "Hide the selected device from Capture's microphone and camera lists, or show "
            "it again. Windows and other apps still see it. OK keeps the change."
        )
        layout.Add(self._toggle_button, 0, wx.ALL, 10)
        self._status = wx.StaticText(self, label="")
        layout.Add(self._status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        layout.Add(self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetSizer(layout)
        self._list.Bind(wx.EVT_LISTBOX, lambda _: self._update_button())
        self._list.Bind(wx.EVT_CHAR_HOOK, self._key)
        self._list.Bind(wx.EVT_CONTEXT_MENU, self._context)
        self._toggle_button.Bind(wx.EVT_BUTTON, lambda _: self._toggle())
        self._update_rows(0)
        self._list.SetFocus()

    def _picked(self):
        index = self._list.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _update_button(self):
        device = self._picked()
        self._toggle_button.Enable(device is not None)
        self._toggle_button.SetLabel(
            "Show in Capture" if device and device.key in self.hidden else "Hide in Capture"
        )

    def _update_rows(self, selection):
        counts = {}
        for device in self._rows:
            counts[(device.kind, device.label)] = counts.get((device.kind, device.label), 0) + 1
        seen = {}
        labels = []
        for device in self._rows:
            label = device.label
            duplicate_key = (device.kind, label)
            if counts[duplicate_key] > 1:
                seen[duplicate_key] = seen.get(duplicate_key, 0) + 1
                label += f" ({seen[duplicate_key]})"
            state = "hidden" if device.key in self.hidden else "visible"
            connection = "" if device.key in self._devices else ", disconnected"
            labels.append(f"{label}, {device.kind}, {state}{connection}")
        self._list.Set(labels)
        if labels:
            self._list.SetSelection(selection)
        else:
            self._status.SetLabel("No identified devices found. Reconnect a device and try again.")
        self._update_button()

    def _toggle(self):
        device = self._picked()
        if device is None:
            return
        selecting = self._list.GetSelection()
        if device.key in self.hidden:
            del self.hidden[device.key]
        else:
            self.hidden[device.key] = device
        self._update_rows(selecting)
        self._status.SetLabel(self._list.GetString(selecting))
        self._announce(self._list.GetString(selecting))

    def _key(self, event):
        if event.GetKeyCode() == wx.WXK_SPACE and self.FindFocus() == self._list:
            self._toggle()
        elif self.FindFocus() == self._list and (
            event.GetKeyCode() in (getattr(wx, "WXK_WINDOWS_MENU", -1), getattr(wx, "WXK_MENU", -1))
            or (event.GetKeyCode() == wx.WXK_F10 and event.ShiftDown())
        ):
            self._context(event)
        else:
            event.Skip()

    def _context(self, event):
        if self._picked() is None:
            return
        menu = wx.Menu()
        item = menu.Append(wx.ID_ANY, self._toggle_button.GetLabel())
        menu.Bind(wx.EVT_MENU, lambda _: self._toggle(), item)
        try:
            self._list.PopupMenu(menu)
        finally:
            menu.Destroy()
