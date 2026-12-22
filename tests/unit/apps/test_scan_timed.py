"""Timed scanning exercises the real acquisition path with a simulated scanner."""

from concurrent.futures import Future
from contextlib import contextmanager
from importlib import import_module
from types import SimpleNamespace

import pytest
import wx

from quill.apps import scan_timed

scan_app = import_module("quill.apps.scan")


class Clock:
    def __init__(self):
        self.calls = []

    def later(self, _delay, fn):
        call = SimpleNamespace(fn=fn, stopped=False)
        call.Stop = lambda: setattr(call, "stopped", True)
        self.calls.append(call)
        return call

    def tick(self):
        call = self.calls.pop(0)
        if not call.stopped:
            call.fn()


class Window(scan_timed.TimedScanCommands):
    scan = scan_app.ScanWindow.scan
    acquired = scan_app.ScanWindow.acquired
    finish = scan_app.ScanWindow.finish
    cancel = scan_app.ScanWindow.cancel
    window_destroyed = scan_app.ScanWindow.window_destroyed

    def __init__(self):
        self.devices = [("Flatbed", "device", "source")]
        self.scanners = SimpleNamespace(GetSelection=lambda: self.selection)
        self.selection = 0
        self.pages = []
        self.current = None
        self.busy = self.closed = False
        self.handle = self.ocr_cancel = None
        self.options = SimpleNamespace(read_after_scan=True)
        self.page_list = SimpleNamespace(Append=lambda _text: None)
        self.messages, self.tasks = [], []
        self.timed_flatbed = None

    def say(self, text):
        self.messages.append(text)

    hold_or_say = say

    def update(self):
        pass

    def cue(self, _event):
        pass

    def worker(self, task, callback):
        self.tasks.append((task, callback))

    def run_worker(self):
        task, callback = self.tasks.pop(0)
        result = Future()
        try:
            result.set_result(task())
        except Exception as error:
            result.set_exception(error)
        callback(result)

    def new_capture_record(self):
        return SimpleNamespace(image="image", problem="")

    def select_page(self, index):
        self.current = self.pages[index]

    def recognize_page(self, record, book=False):
        def finish_read():
            return None

        self.worker(finish_read, lambda result: self.finish("Reading complete."))


@pytest.fixture
def setup(monkeypatch, wx_call_after):
    wx_call_after()
    clock = Clock()
    monkeypatch.setattr(wx, "CallLater", clock.later)
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    monkeypatch.setattr(scan_app, "flatbed_source", lambda *_args: "flatbed")
    handles = []

    def start(_device, _source, callback):
        handle = SimpleNamespace(callback=callback, cancelled=False)
        handle.cancel = lambda: setattr(handle, "cancelled", True)
        handles.append(handle)
        return handle

    @contextmanager
    def output(*_args, **_kwargs):
        yield SimpleNamespace(write_bytes=lambda _data: None)

    monkeypatch.setattr(scan_app, "start_flatbed", start)
    monkeypatch.setattr(scan_app, "atomic_output", output)
    window = Window()
    timed = scan_timed.TimedFlatbed(window, 2, window.devices[0][1:], True)
    window.timed_flatbed = timed
    timed.schedule()
    return window, timed, clock, handles


def capture(window, clock, handles):
    clock.tick()
    clock.tick()
    assert len(handles) == 1 and window.busy


def test_waits_for_capture_storage_and_reading_before_counting_again(setup):
    window, timed, clock, handles = setup
    capture(window, clock, handles)
    assert not clock.calls
    handles[0].callback(SimpleNamespace(to_png=lambda: b"image"), "")
    assert not clock.calls and not window.pages
    window.run_worker()
    assert len(window.pages) == 1 and not clock.calls
    window.run_worker()
    assert len(clock.calls) == 1 and timed.active
    clock.tick()
    assert len(handles) == 1
    clock.tick()
    assert len(handles) == 2


def test_escape_stops_countdown_and_cancels_inflight_scan(setup):
    window, timed, clock, handles = setup
    capture(window, clock, handles)
    window.cancel()
    assert handles[0].cancelled and not timed.active
    handles[0].callback(None, "Cancelled.")
    assert not clock.calls and not window.pages


@pytest.mark.parametrize("failure", ["disconnect", "partial", "storage", "reading"])
def test_failures_stop_without_losing_any_captured_page(setup, failure):
    window, timed, clock, handles = setup
    capture(window, clock, handles)
    if failure == "disconnect":
        handles[0].callback(None, "Scanner disconnected.")
    else:
        handles[0].callback(
            SimpleNamespace(to_png=lambda: b"image"),
            "Scanner error." if failure == "partial" else "",
        )
        if failure == "storage":
            task, callback = window.tasks.pop()
            result = Future()
            result.set_exception(OSError("disk"))
            callback(result)
        else:
            window.run_worker()
            if failure == "reading":
                window.pages[0].problem = "OCR failed."
                window.run_worker()
    assert not timed.active and not clock.calls
    assert len(window.pages) == (1 if failure in ("partial", "reading") else 0)
    assert "Timed scanning stopped" in window.messages[-1]


@pytest.mark.parametrize("change", ["busy", "scanner", "session", "closed", "limit"])
def test_countdown_stops_on_unsafe_state(setup, monkeypatch, change):
    window, timed, clock, handles = setup
    if change == "busy":
        window.busy = True
    elif change == "scanner":
        window.selection = -1
    elif change == "session":
        window.pages = []
    elif change == "closed":
        window.closed = True
    else:
        monkeypatch.setattr(scan_timed, "MAX_PAGES", 1)
        window.pages.append(object())
    clock.tick()
    assert not handles and not clock.calls
    if change != "closed":
        assert not timed.active


def test_stop_during_storage_keeps_page_without_scheduling_next(setup):
    window, timed, clock, handles = setup
    capture(window, clock, handles)
    handles[0].callback(SimpleNamespace(to_png=lambda: b"image"), "")
    window.cancel()
    window.run_worker()
    window.run_worker()
    assert len(window.pages) == 1 and not timed.active and not clock.calls


def test_last_available_page_is_retained_and_sequence_stops(setup, monkeypatch):
    window, timed, clock, handles = setup
    monkeypatch.setattr(scan_timed, "MAX_PAGES", 1)
    timed.recognize = False
    capture(window, clock, handles)
    handles[0].callback(SimpleNamespace(to_png=lambda: b"image"), "")
    window.run_worker()
    assert len(window.pages) == 1 and not timed.active and not clock.calls
    assert "page limit" in window.messages[-1]


def test_scanner_start_failure_stops_sequence(setup, monkeypatch):
    window, timed, clock, handles = setup

    def fail(*_args):
        raise OSError("scanner unavailable")

    monkeypatch.setattr(scan_app, "start_flatbed", fail)
    clock.tick()
    clock.tick()
    assert not timed.active and not window.busy and not handles and not clock.calls
    assert "Could not start scanning" in window.messages[-1]


def test_destroy_stops_timer_and_cancels_scanner(setup):
    window, timed, clock, handles = setup
    capture(window, clock, handles)
    event = SimpleNamespace(GetEventObject=lambda: window, Skip=lambda: None)
    window.window_destroyed(event)
    assert window.closed and not timed.active and handles[0].cancelled
    handles[0].callback(None, "Cancelled.")
    assert not clock.calls and not window.pages


@pytest.mark.parametrize("accepted", [True, False])
def test_start_dialog_controls_delay_and_cancel_never_starts(setup, monkeypatch, accepted):
    window, timed, clock, handles = setup
    timed.stop()
    clock.calls.clear()
    window.options.read_after_scan = False

    class Dialog:
        def __init__(self, *_args):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def GetValue(self):
            return 5

    monkeypatch.setattr(wx, "NumberEntryDialog", Dialog)
    monkeypatch.setattr(
        scan_timed, "show_modal_dialog", lambda *_args: wx.ID_OK if accepted else wx.ID_CANCEL
    )
    window.start_timed_flatbed()
    if not accepted:
        assert not clock.calls and not handles
        return
    assert window.timed_flatbed.delay == 5
    assert not window.timed_flatbed.recognize
    for _ in range(4):
        clock.tick()
        assert not handles
    window.cancel()
    clock.tick()
    assert not handles and not window.timed_flatbed.active
