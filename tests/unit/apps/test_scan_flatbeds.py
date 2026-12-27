"""Exercise Scan's F4 and F5 handlers and spooler without using a real device.

TWAIN rows are additive: the WIA answer keeps every Scan 1.0 rule (a lone
scanner is chosen and saved as the default, a default is reselected), and a
TWAIN source is chosen only when it is the one you chose before.
"""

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
from tests.wx_session import patch_call_after

WIA = ("Scanner", "wia-id", "flatbed")
OTHER = ("Another", "wia-other", "flatbed")
TWAIN = ("Scanner", "twain:" + "f" * 64, twain.SOURCE)
#: How the list shows them once both are there: the interface, and which to choose.
WIA_LABEL = "Scanner (Windows scanning, WIA, recommended)"
TWAIN_LABEL = "Scanner (TWAIN driver)"
TWAIN_ROW = (TWAIN_LABEL, *TWAIN[1:])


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
        # Runs when the test says so, so either search can answer first.
        self.wia_calls.append((task, callback))

    def answer_wia(self):
        task, callback = self.wia_calls.pop(0)
        result = Future()
        result.set_result(task())
        callback(result)


@pytest.fixture
def frame(monkeypatch, tmp_path):
    f = Frame()
    f.devices, f.pages, f.messages, f.wia_calls, f.found = [], [], [], [], []
    f.settings_path = tmp_path / "scanner.json"
    f.say = f.hold_or_say = f.messages.append
    f.scanners = Picker()
    f.scanners.items = []

    def found(devices, failed, message):
        f.found.append(list(devices))
        return message

    f.source = SimpleNamespace(
        flatbed_count=lambda rows: None, go=lambda _: False, found=found, choice="flatbed"
    )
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
    f.flatbed_search = FlatbedSearch(f, post)
    f.post = post
    monkeypatch.setattr(scan_app, "discover_flatbeds", lambda: list(f.wia))
    monkeypatch.setattr(twain, "discover", lambda stop: ([TWAIN], ""))
    return f


def test_lone_wia_is_still_chosen_and_saved_and_late_twain_is_only_appended(frame, monkeypatch):
    gate = threading.Event()

    def discover(stop):
        assert gate.wait(3)
        return [TWAIN], ""

    monkeypatch.setattr(twain, "discover", discover)
    frame.refresh()
    frame.answer_wia()
    # Scan 1.0's rule, unchanged: one scanner is chosen and becomes the default.
    assert not frame.busy and frame.devices == [WIA]
    assert frame.scanners.GetSelection() == 0
    assert frame.preferred == WIA[1:]
    assert "set as your default" in frame.messages[-1]
    gate.set()
    frame.next_event()
    assert frame.scanners.items == [WIA_LABEL, TWAIN_LABEL]
    assert frame.scanners.GetSelection() == 0
    assert frame.messages[-1].startswith("1 TWAIN scanner also found.")
    calls = []
    monkeypatch.setattr(scan_app, "start_flatbed", lambda *args: calls.append(args[:2]))
    frame.go(False)
    assert calls == [WIA[1:]]


def test_f5_finding_no_scanner_says_files_open_without_one(frame):
    from quill.apps.scan_why_not import WITHOUT_SCANNER

    frame.options.use_twain = False
    frame.wia = []
    frame.go(True)
    frame.answer_wia()
    assert frame.messages[-1].endswith(" " + WITHOUT_SCANNER)
    # F4 alone is a search, not a request for a page: it says only what it found.
    frame.refresh()
    frame.answer_wia()
    assert WITHOUT_SCANNER not in frame.messages[-1]


def test_twain_answering_first_is_merged_after_wia(frame):
    frame.refresh()
    frame.next_event()  # TWAIN first: nothing shown until WIA answers
    assert frame.scanners.items == []
    frame.answer_wia()
    assert frame.scanners.items == [WIA_LABEL, TWAIN_LABEL]
    assert frame.scanners.GetSelection() == 0
    assert frame.found[-1] == [(WIA_LABEL, *WIA[1:]), TWAIN_ROW]


def test_a_twain_only_scanner_is_listed_but_never_chosen_for_you(frame):
    frame.wia = []
    frame.refresh()
    frame.next_event()
    frame.answer_wia()
    assert frame.devices == [TWAIN_ROW] and frame.scanners.GetSelection() == -1
    assert frame.preferred is None
    assert frame.messages[-1] == (
        "1 TWAIN scanner found. Choose a scanner with Alt+C, then press F5."
    )


def test_f4_f5_twain_default_to_saved_page(frame, monkeypatch):
    frame.preferred = TWAIN[1:]  # Set as default scanner, on the TWAIN row
    frame.refresh()
    frame.answer_wia()
    # The lone WIA scanner waits for the probe rather than taking F5.
    assert frame.scanners.GetSelection() == -1
    assert frame.messages[-1] == "Still looking for your TWAIN scanner."
    frame.next_event()
    assert frame.scanners.GetSelection() == 1
    assert f"Selected {TWAIN_LABEL}." in frame.messages[-1]
    output = io.BytesIO()
    Image.new("L", (2, 5), color=42).save(output, "PNG")
    keys = []

    def acquire(key, *_):
        keys.append(key)
        return output.getvalue()

    monkeypatch.setattr(twain, "_run", acquire)
    # The discovery queue is private to FlatbedSearch. Capture only this
    # frame's acquisition callback, not stray wx callbacks from other tests.
    real_post = scan_app.wx.CallAfter

    def post_acquired(callback, *args, **kwargs):
        if callback == frame.acquired:
            frame.post(callback, *args, **kwargs)
        else:
            real_post(callback, *args, **kwargs)

    patch_call_after(monkeypatch, post_acquired)
    frame.go(False)
    frame.next_event()
    frame.answer_wia()  # the worker also runs the spool that stores the page
    assert keys == ["f" * 64]
    assert frame.pages[0].image.read_bytes() == output.getvalue()
    assert not frame.busy and frame.unsaved


def test_a_twain_only_default_keeps_the_flatbed_choice_until_twain_answers(frame):
    frame.wia = []
    frame.preferred = TWAIN[1:]
    frame.refresh()
    frame.answer_wia()
    # No WIA scanner, but the remembered TWAIN one has not answered: F5 is not
    # moved to the camera in the meantime.
    assert frame.found == []
    assert frame.messages[-1] == "Still looking for your TWAIN scanner."
    frame.next_event()
    assert frame.found == [[TWAIN_ROW]]
    assert frame.scanners.GetSelection() == 0
    assert frame.messages[-1] == f"1 TWAIN scanner found. Selected {TWAIN_LABEL}."


def test_new_choice_while_probe_runs_wins(frame):
    frame.preferred = TWAIN[1:]
    frame.refresh()
    frame.answer_wia()
    frame.scanners.SetSelection(0)
    frame.next_event()
    assert frame.scanners.GetSelection() == 0


def test_a_vanished_twain_choice_is_never_replaced_for_you(frame, monkeypatch):
    frame.preferred = TWAIN[1:]
    monkeypatch.setattr(twain, "discover", lambda stop: ([], twain.MISSING))
    frame.refresh()
    frame.answer_wia()
    frame.next_event()
    assert frame.devices == [WIA] and frame.scanners.GetSelection() == -1
    assert frame.messages[-1].startswith("Your TWAIN scanner was not found.")
    frame.go(False)
    assert "Choose" in frame.messages[-1]
    assert not frame.pages


def test_stale_probe_result_never_switches_device(frame, monkeypatch):
    frame.refresh()
    stale = frame.take_event()
    frame.answer_wia()
    frame.wia = [OTHER]
    monkeypatch.setattr(twain, "discover", lambda stop: ([], twain.MISSING))
    frame.refresh()
    frame.next_event()
    frame.answer_wia()
    stale()
    assert frame.devices == [OTHER]


def test_close_ignores_pending_result(frame):
    frame.refresh()
    frame.answer_wia()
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
        frame.answer_wia()
        picker.SetSelection(0)
        before = wx.Window.FindFocus()
        frame.next_event()
        assert picker.GetStrings() == [WIA_LABEL, TWAIN_LABEL]
        assert picker.GetSelection() == 0
        assert wx.Window.FindFocus() is before
    finally:
        window.Destroy()


# "My scanner is listed twice" (a listener, on Scan 1.2.0): one Epson Perfection
# V600 listed as "EPSON Perfection V600" and "EPSON Perfection V600#3".
V600_WIA = ("EPSON Perfection V600#3", "{6BDD1FC6-810F-11D0-BEC7-08002BE2092F}\0003", "flatbed")
V600_TWAIN = ("EPSON Perfection V600", "twain:" + "a" * 64, twain.SOURCE)


def test_one_scanner_with_two_drivers_says_which_is_which_and_which_to_choose():
    from quill.apps.scan_flatbeds import choices

    assert [row[0] for row in choices([V600_WIA], [V600_TWAIN])] == [
        "EPSON Perfection V600 (Windows scanning, WIA, recommended)",
        "EPSON Perfection V600 (TWAIN driver)",
    ]
    # Each row still scans the way it did: only the words changed.
    assert [row[1:] for row in choices([V600_WIA], [V600_TWAIN])] == [
        V600_WIA[1:],
        V600_TWAIN[1:],
    ]


def test_windows_installation_number_is_left_off_a_lone_scanner():
    from quill.apps.scan_flatbeds import choices

    assert choices([V600_WIA], []) == [("EPSON Perfection V600", *V600_WIA[1:])]
    spaced = ("Canon LiDE 400 #2", "wia-canon", "flatbed")
    assert choices([spaced], [])[0][0] == "Canon LiDE 400"


def test_two_of_one_model_on_one_interface_are_both_kept_and_told_apart():
    from quill.apps.scan_flatbeds import choices

    first = ("EPSON Perfection V600", "wia-1", "flatbed")
    second = ("EPSON Perfection V600 #2", "wia-2", "flatbed")
    rows = choices([first, second], [])
    # Never merged by name: two of one model on one desk are two scanners.
    assert [row[1] for row in rows] == ["wia-1", "wia-2"]
    assert [row[0] for row in rows] == [
        "EPSON Perfection V600 (Windows scanning, WIA)",
        "EPSON Perfection V600 #2 (Windows scanning, WIA)",
    ]


def test_a_row_listed_twice_over_is_listed_once():
    from quill.apps.scan_flatbeds import choices

    assert choices([V600_WIA, V600_WIA], []) == [("EPSON Perfection V600", *V600_WIA[1:])]


def test_with_twain_off_no_twain_driver_is_started(frame, monkeypatch):
    started = []
    monkeypatch.setattr(twain, "discover", lambda stop: started.append(stop) or ([TWAIN], ""))
    monkeypatch.setattr(twain, "_run", lambda *args: started.append(args) or b"")
    frame.options = SimpleNamespace(book_mode=False, use_twain=False)
    frame.refresh()
    frame.answer_wia()
    assert frame.devices == [WIA]
    assert frame.scanners.GetSelection() == 0
    assert "set as your default" in frame.messages[-1]
    assert started == []


def test_turning_twain_off_takes_its_rows_out_at_once(frame):
    from quill.apps.scan_flatbeds import twain_switched

    frame.refresh()
    frame.next_event()
    frame.answer_wia()
    assert frame.scanners.items == [WIA_LABEL, TWAIN_LABEL]
    frame.scanners.SetSelection(1)  # the TWAIN row was chosen
    extra = twain_switched(frame, False)
    assert frame.devices == [WIA] and frame.scanners.items == ["Scanner"]
    assert frame.scanners.GetSelection() == -1
    assert extra == (
        " The TWAIN scanner you had chosen is gone from the list. Choose another with Alt+C."
    )


def test_turning_twain_off_keeps_a_chosen_wia_scanner_chosen(frame):
    from quill.apps.scan_flatbeds import twain_switched

    frame.refresh()
    frame.next_event()
    frame.answer_wia()
    frame.scanners.SetSelection(0)
    assert twain_switched(frame, False) == ""
    assert frame.scanners.GetSelection() == 0 and frame.devices == [WIA]


def test_scanner_details_names_the_interface(monkeypatch):
    from quill.apps import scan_context

    shown = []
    monkeypatch.setattr(scan_context, "show_message_box", lambda text, *a: shown.append(text))
    frame = SimpleNamespace(
        scanners=SimpleNamespace(GetSelection=lambda: 0),
        devices=[(TWAIN_LABEL, *TWAIN[1:])],
    )
    context = scan_context.ScanContext.__new__(scan_context.ScanContext)
    context.frame = frame
    context.details()
    assert "\nInterface: TWAIN driver\n" in shown[0]
