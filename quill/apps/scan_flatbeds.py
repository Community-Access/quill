"""Windows flatbed picker. WIA is usable without waiting for the optional probe."""

import threading
from collections import Counter

from quill.io.scanning import twain
from quill.io.scanning.preferences import find_source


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


class FlatbedSearch:
    def __init__(self, frame, post, wia):
        self.frame = frame
        self.post = post
        self.wia = wia
        self.stop = threading.Event()
        self.wanted = None

    def cancel(self):
        self.stop.set()

    def selected(self):
        index = self.frame.scanners.GetSelection()
        if 0 <= index < len(self.frame.devices):
            return self.frame.devices[index][1:]
        return None

    def refresh(self, quiet=False):
        frame = self.frame
        self.cancel()
        self.stop = stop = threading.Event()
        self.wanted = self.selected() or self.wanted or frame.preferred
        frame.busy = True
        if not quiet:
            frame.say("Finding flatbed scanners.")
        self.pending = True
        self.primary = None
        self.extra = []
        self.problem = ""

        def optional():
            rows, problem = twain.discover(stop)
            if not stop.is_set():
                self.post(arrived, rows, problem)

        def arrived(rows, problem):
            if stop.is_set() or frame.closed:
                return
            self.pending = False
            self.extra, self.problem = rows, problem
            if self.primary is not None:
                self.display(late=True)

        def found(result):
            if stop.is_set() or frame.closed:
                return
            frame.busy = False
            self.failed = result.exception() is not None
            self.primary = [] if self.failed else result.result()
            self.display(late=False)

        threading.Thread(target=optional, name="TWAIN discovery", daemon=False).start()
        frame.worker(self.wia, found)

    def display(self, *, late):
        frame = self.frame
        picker = frame.scanners
        self.wanted = self.selected() or self.wanted
        rows = choices(self.primary, self.extra)
        index = find_source(rows, self.wanted)
        if late:
            # Append without rebuilding the native choice or moving focus.
            for i, (label, *_) in enumerate(rows):
                if i >= len(frame.devices):
                    picker.Append(label)
                elif label != frame.devices[i][0]:
                    picker.SetString(i, label)
        else:
            picker.SetItems([row[0] for row in rows])
        frame.devices = rows
        if picker.GetSelection() != index:
            picker.SetSelection(index)
        frame.source.flatbed_count(rows)
        if frame.busy or (late and not self.extra and rows and self.problem in ("", twain.MISSING)):
            return
        if not rows:
            message = "No flatbed scanner found. Check the connection and press F4."
        else:
            message = (
                "1 flatbed scanner found."
                if len(rows) == 1
                else f"{len(rows)} flatbed scanners found."
            )
            if index >= 0:
                message += f" Selected {rows[index][0]}."
            else:
                message += " Choose a scanner with Alt+C, then press F5."
        if self.failed:
            message += " Windows scanner discovery failed."
        if self.pending and not rows:
            message = "Still looking for TWAIN scanners."
        elif self.problem:
            message += " " + self.problem
        if frame.first_model_note:
            message += " " + frame.first_model_note
            frame.first_model_note = ""
        frame.say(message)
