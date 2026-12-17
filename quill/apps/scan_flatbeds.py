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

import re
import threading
from collections import Counter

from quill.io.scanning import twain
from quill.io.scanning.preferences import find_source

NOT_FOUND = -1  # wx.NOT_FOUND, without importing wx into this helper


#: Windows numbers a second (third...) installation of the same model: the
#: scanner plugged into another USB port, or its driver installed again, is
#: named "EPSON Perfection V600 #2", and some drivers write it with no space
#: ("V600#3"). The number counts installations, not scanners.
INSTANCE = re.compile(r"\s*#\s*\d+\s*$")
#: What each row says about the way Scan reaches it.
WIA_WORDS = "Windows scanning, WIA"
TWAIN_WORDS = "TWAIN driver"
RECOMMENDED = "recommended"


def model(name):
    """The model a row names, without Windows' installation number."""
    return INSTANCE.sub("", name).strip().casefold()


def interface_words(device, source):
    """How Scan reaches a listed scanner, in the words the list uses."""
    return TWAIN_WORDS if twain.is_twain(device, source) else WIA_WORDS


def choices(wia, extra):
    """The Flatbed scanner list: WIA rows first, then TWAIN rows, each made plain.

    The same scanner can be listed once for each driver it has: Windows
    scanning (WIA) and the maker's TWAIN driver. Neither tells Scan which
    physical scanner it is, so two rows are never merged by name (two of the
    same model on one desk are real); only a row listed twice over is dropped.
    Once there is anything to tell apart (any TWAIN row, or one model listed
    twice), every row says its interface, and a WIA row whose model also has a
    TWAIN row says it is the recommended one: it is the way Scan is tested.
    Windows' "#3" is left off a name when it is the only row of that model and
    interface, because it is the part that made one scanner look like two.
    """
    rows, seen_ids = [], set()
    for row in [*wia, *extra]:
        if (row[1], row[2]) not in seen_ids:
            seen_ids.add((row[1], row[2]))
            rows.append(row)
    has_twain = any(twain.is_twain(device, source) for _name, device, source in rows)
    models = Counter(model(name) for name, *_ in rows)
    per_interface = Counter(
        (model(name), twain.is_twain(device, source)) for name, device, source in rows
    )
    if not has_twain and all(count == 1 for count in models.values()):
        # Nothing to tell apart: the names alone, without Windows' "#3".
        return [(INSTANCE.sub("", name).strip() or name, *rest) for name, *rest in rows]
    twain_models = {model(name) for name, device, source in rows if twain.is_twain(device, source)}
    labels = []
    for name, device, source in rows:
        key = model(name)
        is_twain = twain.is_twain(device, source)
        shown = name
        if per_interface[(key, is_twain)] == 1:
            shown = INSTANCE.sub("", name).strip() or name
        words = interface_words(device, source)
        if not is_twain and key in twain_models and per_interface[(key, False)] == 1:
            words += ", " + RECOMMENDED
        labels.append(f"{shown} ({words})")
    counts = Counter(label.casefold() for label in labels)
    numbered = Counter()
    result = []
    for label, (_name, device, source) in zip(labels, rows, strict=True):
        if counts[label.casefold()] > 1:  # identical names on one interface: number them
            numbered[label.casefold()] += 1
            label = f"{label} {numbered[label.casefold()]}"
        result.append((label, device, source))
    return result


def twain_switched(frame, on):
    """Apply Also list TWAIN drivers to the list at once; what to add to the toggle's sentence.

    Off stops a probe still running and takes the TWAIN rows out now, so no
    TWAIN driver is started again until the option is back on. On only says
    how to look: a search is the person's to start (F4), never a surprise.
    """
    search = getattr(frame, "flatbed_search", None)
    if search is None:
        return ""
    search.cancel()
    search.pending = False
    search.extra, search.problem = [], ""
    if on or frame.busy:
        return ""
    picker = frame.scanners
    index = picker.GetSelection()
    chosen = frame.devices[index][1:] if 0 <= index < len(frame.devices) else None
    if search.primary is not None:
        wia = list(search.primary)
    else:
        wia = [row for row in frame.devices if not twain.is_twain(*row[1:])]
    rows = choices(wia, [])
    if [row[0] for row in rows] == [row[0] for row in frame.devices]:
        return ""
    frame.devices = rows
    picker.SetItems([row[0] for row in rows])
    position = find_source(rows, chosen) if chosen is not None else NOT_FOUND
    picker.SetSelection(position)
    if chosen is not None and position == NOT_FOUND:
        return " The TWAIN scanner you had chosen is gone from the list. Choose another with Alt+C."
    return ""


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
