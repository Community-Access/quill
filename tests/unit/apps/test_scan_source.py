"""Get pages from, F5 through it, and the quiet watch for a scanner (2026-12-08)."""

from concurrent.futures import Future

import pytest
import wx

from quill.apps import scan_source
from quill.apps.scan_source import SETTLE, SourceGroup, flatbed_label
from quill.io.scanning.options import ScanOptions
from tests.wx_session import patch_call_after

ONE = [("Canon LiDE 300", "dev-1", "src-1")]
TWO = ONE + [("Epson V39", "dev-2", "src-2")]


def done(value=None, error=None):
    future = Future()
    if error is not None:
        future.set_exception(error)
    else:
        future.set_result(value)
    return future


class Frame(wx.Frame):
    def __init__(self, source="flatbed", active=True):
        super().__init__(None)
        self.options = ScanOptions(source=source)
        self.options_path = None
        self.busy = False
        self.closed = False
        self.devices = []
        self.active = active
        self.said, self.ran, self.searches, self.refreshed = [], [], [], []
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.source = SourceGroup(self, panel, layout)
        layout.Add(wx.StaticText(panel, label="Flatbed s&canner"))
        self.scanners = wx.Choice(panel, name="Flatbed scanner")
        layout.Add(self.scanners)
        panel.SetSizer(layout)
        self.source.show_list()

    def IsActive(self):  # noqa: N802 - wx's name
        return self.active

    def say(self, text):
        self.said.append(text)

    def worker(self, task, callback):
        self.searches.append((task, callback))

    def refresh(self, then=None, quiet=False):
        self.refreshed.append(quiet)

    def feature_rows(self):
        return {key: (key, lambda: None) for key in ("camera", "receive_phone", "import_images")}

    def run_or_explain(self, key, action):
        self.ran.append(key)


class Watch:
    """Stands in for DeviceWatch: records start and stop, and can report a change."""

    made: list = []

    def __init__(self, on_change):
        self.on_change, self.started, self.stopped = on_change, False, False
        Watch.made.append(self)

    def start(self):
        self.started = True
        return True

    def stop(self):
        self.stopped = True


@pytest.fixture(autouse=True)
def no_real_watch(monkeypatch):
    Watch.made = []
    monkeypatch.setattr(scan_source, "DeviceWatch", Watch)


@pytest.fixture
def later(monkeypatch):
    """wx.CallLater and wx.CallAfter, recorded rather than run."""
    calls = []

    class Later:
        def __init__(self, ms, fn):
            self.ms, self.fn, self.stopped = ms, fn, False
            calls.append(self)

        def Stop(self):  # noqa: N802 - wx's name
            self.stopped = True

    monkeypatch.setattr(scan_source.wx, "CallLater", Later)
    # The group's own start-up step (showing or hiding the scanner list) is not a look.
    patch_call_after(
        monkeypatch, lambda fn, *a: None if fn.__name__ == "show_list" else calls.append(fn)
    )
    return calls


@pytest.fixture
def frame(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText keeps nothing without one
    made = []

    def make(**kwargs):
        made.append(Frame(**kwargs))
        return made[-1]

    yield make
    for window in made:
        window.Destroy()


def test_the_flatbed_choice_is_named_for_what_was_found():
    assert flatbed_label([]) == "Flatbed scanner: none found, Scan is watching"
    assert flatbed_label(ONE, failed=True) == "Flatbed scanner: none found, Scan is watching"
    assert flatbed_label(ONE) == "Flatbed scanner: Canon LiDE 300"
    assert flatbed_label(TWO) == "Flatbed scanner: 2 found, choose one below"


def test_the_group_is_always_four_choices_and_the_flatbed_is_never_dimmed(frame):
    window = frame()
    group = window.source
    group.found([], None, "")
    assert [b.GetLabel().split(":")[0] for b in group.buttons.values()] == [
        "Flatbed scanner",
        "Camera",
        "Phone over Wi-Fi",
        "Pictures or PDFs on this computer",
    ]
    assert all(b.IsEnabled() for b in group.buttons.values())
    assert all("&" not in b.GetLabel() for b in group.buttons.values())  # GATE-14
    assert all(b.GetHelpText() for b in group.buttons.values())


def test_no_scanner_moves_f5_to_the_camera_and_watches(frame):
    window = frame()
    group = window.source
    said = group.found([], None, "No flatbed scanner found.")
    assert group.choice == "camera" and group.buttons["camera"].GetValue()
    assert "Scan is watching" in said and "F5 uses the camera for now" in said


def test_a_scanner_appearing_moves_back_and_says_so(frame):
    window = frame()
    group = window.source
    group.found([], None, "")
    said = group.found(ONE, None, "1 flatbed scanner found and selected: Canon LiDE 300.")
    assert group.choice == "flatbed" and group.buttons["flatbed"].GetValue()
    assert said.startswith("Scanner found, and F5 scans with it again.")
    assert group.buttons["flatbed"].GetLabel() == "Flatbed scanner: Canon LiDE 300"


def test_a_source_the_listener_chose_is_left_alone(frame):
    window = frame(source="phone")
    group = window.source
    said = group.found(ONE, None, "1 flatbed scanner found. Press F5 to scan.")
    assert group.choice == "phone"
    assert "F5 still uses Phone over Wi-Fi" in said and "Press F5 to scan" not in said


def test_choosing_keeps_the_choice_and_stops_scan_moving_it_back(frame):
    window = frame()
    group = window.source
    group.found([], None, "")
    group.chosen("files")
    assert window.options.source == "files" and not group.moved
    group.found(ONE, None, "")
    assert group.choice == "files"


def test_f5_opens_the_chosen_source_and_leaves_the_flatbed_to_scan(frame):
    window = frame(source="camera")
    assert window.source.go(True) and window.ran == ["camera"]
    window.source.chosen("phone")
    assert window.source.go(True) and window.ran[-1] == "receive_phone"
    window.source.chosen("files")
    assert window.source.go(True) and window.ran[-1] == "import_images"
    window.source.chosen("flatbed")
    assert not window.source.go(True)


def test_scan_listens_to_windows_and_stops_listening_when_the_window_goes(wx_session_app):
    window = Frame()
    [watch] = Watch.made
    assert watch.started and not watch.stopped
    window.Destroy()
    wx.Yield()
    assert watch.stopped


def test_a_device_change_looks_after_the_scanning_service_settles(frame, later):
    window = frame()
    group = window.source
    group.changed()
    assert [call.ms for call in later] == [s * 1000 for s in SETTLE]
    assert {call.fn for call in later} == {group.look}
    group.changed()  # a burst of changes: the earlier looks are replaced, not added
    assert all(call.stopped for call in later[:2]) and len(later) == 4


def test_nothing_is_searched_until_windows_reports_a_change(frame, later):
    window = frame()
    window.source.found(ONE, None, "")
    window.devices = list(ONE)
    assert later == [] and window.searches == []  # no timer, no polling


def test_a_change_while_away_is_looked_at_on_coming_back(frame, later):
    window = frame(active=False)
    group = window.source
    group.changed()
    assert later == [] and group.pending
    group.activated(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert later == [group.look] and not group.pending


def test_coming_back_with_no_scanner_looks_once_as_a_backstop(frame, later):
    window = frame()
    group = window.source
    group.found([], None, "")
    group.activated(wx.ActivateEvent(wx.wxEVT_ACTIVATE, False))
    assert later == []  # leaving starts nothing
    group.activated(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert later == [group.look]


def test_a_busy_scan_is_never_interrupted_by_a_look(frame, later):
    window = frame()
    window.busy = True
    window.source.look()
    assert window.searches == []
    assert [call.ms for call in later] == [SETTLE[-1] * 1000]


def test_the_same_scanners_say_nothing_and_different_ones_run_the_search(frame):
    window = frame()
    group = window.source
    window.devices = list(ONE)
    group.look()
    window.searches[-1][1](done(list(ONE)))
    assert window.refreshed == [] and window.said == []
    group.look()
    window.searches[-1][1](done(list(TWO)))  # one more appeared
    group.look()
    window.searches[-1][1](done([]))  # all gone
    assert window.refreshed == [True, True]


def test_a_scanner_appearing_after_none_runs_the_ordinary_search_quietly(frame):
    window = frame()
    window.source.found([], None, "")
    window.source.look()
    window.searches[-1][1](done(ONE))
    assert window.refreshed == [True]


def test_a_failed_quiet_search_is_not_reported(frame):
    window = frame()
    window.source.look()
    window.searches[-1][1](done(error=OSError("WIA")))
    assert window.said == [] and window.refreshed == []


def test_the_source_survives_a_restart_and_a_bad_value_does_not(tmp_path):
    path = tmp_path / "options.json"
    ScanOptions(source="camera").save(path)
    assert ScanOptions.load(path).source == "camera"
    path.write_text('{"source": 3, "skip_blank": "yes"}', encoding="utf-8")
    loaded = ScanOptions.load(path)
    assert loaded.source == "flatbed" and loaded.skip_blank is True


def test_library_storage_and_runtime_settings_are_bounded(tmp_path):
    path = tmp_path / "options.json"
    path.write_text(
        '{"library_folder":"C:/Sessions","reserve_mb":999999,'
        '"ocr_threads":999,"brf_cells":1,"brf_lines":999}',
        encoding="utf-8",
    )
    loaded = ScanOptions.load(path)
    assert loaded.library_folder == "C:/Sessions"
    assert loaded.reserve_mb == 100_000
    assert loaded.ocr_threads == 64
    assert loaded.brf_cells == 10
    assert loaded.brf_lines == 100


def test_damaged_settings_are_preserved_before_defaults_are_used(tmp_path):
    path = tmp_path / "options.json"
    path.write_text("{broken", encoding="utf-8")
    loaded = ScanOptions.load(path)
    assert loaded == ScanOptions()
    assert (tmp_path / "options.json.damaged").read_text() == "{broken"


def test_device_watch_registers_with_windows_and_lets_go():
    import ctypes
    import sys

    from quill.platform.windows.device_watch import DeviceWatch, _Filter

    assert ctypes.sizeof(_Filter) == 416  # CM_NOTIFY_FILTER on x64
    watch = DeviceWatch(lambda arrived: None)
    if not sys.platform.startswith("win"):
        assert watch.start() is False
        return
    assert watch.start() and watch.watching
    watch.stop()
    assert not watch.watching
    watch.stop()  # twice is harmless


def test_device_watch_is_off_elsewhere(monkeypatch):
    from quill.platform.windows import device_watch

    monkeypatch.setattr(device_watch.sys, "platform", "linux")
    watch = device_watch.DeviceWatch(lambda arrived: None)
    assert watch.start() is False and not watch.watching


def test_the_which_scanner_list_is_there_only_for_the_flatbed(frame):
    window = frame()
    label = window.scanners.GetPrevSibling()
    assert window.scanners.IsShown() and label.IsShown()
    window.source.chosen("camera")
    assert not window.scanners.IsShown() and not label.IsShown()  # no Tab, F6 or Alt+C stop
    window.source.chosen("flatbed")
    assert window.scanners.IsShown() and label.IsShown()
    window.source.found([], None, "")  # no scanner: Scan moves to the camera
    assert not window.scanners.IsShown()


def test_a_saved_other_source_starts_without_the_list(frame):
    window = frame(source="files")
    assert not window.scanners.IsShown()
