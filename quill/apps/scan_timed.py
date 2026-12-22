"""Optional, sequential flatbed capture using Scan's ordinary acquisition path."""

import wx

from quill.io.scanning.session import MAX_PAGES
from quill.ui.dialog_contract import show_modal_dialog


class TimedFlatbed:
    def __init__(self, frame, delay, source, recognize):
        self.frame = frame
        self.delay = delay
        self.source = source
        self.recognize = recognize
        self.pages = frame.pages
        self.remaining = delay
        self.timer = None
        self.active = True
        self.capturing = False
        self.record = None
        self.issue = False

    def stop(self):
        self.active = False
        if self.timer is not None:
            self.timer.Stop()
            self.timer = None

    def schedule(self):
        self.timer = wx.CallLater(1000, self.tick)

    def tick(self):
        self.timer = None
        frame = self.frame
        if not self.active or frame.closed:
            return
        index = frame.scanners.GetSelection()
        if (
            frame.busy
            or frame.pages is not self.pages
            or not 0 <= index < len(frame.devices)
            or frame.devices[index][1:] != self.source
            or any(isinstance(w, wx.Dialog) and w.IsModal() for w in wx.GetTopLevelWindows())
        ):
            self.stop()
            frame.say("Timed scanning stopped because Scan or the scanner selection changed.")
            return
        if len(frame.pages) >= MAX_PAGES:
            self.stop()
            frame.say(f"Timed scanning stopped at the {MAX_PAGES}-page limit.")
            return
        self.remaining -= 1
        if self.remaining:
            if self.remaining <= 3:
                frame.say(f"Next flatbed scan in {self.remaining}. Escape stops timed scanning.")
            self.schedule()
            return
        self.capturing = True
        self.record = None
        self.issue = False
        frame.scan(self.recognize, timed=True)

    def finished(self, message):
        if not self.active or not self.capturing:
            return
        self.capturing = False
        frame = self.frame
        record = self.record
        if (
            self.issue
            or record is None
            or not any(page is record for page in frame.pages)
            or getattr(record, "problem", "")
        ):
            self.stop()
            frame.say(f"{message} Timed scanning stopped; check the scan or reading.")
            return
        if len(frame.pages) >= MAX_PAGES:
            self.stop()
            frame.say(f"{message} Timed scanning stopped at the {MAX_PAGES}-page limit.")
            return
        self.remaining = self.delay
        self.schedule()


class TimedScanCommands:
    timed_flatbed = None

    def start_timed_flatbed(self, delay=None, recognize=None):
        if self.busy or (self.timed_flatbed and self.timed_flatbed.active):
            self.say("Stop the current operation before starting timed scanning.")
            return
        index = self.scanners.GetSelection()
        if not 0 <= index < len(self.devices):
            self.say("Choose a flatbed scanner first.")
            return
        if len(self.pages) >= MAX_PAGES:
            self.say(f"This session already has its {MAX_PAGES} pages.")
            return
        source = self.devices[index][1:]
        if delay is None:
            with wx.NumberEntryDialog(
                self,
                "Wait this many seconds before each flatbed scan. Escape stops the sequence.",
                "Delay in seconds:",
                "Timed flatbed scanning",
                10,
                2,
                300,
            ) as dialog:
                if show_modal_dialog(dialog, "Timed flatbed scanning") != wx.ID_OK:
                    return
                delay = dialog.GetValue()
        if not 2 <= delay <= 300:
            self.say("Timed scan delay must be from 2 to 300 seconds.")
            return
        index = self.scanners.GetSelection()
        if (
            self.busy
            or self.closed
            or not 0 <= index < len(self.devices)
            or self.devices[index][1:] != source
            or len(self.pages) >= MAX_PAGES
        ):
            self.say("Timed scanning was not started. Check the scanner and try again.")
            return
        self.timed_flatbed = TimedFlatbed(
            self,
            delay,
            source,
            self.options.read_after_scan if recognize is None else recognize,
        )
        self.timed_flatbed.schedule()
        self.say(
            f"Timed flatbed scanning starts in {delay} seconds. "
            "Escape or most menu commands stop it."
        )

    def stop_timed_flatbed(self, announce=True):
        timed = self.timed_flatbed
        if timed is None or not timed.active:
            return False
        timed.stop()
        if announce:
            self.say("Timed scanning stopped. Captured pages are kept.")
        return True
