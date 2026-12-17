"""F5 does the right thing (qs.md Part 4, item 2)."""

from types import SimpleNamespace

import wx

from quill.apps import scan_go


class Scanners:
    def __init__(self, count=0, chosen=wx.NOT_FOUND):
        self.count, self.chosen = count, chosen

    def GetSelection(self):  # noqa: N802 - wx's name
        return self.chosen

    def GetCount(self):  # noqa: N802
        return self.count


class Window(scan_go.ScanGo):
    def __init__(self, scanners, book=False, busy=False):
        self.scanners = scanners
        self.options = SimpleNamespace(book_mode=book)
        self.busy = busy
        self.said, self.scans, self.feeds, self.refreshed = [], [], [], []

    def say(self, text):
        self.said.append(text)

    def scan(self, recognize, book=False):
        self.scans.append((recognize, book))

    def start_feeder(self, feeder, duplex):
        self.feeds.append((feeder.name, duplex))

    def refresh(self, then=None):
        self.refreshed.append(then)

    def update(self):
        pass


def test_a_chosen_flatbed_scans():
    window = Window(Scanners(1, 0))
    window.go(True)
    assert window.scans == [(True, False)] and window.said == []


def test_no_scanner_yet_looks_for_one_and_scans_once_found():
    window = Window(Scanners(0))
    window.go(False)
    assert window.said == ["No scanner yet. Looking for one now; Scan will scan when one is found."]
    (then,) = window.refreshed
    then()
    assert window.scans == [(False, False)]


def test_scanners_listed_but_none_chosen_says_where_to_choose():
    window = Window(Scanners(2))
    window.go(True)
    assert window.said == ["Choose a scanner in Flatbed scanner, Alt+C, then press F5."]
    assert window.scans == [] and window.refreshed == []


def test_book_mode_scans_the_next_book_page():
    window = Window(Scanners(1, 0), book=True)
    window.go(True)
    assert window.scans == [(True, True)]


def test_the_feeder_last_chosen_runs_again_until_a_flatbed_is_chosen():
    window = Window(Scanners(1, 0))
    window.feeder_route = (SimpleNamespace(name="Brother feeder"), True)
    window.go(True)
    assert window.feeds == [("Brother feeder", True)] and window.busy
    assert window.said == ["Scanning every sheet in Brother feeder again."]
    window.busy = False
    window.flatbed_chosen()
    assert window.feeder_route is None and window.said[-1] == "F5 scans from the flatbed again."
    window.go(True)
    assert window.scans == [(True, False)]


def test_nothing_starts_while_busy():
    window = Window(Scanners(1, 0), busy=True)
    window.go(True)
    assert window.scans == [] and window.said == []
