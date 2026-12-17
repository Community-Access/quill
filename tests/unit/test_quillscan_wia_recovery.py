"""PageScan's WIA list, second-guessed: no scanner hidden as another's twin (#4423)."""

import sys
from types import SimpleNamespace

import pytest

from quill.io.scanning import discover_flatbeds
from quill.io.scanning.wia_recovery import reconcile, wia_scanners

WSD = "{6BDD1FC6-810F-11D0-BEC7-08002BE2092F}\\0001"
USB = "{6BDD1FC6-810F-11D0-BEC7-08002BE2092F}\\0000"
ESCL = "SWD\\Escl\\e3248000-80ce-11db-8000-3c2af44b4d69"
BROTHER_WSD = "Brother DCP-L2550DW series [3c2af44b4d69]"
BROTHER = "Brother DCP-L2550DW series"
EPSON = "EPSON Perfection V39"


def _device(device_id, name):
    return SimpleNamespace(
        id=device_id, name=name, sources=[SimpleNamespace(id="0000\\Root\\Flatbed", kind="flatbed")]
    )


def test_the_reported_machine_lists_each_scanner_once(monkeypatch):
    """Issue #4423 as reported: PageScan hid the USB Epson and kept the Brother twice."""
    listed = [_device(WSD, BROTHER_WSD), _device(ESCL, BROTHER)]
    present = [(WSD, BROTHER_WSD), (USB, EPSON), (ESCL, BROTHER)]
    monkeypatch.setitem(sys.modules, "pagescan", SimpleNamespace(list_scanners=lambda: listed))
    monkeypatch.setattr("quill.io.scanning.wia_recovery.wia_scanners", lambda: present)
    assert discover_flatbeds() == [
        (BROTHER, ESCL, "0000\\Root\\Flatbed"),
        (EPSON, USB, "flatbed"),
    ]


def test_a_twin_pagescan_rightly_hid_stays_hidden():
    """The ordinary network case: PageScan listed eSCL only, and that was right."""
    drop, restore = reconcile([(ESCL, BROTHER)], [(WSD, BROTHER_WSD), (ESCL, BROTHER)])
    assert drop == set()
    assert restore == []


def test_a_vendor_twin_with_the_same_name_stays_hidden():
    drop, restore = reconcile([(ESCL, "Office MFP")], [(USB, "office mfp"), (ESCL, "Office MFP")])
    assert (drop, restore) == (set(), [])


def test_an_address_belonging_to_another_scanner_is_not_a_twin():
    """Same model, different network address: two printers, both listed."""
    other = "Brother DCP-L2550DW series [aabbccddeeff]"
    drop, _restore = reconcile([(WSD, other), (ESCL, BROTHER)], [])
    assert drop == set()


def test_nothing_changes_when_windows_agrees():
    assert reconcile([(USB, EPSON)], [(USB, EPSON)]) == (set(), [])


def test_device_ids_compare_without_case():
    assert reconcile([(USB.lower(), EPSON)], [(USB.upper(), EPSON)]) == (set(), [])


@pytest.mark.skipif(sys.platform == "win32", reason="the non-Windows answer")
def test_no_wia_off_windows():
    assert wia_scanners() == []


def test_wia_failure_leaves_pagescan_answer(monkeypatch):
    """No WIA Automation (or any COM error) is never a reason to list less."""
    import quill.io.scanning.wia_recovery as recovery

    def broken():
        raise OSError("no WIA")

    monkeypatch.setattr(recovery, "_enumerate", broken)
    assert recovery.wia_scanners() == []
