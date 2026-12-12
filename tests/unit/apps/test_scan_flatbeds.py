"""Exercise Scan's F4 and F5 handlers and spooler without using a real device."""

import io
import queue
import threading
from concurrent.futures import Future
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.apps import scan as scan_app
from quill.apps.scan_flatbeds import FlatbedSearch
from quill.io.scanning import twain

WIA = ("Scanner", "wia-id", "flatbed")
OTHER = ("Another", "wia-other", "flatbed")
TWAIN = ("Scanner", "twain:" + "f" * 64, twain.SOURCE)


class Picker:
    index = -1

    def GetSelection(self):
        return self.index

    def SetSelection(self, index):
        self.index = index

    def SetItems(self, items):
        self.items = items
        self.index = -1

    def SetString(self, index, label):
        self.items[index] = label

    def Append(self, label):
        self.items.append(label)

    def GetCount(self):
        return len(self.items)


class Frame:
    refresh = scan_app.ScanWindow.refresh
    scan = scan_app.ScanWindow.scan
    go = scan_app.ScanWindow.go
    say_no_scanner = scan_app.ScanWindow.say_no_scanner
    acquired = scan_app.ScanWindow.acquired
    finish = scan_app.ScanWindow.finish
    preferred = current = feeder_route = None
    first_model_note = ""
    busy = closed = False

    def worker(self, task, callback):
        result = Future()
        result.set_result(task())
        callback(result)


@pytest.fixture
def frame(monkeypatch, tmp_path):
    f = Frame()
    f.devices, f.pages, f.messages = [], [], []
    f.say = f.hold_or_say = f.messages.append
    f.scanners = Picker()
    f.source = SimpleNamespace(flatbed_count=lambda rows: None, go=lambda _: False)
    f.options = SimpleNamespace(book_mode=False)
    f.cue = lambda _: None
    f.update = lambda: None
    f.new_capture_record = lambda: SimpleNamespace(image=tmp_path / "new.png")
    f.page_list = SimpleNamespace(Append=lambda _: None)
    f.select_page = lambda index: None
    f.wia = [WIA]
    pending = queue.Queue()

    def post(callback, *args):
        pending.put(lambda: callback(*args))

    f.take_event = lambda: pending.get(timeout=3)
    f.next_event = lambda: f.take_event()()
    f.flatbed_search = FlatbedSearch(f, post, lambda: f.wia)
    monkeypatch.setattr(scan_app.wx, "CallAfter", post)
    monkeypatch.setattr(twain, "discover", lambda stop: ([TWAIN], ""))
    return f


def test_f4_late_arrival_wia_usable_and_same_name_preserved(frame, monkeypatch):
    gate = threading.Event()

    def discover(stop):
        assert gate.wait(3)
        return [TWAIN], ""

    monkeypatch.setattr(twain, "discover", discover)
    frame.refresh()
    assert not frame.busy and frame.devices == [WIA]
    assert frame.scanners.GetSelection() == -1
    frame.scanners.SetSelection(0)
    gate.set()
    frame.next_event()
    assert frame.scanners.items == ["Scanner (WIA)", "Scanner (TWAIN)"]
    assert frame.scanners.GetSelection() == 0
    calls = []
    monkeypatch.setattr(scan_app, "start_flatbed", lambda *args: calls.append(args[:2]))
    frame.go(False)
    assert calls == [WIA[1:]]


def test_f4_f5_twain_exact_selection_to_saved_page(frame, monkeypatch):
    frame.refresh()
    frame.next_event()
    frame.scanners.SetSelection(1)
    frame.refresh()
    assert frame.scanners.GetSelection() == -1
    frame.next_event()
    assert frame.scanners.GetSelection() == 1
    output = io.BytesIO()
    Image.new("L", (2, 5), color=42).save(output, "PNG")
    keys = []

    def acquire(key, *_):
        keys.append(key)
        return output.getvalue()

    monkeypatch.setattr(twain, "_run", acquire)
    frame.go(False)
    frame.next_event()
    assert keys == ["f" * 64]
    assert frame.pages[0].image.read_bytes() == output.getvalue()
    assert not frame.busy and frame.unsaved


def test_new_choice_while_probe_runs_wins(frame):
    frame.preferred = TWAIN[1:]
    frame.refresh()
    frame.scanners.SetSelection(0)
    frame.next_event()
    assert frame.scanners.GetSelection() == 0


def test_missing_selection_and_stale_result_never_switch_device(frame, monkeypatch):
    frame.refresh()
    stale = frame.take_event()
    frame.scanners.SetSelection(0)
    frame.wia = [OTHER]
    monkeypatch.setattr(twain, "discover", lambda stop: ([], twain.MISSING))
    frame.refresh()
    frame.next_event()
    stale()
    assert frame.devices == [OTHER] and frame.scanners.GetSelection() == -1
    frame.go(False)
    assert "Choose" in frame.messages[-1]
    assert not frame.pages


def test_close_ignores_pending_result(frame):
    frame.refresh()
    frame.closed = True
    frame.next_event()
    assert frame.devices == [WIA]


@pytest.mark.skipif(scan_app.wx.Platform != "__WXMSW__", reason="Windows native picker")
def test_native_choice_keeps_focus_and_selection(frame, wx_session_app):
    wx = scan_app.wx
    window = wx.Frame(None)
    try:
        picker = frame.scanners = wx.Choice(window)
        window.Show()
        picker.SetFocus()
        frame.refresh()
        picker.SetSelection(0)
        before = wx.Window.FindFocus()
        frame.next_event()
        assert picker.GetStrings() == ["Scanner (WIA)", "Scanner (TWAIN)"]
        assert picker.GetSelection() == 0
        assert wx.Window.FindFocus() is before
    finally:
        window.Destroy()
