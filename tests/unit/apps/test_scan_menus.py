"""QUILL Scan's nine menus (qs.md Part 3): their order, access keys and the reading toggle.

The real Scan menu bar on a window that owns no scanner. Every row must carry an
access key no other row in its menu uses, because a duplicate makes Windows cycle
between the two instead of choosing, and a row with none can only be reached by
arrowing past everything above it.
"""

from types import SimpleNamespace

import pytest

from quill.apps import scan_menu_table
from quill.io.scanning.options import ScanOptions

wx = pytest.importorskip("wx")


@pytest.fixture
def window(quill_data_dir, wx_session_app, tmp_path, monkeypatch):
    from quill.apps import scan

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.frame = self
            self.pages, self.current, self.busy = [], None, False
            self.said, self.scans = [], []
            self.options_path = tmp_path / "options.json"
            self.options = ScanOptions()
            self.editor = wx.TextCtrl(self, style=wx.TE_MULTILINE)
            self.scanners = wx.ListBox(self, choices=["Flatbed"])
            self.scanners.SetSelection(0)
            self.context = SimpleNamespace(
                details=None, clear_default=None, focus_status=None, copy_page_text=None, copy=None
            )
            self.tray = SimpleNamespace(
                view_commands=lambda: [
                    ("tray_settings", "System tray pr&eferences...", None),
                    ("tray_hide", "&Minimize to tray", None),
                ]
            )
            self.build_menu_bar()

        def say(self, message):
            self.said.append(message)

        _announce = say

        def scan(self, recognize, book=False, replace_page=None):
            self.scans.append(recognize)

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Bare()
    yield made
    made.Destroy()


def titles(window):
    bar = window.GetMenuBar()
    return [bar.GetMenuLabel(index) for index in range(bar.GetMenuCount())]


def test_nine_menus_in_order_each_with_its_own_letter(window):
    assert titles(window) == [
        "&File",
        "&Edit",
        "&View",
        "&Scan",
        "&Page",
        "&Read",
        "&Batch",
        "A&I",
        "&Help",
    ]
    letters = [t[t.index("&") + 1].lower() for t in titles(window)]
    assert len(set(letters)) == len(letters)


def access_key(label):
    text = label.split("\t")[0].replace("&&", "")
    return text[text.index("&") + 1].lower() if "&" in text else None


def walk(menu, path):
    keys = {}
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        label = item.GetItemLabel()
        key = access_key(label)
        assert key, f"{path} > {label!r} has no access key"
        assert key not in keys, f"{path}: {label!r} and {keys[key]!r} share Alt+{key}"
        keys[key] = label
        if item.IsSubMenu():
            walk(item.GetSubMenu(), f"{path} > {label}")


@pytest.mark.parametrize("index", range(9))
def test_every_row_has_a_unique_access_key(window, index):
    bar = window.GetMenuBar()
    if bar.GetMenuLabel(index) == "A&I":
        pytest.skip("the family AI menu is checked by its own gate")
    walk(bar.GetMenu(index), bar.GetMenuLabel(index))


def test_file_starts_with_new_session_on_ctrl_n(window):
    first = window.GetMenuBar().GetMenu(0).FindItemByPosition(0)
    assert first.GetItemLabel() == "&New session\tCtrl+N"
    assert window.commands["new_session"] is first and first.IsEnabled()
    assert first.GetAccel().ToString() == "Ctrl+N"


def test_scan_reads_by_default_and_shift_f5_goes_the_other_way(window):
    window.ProcessCommand(window.commands["scan"].GetId())
    window.ProcessCommand(window.commands["raw"].GetId())
    assert window.scans == [True, False]
    assert window.commands["read_toggle"].IsChecked()
    assert window.commands["raw"].GetItemLabel() == scan_menu_table.RAW_LABELS[0]


def test_turning_reading_off_is_kept_said_and_relabels_shift_f5(window):
    window.ProcessCommand(window.commands["read_toggle"].GetId())
    assert not window.options.read_after_scan
    assert not window.commands["read_toggle"].IsChecked()
    assert ScanOptions.load(window.options_path).read_after_scan is False
    assert window.said[-1].startswith("Pages will be kept as pictures only")
    assert window.commands["raw"].GetItemLabel() == scan_menu_table.RAW_LABELS[1]
    window.ProcessCommand(window.commands["scan"].GetId())
    window.ProcessCommand(window.commands["raw"].GetId())
    assert window.scans == [False, True]


def test_file_offers_export_as_pdf(window):
    item = window.commands["pdf"]
    assert item.GetItemLabel() == "Export as &PDF..."
    assert item.GetMenu() is window.GetMenuBar().GetMenu(0)


def test_twain_is_on_by_default_and_turning_it_off_is_kept_and_said_once(window):
    item = window.commands["twain_toggle"]
    assert item.GetItemLabel() == "Also list &TWAIN drivers" and item.IsChecked()
    window.flatbed_search = None  # no list to change on this stand-in
    window.ProcessCommand(item.GetId())
    assert window.options.use_twain is False and not item.IsChecked()
    assert ScanOptions.load(window.options_path).use_twain is False
    assert window.said == [
        "Scan will use Windows scanning (WIA) only, and will not start TWAIN drivers."
    ]
    window.ProcessCommand(item.GetId())
    assert window.said[-1] == "Scan will also list TWAIN drivers. Press F4 to look for them."


def test_options_survive_a_bad_field(tmp_path):
    path = tmp_path / "options.json"
    path.write_text('{"read_after_scan": "yes", "second_model": false}', encoding="utf-8")
    loaded = ScanOptions.load(path)
    assert loaded.read_after_scan is True  # the bad field falls back alone
    assert loaded.second_model is False
    path.write_text("not json", encoding="utf-8")
    assert ScanOptions.load(path) == ScanOptions()
