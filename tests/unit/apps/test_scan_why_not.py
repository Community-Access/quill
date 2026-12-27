"""QUILL Scan says why a command cannot run, instead of dimming it (qs.md Part 2).

Stand-in windows for the sentences; the real Scan menu bar, on a window that owns
no scanner, for the rule that every Scan row has a reason and stays enabled.
"""

from types import SimpleNamespace

import pytest

from quill.apps import scan_edit
from quill.apps import scan_why_not as why_not

wx = pytest.importorskip("wx")


class Scanners:
    def __init__(self, count=0, selection=-1):
        self.count, self.selection = count, selection

    def GetCount(self):  # noqa: N802 - wx's name
        return self.count

    def GetSelection(self):  # noqa: N802 - wx's name
        return self.selection


class Editor:
    def __init__(self, text=""):
        self.text = text

    def GetLastPosition(self):  # noqa: N802 - wx's name
        return len(self.text)


def stand(**fields):
    base = {
        "busy": False,
        "current": None,
        "pages": [],
        "scanners": Scanners(),
        "editor": Editor(),
        "preferred": None,
        "handle": None,
        "ocr_cancel": None,
        "recovery_found": None,
        "find_origin": None,
        "move_history": [],
        "scribe_jobs_started": False,
        "sides": lambda: [],
        "current_page_scribe_allowed": lambda: True,
    }
    base.update(fields)
    return SimpleNamespace(**base)


def page(**fields):
    return SimpleNamespace(**{"history": [], "turns": 0, "candidate": None, **fields})


def test_busy_comes_first_except_for_stop():
    window = stand(busy=True, handle=object())
    assert why_not.reason(window, "pdf") == why_not.BUSY
    assert why_not.reason(window, "cancel") == why_not.FALLBACK  # it can run


@pytest.mark.parametrize("key", ["family_backup", "family_restore", "data_folder"])
def test_family_settings_commands_need_an_idle_scan(key):
    from quill.apps.scan_settings import ScanSettings

    assert why_not.NEEDS[key] == ()
    assert ScanSettings.settings_states(stand())[key]
    window = stand(busy=True)
    assert not ScanSettings.settings_states(window)[key]
    assert why_not.reason(window, key) == why_not.BUSY


def test_no_page_says_how_to_get_one():
    assert why_not.reason(stand(), "check") == why_not.NO_PAGE
    assert "F5" in why_not.NO_PAGE


def test_scanner_sentence_depends_on_whether_any_were_found():
    assert why_not.reason(stand(), "default") == (
        "No scanner was found. Check that it is on and connected, then press F4. "
        "PDFs, pictures and documents open without a scanner: "
        "choose Batch, Add files (Ctrl+Shift+O)."
    )
    found = stand(scanners=Scanners(count=2))
    assert why_not.reason(found, "default") == "Choose a scanner in the scanner list first."
    # F5 needs no scanner first: it looks for one itself (scan_go).
    assert why_not.NEEDS["scan"] == () == why_not.NEEDS["raw"]


def test_page_specific_reasons():
    window = stand(
        current=page(replacement=None, image_undo=None, page_id="p"),
        pages=[page()],
        image_change_to_undo=lambda current: bool(current.history or current.image_undo),
    )
    assert "nothing to undo" in why_not.reason(window, "undo_image")
    assert "already shows the image as scanned" in why_not.reason(window, "revert_image")
    assert "Read this page again" in why_not.reason(window, "review")
    assert "nowhere to move" in why_not.reason(window, "move_page")


def test_stop_with_nothing_running():
    assert why_not.reason(stand(), "cancel").startswith("Nothing is running")


def test_ai_commands_say_how_to_set_one_up():
    window = stand(current=page(), pages=[page()], _scan_ai_can_act=False)
    assert "Choose Your AI" in why_not.reason(window, "online_ocr")


def test_every_condition_named_exists():
    for key, needs in why_not.NEEDS.items():
        for name in needs:
            assert name in why_not.CONDITIONS, (key, name)
    assert set(why_not.WHILE_BUSY) <= set(why_not.NEEDS)


@pytest.fixture
def window(quill_data_dir, wx_session_app, monkeypatch):
    """The real Scan menu bar on a window with no scanner and no pages."""
    from quill.apps import scan

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.frame = self
            self.pages, self.current, self.busy = [], None, False
            self.said = []
            self.editor = wx.TextCtrl(self, style=wx.TE_MULTILINE)
            self.scanners = wx.ListBox(self)
            self.context = SimpleNamespace(
                details=None, clear_default=None, focus_status=None, copy_page_text=None, copy=None
            )
            self.tray = SimpleNamespace(view_commands=lambda: [])
            self.build_menu_bar()

        def say(self, message):
            self.said.append(message)

        _announce = say

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Bare()
    yield made
    made.Destroy()


def test_every_scan_row_has_a_reason(window):
    family = set(scan_edit.EDIT_KEYS) | set(why_not_family())
    missing = sorted(set(window.commands) - set(why_not.NEEDS) - family)
    assert missing == [], f"add these to scan_why_not.NEEDS: {missing}"


def why_not_family():
    from quill.apps.scan import FAMILY_AI_KEYS

    return FAMILY_AI_KEYS


def test_a_command_that_cannot_run_says_why_and_runs_nothing(window):
    ran = []
    window.allowed = {"check": False}
    window.run_or_explain("check", lambda: ran.append("check"))
    assert ran == []
    assert window.said == [why_not.NO_PAGE]


def test_a_command_that_can_run_just_runs(window):
    ran = []
    window.allowed = {"check": True}
    window.run_or_explain("check", lambda: ran.append("check"))
    assert ran == ["check"]
    assert window.said == []
