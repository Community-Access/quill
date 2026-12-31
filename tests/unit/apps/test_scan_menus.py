"""QUILL Scan's ten menus (qs.md Part 3): their order, access keys and the reading toggle.

The real Scan menu bar on a window that owns no scanner. Every row must carry an
access key no other row in its menu uses, because a duplicate makes Windows cycle
between the two instead of choosing, and a row with none can only be reached by
arrowing past everything above it.
"""

from types import SimpleNamespace

import pytest

from quill.apps import scan_menu_table, scan_timed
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


def test_ten_menus_in_order_each_with_its_own_letter(window):
    assert titles(window) == [
        "&File",
        "&Edit",
        "&View",
        "&Scan",
        "&Page",
        "I&mage",
        "&Read",
        "&Batch",
        "A&I",
        "&Help",
    ]
    letters = [t[t.index("&") + 1].lower() for t in titles(window)]
    assert len(set(letters)) == len(letters)


def test_every_enabled_page_and_table_state_has_a_registered_command(window):
    assert {
        "split_book",
        "mail_review",
        "page_metadata",
        "review_table",
        "crop_page",
        "undo_image",
        "revert_image",
    } <= window.commands.keys()


def test_recovery_comparison_and_revision_are_in_their_real_menus(window):
    from quill.apps import scan_context

    bar = window.GetMenuBar()
    file_menu = bar.GetMenu(0)
    read_menu = bar.GetMenu(6)
    export_menu = next(
        item.GetSubMenu()
        for item in file_menu.GetMenuItems()
        if item.IsSubMenu() and item.GetItemLabelText() == "Export"
    )
    assert window.commands["recover"].GetMenu() is file_menu
    assert window.commands["recovery_keep"].GetMenu() is export_menu
    assert window.commands["all_pages"].GetMenu() is export_menu
    assert window.commands["compare"].GetMenu() is read_menu
    assert window.commands["revise"].GetMenu() is read_menu
    assert "revise" in scan_context.PAGE
    assert window.commands["revise"].GetMenu() is not bar.GetMenu(8)


def test_startup_update_has_a_command_for_every_enabled_state(window):
    window.preview = SimpleNamespace(show_file=lambda *_args: None)
    window.context.refresh = lambda: None
    window.update_heading = lambda: None
    window.refresh_page_rows = lambda: None
    window.preferred = ()
    window.handle = None
    window.ocr_cancel = None
    window.scribe_jobs_started = False
    window.timed_flatbed = None
    window.update()
    keys = ("family_backup", "family_restore", "data_folder")
    assert all(window.command_allowed(key) for key in keys)
    window.busy = True
    window.update()
    from quill.apps.scan_why_not import BUSY

    ran = []
    for key in keys:
        assert not window.command_allowed(key)
        assert window.commands[key].IsEnabled()  # still speaks the reason on activation
        window.run_or_explain(key, lambda key=key: ran.append(key))
    assert ran == []
    assert window.said[-3:] == [BUSY] * 3


def test_f5_with_no_scanner_chosen_reaches_go_not_the_fallback(window):
    # F5 routes Get pages from and looks for a scanner itself (scan_go); gating
    # it on a chosen scanner left a user with no scanner hearing only "That is
    # not available right now." and never the way to open a PDF.
    window.preview = SimpleNamespace(show_file=lambda *_args: None)
    window.context.refresh = lambda: None
    window.update_heading = lambda: None
    window.refresh_page_rows = lambda: None
    window.preferred = ()
    window.handle = None
    window.ocr_cancel = None
    window.scribe_jobs_started = False
    window.timed_flatbed = None
    window.scanners.SetSelection(wx.NOT_FOUND)
    window.update()
    assert window.command_allowed("scan") and window.command_allowed("raw")
    window.said.clear()
    window.run_or_explain("scan", lambda: window.go(True))
    assert window.said == ["Choose a scanner in Flatbed scanner, Alt+C, then press F5."]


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


def test_phone_preview_and_session_search_are_reachable_in_menus(window):
    assert window.commands["connected_phone"].IsEnabled()
    library = window.commands["session_library"]
    assert library.IsEnabled()
    assert library.GetMenu() is window.GetMenuBar().GetMenu(0)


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


@pytest.mark.parametrize(
    ("key", "option"),
    [("read_toggle", "read_after_scan"), ("turn_toggle", "auto_turn")],
)
def test_menu_toggle_stops_countdown_before_changing_option(window, monkeypatch, key, option):
    window.closed = False
    window.devices = [("Flatbed", "device", "source")]
    scheduled = []
    initial = getattr(window.options, option)

    def later(_delay, callback):
        timer = SimpleNamespace(callback=callback, stopped=False)

        def stop():
            assert getattr(window.options, option) is initial
            timer.stopped = True

        timer.Stop = stop
        scheduled.append(timer)
        return timer

    monkeypatch.setattr(wx, "CallLater", later)
    window.timed_flatbed = timed = scan_timed.TimedFlatbed(window, 2, window.devices[0][1:], True)
    timed.schedule()
    window.ProcessCommand(window.commands[key].GetId())
    assert scheduled[0].stopped and not timed.active
    assert getattr(window.options, option) is not initial
    assert "Timed scanning stopped" in window.said[-1]
    scheduled[0].callback()  # a timer event already queued before Stop
    assert window.scans == []


@pytest.mark.parametrize("key", ["cancel", "raw"])
def test_stop_and_other_menu_commands_end_countdown(window, monkeypatch, key):
    window.closed = False
    window.handle = window.ocr_cancel = None
    window.devices = [("Flatbed", "device", "source")]
    timers = []

    def later(_delay, callback):
        timer = SimpleNamespace(callback=callback, stopped=False)
        timer.Stop = lambda: setattr(timer, "stopped", True)
        timers.append(timer)
        return timer

    monkeypatch.setattr(wx, "CallLater", later)
    window.timed_flatbed = timed = scan_timed.TimedFlatbed(window, 2, window.devices[0][1:], True)
    timed.schedule()
    window.ProcessCommand(window.commands[key].GetId())
    assert timers[0].stopped and not timed.active
    timers[0].callback()
    assert window.scans == ([False] if key == "raw" else [])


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


def _chords(menu, found, path=""):
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        label = item.GetItemLabel()
        sub = item.GetSubMenu()
        if sub is not None:
            _chords(sub, found, f"{path}{label} > ")
        elif "\t" in label:
            chord = "+".join(sorted(label.split("\t", 1)[1].lower().split("+")))
            found.setdefault(chord, []).append(path + label)


def test_no_chord_is_claimed_twice_in_the_menu_bar(window):
    """A key on two rows means one of them silently never fires (wv.md Q2)."""
    bar = window.GetMenuBar()
    found = {}
    for index in range(bar.GetMenuCount()):
        _chords(bar.GetMenu(index), found)
    twice = {chord: rows for chord, rows in found.items() if len(rows) > 1}
    assert not twice, twice


def test_image_menu_rows_each_have_a_key_and_spelling_takes_f7(window):
    bar = window.GetMenuBar()
    image = bar.GetMenu(bar.FindMenu("Image"))
    rows = [item for item in image.GetMenuItems() if not item.IsSeparator()]
    assert len(rows) == 12
    assert all("\t" in item.GetItemLabel() for item in rows)
    assert window.commands["spelling"].GetItemLabel().endswith("\tF7")
    assert window.commands["next_check"].GetItemLabel().endswith("\tCtrl+Alt+.")
    assert window.commands["previous_check"].GetItemLabel().endswith("\tCtrl+Alt+,")
    assert window.commands["spell_word"].GetItemLabel().endswith("\tCtrl+Alt+;")
    # The F8 row means what it means in QUILL (rule 2): Ctrl+F8 copies all.
    assert window.commands["copy_text"].GetItemLabel().endswith("\tCtrl+F8")
    assert window.commands["book"].GetItemLabel().endswith("\tCtrl+Shift+F5")
    assert window.commands["next_bookmark"].GetItemLabel().endswith("\tF2")
    assert window.commands["previous_bookmark"].GetItemLabel().endswith("\tShift+F2")
    page = bar.GetMenu(bar.FindMenu("Page"))
    labels = [item.GetItemLabelText() for item in page.GetMenuItems()]
    assert "Rotate" not in labels  # the Image menu is the only home (wv.md Q5)


def test_help_offers_the_familys_release_channel_after_check_for_updates(window):
    """Help > Release Channel... is the shared row (release_channel_menu), on
    Alt+H then a letter no other Help row uses, right after Check for updates."""
    bar = window.GetMenuBar()
    help_menu = bar.GetMenu(bar.FindMenu("Help"))
    labels = [item.GetItemLabel() for item in help_menu.GetMenuItems()]
    updates = next(i for i, label in enumerate(labels) if label.startswith("Check for up&dates"))
    channel = labels[updates + 1]
    assert channel.startswith("&Release Channel...") and channel.endswith("(Alt+H, R)")
    assert sum(label.lower().count("&r") for label in labels) == 1
    assert int(window.release_channel_ref) == help_menu.GetMenuItems()[updates + 1].GetId()


def test_the_release_channel_row_opens_the_shared_window_after_a_rebuild(window, monkeypatch):
    from quill.ui.updates import shell

    monkeypatch.setattr(window, "update", lambda: None)  # no preview in this bare window
    before = int(window.release_channel_ref)
    window.build_menu_bar()
    after = int(window.release_channel_ref)
    assert after != before
    opened = []
    monkeypatch.setattr(shell, "open_for_shell", lambda _shell, key, *a, **k: opened.append(key))
    event = wx.CommandEvent(wx.wxEVT_MENU, after)
    window.ProcessEvent(event)
    assert opened == ["quillscan"]


def test_f1_knows_the_release_channel_windows():
    from quill.io.scanning import surface_help

    assert surface_help.is_known_title("Release Channel: QUILL Scan")
