"""Get pages from: one group of choices, always there (Jeff, 2026-12-08).

The top of the main window is a radio group -- **Flatbed scanner**, **Camera**,
**Phone over Wi-Fi**, **Pictures or PDFs on this computer** -- and F5 gets the
next page from whichever is chosen. The group never changes shape, so Tab and
F6 always find the same things in the same place; what changes is the words.

**No scanner.** The flatbed choice stays in the group and stays selectable (a
disabled radio button is skipped by the arrows and never spoken, so nobody would
learn it exists), named for what is true: "Flatbed scanner: none found, Scan is
watching". If it was the choice, Scan moves to Camera and says so once.

**The watch: Windows says, Scan listens.** No timer and no repeated searching.
Windows calls Scan the moment a still-image device (a scanner) arrives or is
removed (:mod:`quill.platform.windows.device_watch`); Scan then waits
``SETTLE`` seconds for the scanning service to take the device in, and searches
once, and once more if the first saw no change. Only a search whose scanners
differ from the ones Scan has runs the ordinary search, which chooses, names
and speaks. A change while another window or program is in front is noted and
looked at when you come back, as is a missing scanner (a backstop for a network
scanner Windows does not report). Nothing is said while nothing changes. One
search costs about 25 ms.

**A scanner goes.** Unplugged or switched off, and reported by Windows: the
choice says none found and, if it was the choice, F5 moves to the camera.

**A scanner appears.** The choice takes its name ("Flatbed scanner: Canon
LiDE 300"). If Scan moved you off it, it moves you back and says so; a source
you chose yourself is left alone, and Scan only says the scanner is there.

**Which scanner** (the Flatbed scanner list under the group) is shown only while
Flatbed scanner is the choice: with the camera, the phone or files chosen it
does nothing, so it is no stop for Tab, F6 or Alt+C (Jeff, 2026-12-08).

The choice is kept in Scanning options' file (``ScanOptions.source``).
"""

import os
from dataclasses import replace

import wx

from quill.io.scanning import discover_flatbeds, twain
from quill.platform.windows.device_watch import DeviceWatch
from quill.ui.accessible_group import describe_group

__all__ = ["SETTLE", "SOURCES", "SourceGroup", "flatbed_label"]

#: (key, label, the menu row F5 presses for it; "" is the flatbed itself).
SOURCES = (
    ("flatbed", "Flatbed scanner", ""),
    ("camera", "Camera", "camera"),
    ("phone", "Phone over Wi-Fi", "receive_phone"),
    ("files", "Pictures or PDFs on this computer", "import_images"),
)
HELP = {
    "flatbed": (
        "F5 scans a page on the flatbed scanner. With more than one scanner, choose "
        "which in Flatbed scanner below. With none found, Scan keeps watching and "
        "switches back here when one appears."
    ),
    "camera": (
        "F5 opens the camera. A tone and words guide you until the whole page is in "
        "view, then Scan takes the picture and reads it."
    ),
    "phone": (
        "F5 opens Receive over Wi-Fi: take pictures with your phone and send them to "
        "Scan over this Wi-Fi network."
    ),
    "files": (
        "F5 asks for pictures, PDFs or Kurzweil 1000 documents already on this computer "
        "and reads each as pages; a Kurzweil document keeps the text Kurzweil read. "
        "Batch, Add files (Ctrl+Shift+O) does the same from anywhere in Scan."
    ),
}
#: Seconds after Windows reports a device change before searching, and again:
#: the scanning service takes a moment to take a new device in.
SETTLE = (2, 8)
NONE_FOUND = (
    "No flatbed scanner found. Check that it is switched on and connected, or "
    "that it has joined this Wi-Fi network; Scanners, Windows Printers and "
    "scanners shows whether Windows can see it. Scan is watching and will switch "
    "back when one appears."
)


def flatbed_label(devices, failed=False):
    """The flatbed choice's words for what discovery found."""
    if failed or not devices:
        return "Flatbed scanner: none found, Scan is watching"
    if len(devices) == 1:
        return f"Flatbed scanner: {devices[0][0]}"
    return f"Flatbed scanner: {len(devices)} found, choose one below"


class SourceGroup:
    """The Get pages from group, F5's route through it, and the quiet watch."""

    def __init__(self, frame, panel, layout):
        self.frame = frame
        self.box = wx.StaticBox(panel, label="Get pages from")
        sizer = wx.StaticBoxSizer(self.box, wx.HORIZONTAL)
        self.buttons = {}
        for index, (key, label, _row) in enumerate(SOURCES):
            # No access keys: the menu bar and the window hold most letters
            # (GATE-14); Tab and F6 arrive, and the arrows move within the group.
            button = wx.RadioButton(self.box, label=label, style=wx.RB_GROUP if index == 0 else 0)
            button.SetHelpText(HELP[key] + " F5 gets the next page from the chosen one.")
            button.Bind(wx.EVT_RADIOBUTTON, lambda _e, k=key: self.chosen(k))
            sizer.Add(button, 0, wx.ALL, 5)
            describe_group(sizer, button)  # says "Get pages from" with any reader (GATE-GROUP)
            self.buttons[key] = button
        layout.Add(sizer, 0, wx.EXPAND | wx.ALL, 5)
        saved = getattr(frame.options, "source", "flatbed")
        self.choice = saved if saved in self.buttons else "flatbed"
        self.buttons[self.choice].SetValue(True)
        self.moved = False  # Scan, not the listener, moved the choice off the flatbed
        self.none = False
        self.looking = False
        self.pending = False  # Windows reported a change while Scan was not in front
        self.later = []  # the settle looks waiting to run
        # Windows' thread pool calls back; hand over to the UI thread and return.
        self.watcher = DeviceWatch(lambda _arrived: wx.CallAfter(self.changed))
        self.watcher.start()
        self.box.Bind(wx.EVT_WINDOW_DESTROY, self.gone)
        frame.Bind(wx.EVT_ACTIVATE, self.activated)
        wx.CallAfter(self.show_list)  # the list is built just after the group

    # -- the choice ------------------------------------------------------------------

    def chosen(self, key):
        """The listener picked *key*: keep it. The reader already says which."""
        self.choice = key
        self.moved = False
        self.keep()
        self.show_list()
        update = getattr(self.frame, "update", None)
        if callable(update):
            update()

    def select(self, key):
        self.choice = key
        self.buttons[key].SetValue(True)
        self.show_list()

    def show_list(self):
        """The Flatbed scanner list and its label, only while the flatbed is chosen."""
        scanners = getattr(self.frame, "scanners", None)
        if scanners is None or getattr(self.frame, "closed", False):
            return
        wanted = self.choice == "flatbed"
        if scanners.IsShown() == wanted:
            return
        lost = not wanted and wx.Window.FindFocus() is scanners
        label = scanners.GetPrevSibling()
        for window in (label, scanners):
            if window is not None:
                window.Show(wanted)
        if lost:  # never leave the focus on a control that just went
            self.buttons[self.choice].SetFocus()
        scanners.GetParent().Layout()

    def keep(self):
        frame = self.frame
        frame.options = replace(frame.options, source=self.choice)
        try:
            if getattr(frame, "options_path", None) is not None:
                frame.options.save(frame.options_path)
        except OSError:
            pass  # still chosen until Scan closes

    def area(self):
        """F6's stop in the group: the chosen button, as Tab would arrive."""
        return self.buttons[self.choice]

    def holds(self, window):
        return window is not None and window.GetParent() is self.box

    def go(self, recognize):
        """F5 for a source other than the flatbed: True when it was handled here."""
        row = dict((key, row) for key, _label, row in SOURCES)[self.choice]
        if not row:
            return False
        frame = self.frame
        found = frame.feature_rows().get(row)
        if found is None:
            return False
        frame.run_or_explain(row, found[1])
        return True

    # -- what discovery found --------------------------------------------------------

    def flatbed_count(self, devices):
        self.none = not devices
        self.buttons["flatbed"].SetLabel(flatbed_label(devices))
        self.box.GetParent().Layout()

    def found(self, devices, failed, message):
        """After a search: name the flatbed, move off or back, and watch or stop.

        Returns the sentence to say, *message* with what the group did added.
        """
        none = failed is not None or not devices
        self.buttons["flatbed"].SetLabel(flatbed_label(devices, failed is not None))
        self.box.GetParent().Layout()
        self.none = none
        if none:
            message = NONE_FOUND if failed is None else message
            if self.choice == "flatbed":
                focus = wx.Window.FindFocus()
                focused = self.holds(focus) or focus is getattr(self.frame, "scanners", None)
                self.select("camera")
                if focused:  # the reader then says "Camera, checked", once
                    self.buttons["camera"].SetFocus()
                self.moved = True
                message += " F5 uses the camera for now."
            return message
        if self.moved and self.choice != "flatbed":
            self.select("flatbed")
            self.moved = False
            return "Scanner found, and F5 scans with it again. " + message
        if self.choice != "flatbed":
            source = self.buttons[self.choice].GetLabel()
            names = devices[0][0] if len(devices) == 1 else f"{len(devices)} scanners"
            return (
                f"Scanner ready: {names}. F5 still uses {source}; choose Flatbed "
                "scanner in Get pages from to scan with it."
            )
        return message

    # -- the watch ------------------------------------------------------------------

    def changed(self):
        """Windows says a scanner came or went: look soon, if Scan is in front."""
        if getattr(self.frame, "closed", False):
            return
        if not self.frame.IsActive():
            self.pending = True  # looked at when you come back
            return
        for waiting in self.later:
            waiting.Stop()
        self.later = [wx.CallLater(seconds * 1000, self.look) for seconds in SETTLE]

    def activated(self, event):
        event.Skip()
        if event.GetActive() and (self.pending or self.none):
            self.pending = False
            wx.CallAfter(self.look)  # back in Scan: one look

    def look(self):
        """One silent search; a different set of scanners runs the ordinary one."""
        frame = self.frame
        if self.looking or getattr(frame, "closed", False):
            return
        if not frame.IsActive():
            self.pending = True
            return
        if frame.busy:  # never during a scan: try once more when it is likely done
            self.later = [wx.CallLater(SETTLE[-1] * 1000, self.look)]
            return
        self.looking = True
        frame.worker(discover_flatbeds, self.looked)

    def looked(self, result):
        self.looking = False
        if result.exception() is not None:
            return  # said nothing then, and says nothing now
        now = sorted(tuple(device[1:]) for device in result.result())
        known = sorted(
            tuple(device[1:]) for device in self.frame.devices if not twain.is_twain(*device[1:])
        )
        if now != known:
            self.frame.refresh(quiet=True)  # chooses, names, says so

    def gone(self, event):
        event.Skip()
        if event.GetEventObject() is self.box:
            self.stop()

    def stop(self):
        for waiting in self.later:
            waiting.Stop()
        self.later = []
        self.watcher.stop()

    # -- Windows' own list -----------------------------------------------------------

    def open_printers(self):
        try:
            os.startfile("ms-settings:printers")  # noqa: S606 - a fixed Settings page
        except OSError:
            self.frame.say(
                "Windows Settings did not open. Open Settings, then Bluetooth and "
                "devices, then Printers and scanners."
            )
