"""QUILL Scan's scanner search: what it says, what it selects, and where focus stays.

The search itself is a stand-in, so no scanner or driver is touched. These hold
four things a tester found wrong in the first signed 1.0.0 build: F4 said
nothing useful, a lone scanner still had to be chosen by hand, Alt+F went to the
scanner list instead of the File menu, and Alt sometimes reached no menu at all.
"""

import inspect
import re
from concurrent.futures import Future

import pytest

from quill.apps import scan
from quill.apps.scan_menu_table import ScanMenus

wx = pytest.importorskip("wx")

HP = ("HP OfficeJet", "dev-hp", "flatbed")
EPSON = ("Epson Perfection", "dev-epson", "flatbed")


def test_the_message_counts_the_scanners_and_names_a_lone_one():
    assert scan.scanners_found_message([]).startswith("No flatbed scanner found.")
    one = scan.scanners_found_message(["HP OfficeJet"])
    assert one == "1 flatbed scanner found and selected: HP OfficeJet. Press F5 to scan."
    assert scan.scanners_found_message(["A", "B", "C"]).startswith("3 flatbed scanners found.")


@pytest.fixture
def searching(wx_session_app, monkeypatch):
    """A window with the real scanner list and the real ``refresh``; nothing else."""

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.scanners = wx.Choice(self)
            self.devices, self.preferred, self.busy = [], None, False
            self.said = []

        def say(self, message):
            self.said.append(message)

        def worker(self, task, callback):
            future = Future()
            try:
                future.set_result(task())
            except Exception as error:  # noqa: BLE001 - delivered like the pool does
                future.set_exception(error)
            callback(future)

    made = Bare()

    def search(found):
        def discover():
            if isinstance(found, Exception):
                raise found
            return list(found)

        monkeypatch.setattr(scan, "discover_flatbeds", discover)
        made.said.clear()
        scan.ScanWindow.refresh(made)
        return made.said[-1]

    made.search = search
    try:
        yield made
    finally:
        made.Destroy()


def test_one_scanner_is_selected_without_being_chosen(searching):
    said = searching.search([HP])
    assert said == "1 flatbed scanner found and selected: HP OfficeJet. Press F5 to scan."
    assert searching.scanners.GetSelection() == 0
    assert not searching.busy


def test_several_scanners_are_counted_and_none_is_picked_for_you(searching):
    said = searching.search([HP, EPSON])
    assert said.startswith("2 flatbed scanners found.")
    assert searching.scanners.GetSelection() == wx.NOT_FOUND


def test_the_default_scanner_is_selected_among_several_and_the_count_is_still_said(searching):
    searching.preferred = EPSON[1:]
    said = searching.search([HP, EPSON])
    assert said == "2 flatbed scanners found. Default scanner selected: Epson Perfection."
    assert searching.scanners.GetSelection() == 1


def test_a_missing_default_is_said_and_the_lone_scanner_is_still_selected(searching):
    searching.preferred = ("gone", "flatbed")
    said = searching.search([HP])
    assert said.startswith("1 flatbed scanner found and selected: HP OfficeJet.")
    assert said.endswith("Your default scanner was not found.")
    assert searching.scanners.GetSelection() == 0


def test_a_second_search_keeps_the_scanner_already_chosen_and_says_so(searching):
    searching.search([HP, EPSON])
    searching.scanners.SetSelection(1)
    said = searching.search([HP, EPSON])
    assert said == "2 flatbed scanners found. Epson Perfection is still selected."
    assert searching.scanners.GetSelection() == 1


def test_a_search_does_not_start_while_another_is_running(searching):
    searching.busy = True
    scan.ScanWindow.refresh(searching)
    assert searching.said == []


def test_no_scanner_says_so(searching):
    assert searching.search([]).startswith("No flatbed scanner found.")
    assert searching.scanners.GetSelection() == wx.NOT_FOUND


def test_a_search_that_fails_is_said_and_logged_with_its_reason(searching, caplog):
    with caplog.at_level("ERROR", logger="quill.apps.scan"):
        said = searching.search(RuntimeError("WIA service stopped"))
    assert said.startswith("Could not look for scanners.") and "log" in said
    assert "Scanner discovery failed." in caplog.text
    assert "WIA service stopped" in caplog.text
    assert not searching.busy


def test_no_control_takes_a_menus_access_key():
    """Alt+F is File's. A label claiming F sends Alt+F to its control instead."""
    table = inspect.getsource(ScanMenus.menu_table) + inspect.getsource(ScanMenus.build_menu_bar)
    menus = {m.lower() for m in re.findall(r'"[^"\n]*&(\w)[^"\n]*",\s*\[', table)}
    menus |= {m.lower() for m in re.findall(r'_append_app_ai_menu\(bar, "[^"]*&(\w)', table)}
    assert menus == set("fevsih"), menus
    window = inspect.getsource(scan.ScanWindow.__init__)
    labels = {m.lower() for m in re.findall(r'label="[^"]*&(\w)', window)}
    assert labels and not labels & menus, labels & menus


def test_the_scanner_list_is_never_disabled_while_it_may_hold_focus():
    """A disabled control that holds focus leaves Alt with no menu bar to reach."""
    assert "self.scanners.Enable(" not in inspect.getsource(scan.ScanWindow.update)
    assert "self.scanners.Disable(" not in inspect.getsource(scan.ScanWindow)


def test_the_window_logs_to_a_file_from_start():
    assert "configure_logging" in inspect.getsource(scan.main)
