"""Scanner callback and privacy regressions without a native scanner dependency."""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.io.scanning import discover_flatbeds, start_flatbed
from quill.io.scanning.document import ScanPage


@pytest.mark.parametrize("code", ["cancelled", "feeder_empty", "feeder_jam", "unknown"])
def test_partial_page_retained_once_on_terminal_error(monkeypatch, code):
    page = SimpleNamespace(width=10, height=20)
    handle = Mock()
    error = SimpleNamespace(code=code, message="private scanner identifier")
    received = []

    def acquire(device, callback, **options):
        assert options == {"source": "glass", "dpi": 300, "color": "gray"}
        callback(SimpleNamespace(kind="page", page=page, number=1))
        for _ in range(2):
            callback(SimpleNamespace(kind="done", number=1, error=error))
        return handle

    monkeypatch.setitem(sys.modules, "pagescan", SimpleNamespace(start_scan=acquire))
    assert start_flatbed("dev", "glass", lambda *args: received.append(args)) is handle
    assert len(received) == 1
    retained, status = received[0]
    assert retained is page
    assert status
    assert "private" not in status


def test_discovery_excludes_unverified_sources(monkeypatch):
    sources = [SimpleNamespace(id=s, kind=s) for s in ("flatbed", "feeder", "unknown")]
    device = SimpleNamespace(name="Office scanner", id="device", sources=sources)
    monkeypatch.setitem(sys.modules, "pagescan", SimpleNamespace(list_scanners=lambda: [device]))
    assert discover_flatbeds() == [("Office scanner", "device", "flatbed")]


def test_late_ocr_preserves_manual_edits(tmp_path):
    page = ScanPage(tmp_path / "page.png", corrected="my edit", edited=True)
    page.recognize("original")
    assert (page.original, page.corrected) == ("original", "my edit")


def test_network_default_survives_restart_missing_device_and_reconnect(tmp_path):
    from quill.io.scanning.preferences import find_source, read_default, save_default

    path = tmp_path / "settings" / "scanner.json"
    usb = ("USB flatbed", "one", "glass")
    lan = ("Office LAN scanner", "two", "flatbed")
    save_default(path, *lan[1:])
    preferred = read_default(path)
    assert find_source([usb, lan], preferred) == 1
    assert find_source([usb], preferred) == -1
    assert find_source([lan, usb], read_default(path)) == 0
