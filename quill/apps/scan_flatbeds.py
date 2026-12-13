"""TWAIN rows beside the ordinary WIA (PageScan) flatbed search, never in its way.

``ScanWindow.refresh`` still owns the WIA answer and every rule Scan 1.0 shipped
with: a lone scanner is chosen and becomes the default, a saved default is
reselected, no scanner moves F5 to the camera, and F5 with nothing chosen scans
once one is found. This module only adds the optional TWAIN probe, which runs in
its own child process and may answer before or after WIA:

* WIA rows always come first, so their positions never move when TWAIN rows
  arrive, and the picker is appended to rather than rebuilt (no focus change).
* A TWAIN source is never chosen automatically. It is chosen only when it is the
  one you chose before (or your saved default) and it is still there.
* While that remembered TWAIN source has not answered yet, the lone-scanner rule
  waits, so a slow probe cannot quietly move F5 onto a different scanner.
"""

import threading
from collections import Counter

from quill.io.scanning import twain
from quill.io.scanning.preferences import find_source

NOT_FOUND = -1  # wx.NOT_FOUND, without importing wx into this helper


def choices(wia, extra):
    # TWAIN identity is a driver identity. Neither interface exposes a shared
    # physical key here. Never equate a model name with a single physical unit.
    rows = [*wia, *extra]
    names = Counter(row[0].casefold() for row in rows)
    seen = Counter()
    result = []
    for name, device, source in rows:
        if names[name.casefold()] > 1:
            kind = "TWAIN" if twain.is_twain(device, source) else "WIA"
            label = f"{name} ({kind})"
            seen[label.casefold()] += 1
            number = seen[label.casefold()]
            name = label if number == 1 else f"{label} {number}"
        result.append((name, device, source))
    return result


def _count(rows):
    return "1 TWAIN scanner" if len(rows) == 1 else f"{len(rows)} TWAIN scanners"


class FlatbedSearch:
    def __init__(self, frame, post):
        self.frame = frame
        self.post = post
        self.stop = threading.Event()
        self.wanted = None
        self.quiet = False
        self.pending = False
        self.primary = None  # the WIA rows, once the ordinary search has answered
        self.extra = []
        self.problem = ""

    def cancel(self):
        self.stop.set()

    def start(self, wanted, quiet=False):
        """Begin the optional probe beside a WIA search that is starting now."""
        self.cancel()
        self.stop = stop = threading.Event()
        self.wanted = wanted
        self.quiet = quiet
        self.pending = True
        self.primary = None
        self.extra = []
        self.problem = ""

        def probe():
            try:
                rows, problem = twain.discover(stop)
            except Exception:  # noqa: BLE001 - the probe is optional; WIA carries on
                rows, problem = [], twain.FAILED
            if not stop.is_set():
                self.post(self.arrived, stop, rows, problem)

        # Not a daemon: discover() reaps its child within six seconds, and a
        # daemon thread could leave the child running when Scan exits.
        threading.Thread(target=probe, name="TWAIN discovery", daemon=False).start()

    def holds(self, wanted):
        """True while *wanted* is a TWAIN source the probe has not answered for."""
        return self.pending and wanted is not None and twain.is_twain(*wanted)

    def merge(self, wia):
        """The list to show once WIA answers: its rows first, then any TWAIN rows."""
        self.primary = list(wia)
        return choices(self.primary, self.extra)

    def note(self):
        """What a finished WIA search adds when TWAIN already answered."""
        if self.extra:
            return f"{_count(self.extra)} also found."
        if self.problem and self.problem != twain.MISSING:
            return self.problem
        return ""

    def arrived(self, stop, rows, problem):
        frame = self.frame
        if stop.is_set() or frame.closed:
            return
        self.pending = False
        self.extra, self.problem = rows, problem
        if self.primary is not None:  # otherwise the WIA answer merges them
            self.late()

    def summary(self, rows, index):
        """Say what TWAIN added, which row is chosen, and what to press."""
        message = f"{_count(self.extra)} {'also ' if self.primary else ''}found."
        if index != NOT_FOUND:
            message += f" Selected {rows[index][0]}."
        else:
            message += " Choose a scanner with Alt+C, then press F5."
        if self.problem:
            message += " " + self.problem
        return message

    def late(self):
        """TWAIN answered after WIA: append, and never move focus or a choice."""
        frame = self.frame
        picker = frame.scanners
        rows = choices(self.primary, self.extra)
        for i, (label, *_) in enumerate(rows):
            if i >= picker.GetCount():
                picker.Append(label)
            elif label != frame.devices[i][0]:
                picker.SetString(i, label)
        frame.devices = rows
        index = picker.GetSelection()
        held = index == NOT_FOUND and self.wanted is not None and twain.is_twain(*self.wanted)
        if index == NOT_FOUND and self.wanted is not None:
            index = find_source(rows, self.wanted)
            if index != NOT_FOUND:
                picker.SetSelection(index)
                held = False
        if self.extra:
            message = self.summary(rows, index)
            if held:
                message = "Your TWAIN scanner was not found. " + message
        elif held:
            # Never chosen for you instead: a vanished TWAIN source needs a new choice.
            message = (
                "Your TWAIN scanner was not found. Choose a scanner with Alt+C, then press F5."
            )
        elif self.problem and self.problem != twain.MISSING and not self.quiet:
            message = self.problem
        else:
            return
        if not self.primary and (self.extra or held):
            # WIA found nothing, so TWAIN's answer decides the flatbed choice: the
            # same move to the camera, or back, that a WIA answer makes.
            message = frame.source.found(rows, None, message)
        elif self.extra:
            frame.source.flatbed_count(rows)
        frame.say(message)


def scanners_found_message(names):
    """What a finished search says: how many flatbeds, and which one when there is one."""
    if not names:
        # "and", not "&": this text also lands on a status cell that reads "&" as a key marker.
        return "No flatbed scanner found. Check power, then Windows Printers and scanners."
    if len(names) == 1:
        return f"1 flatbed scanner found and selected: {names[0]}. Press F5 to scan."
    return f"{len(names)} flatbed scanners found. Choose one in Flatbed scanner, then press F5."
