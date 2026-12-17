"""Scanner callback and privacy regressions without a native scanner dependency."""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.io.scanning import discover_flatbeds, start_flatbed
from quill.io.scanning.document import ScanPage


@pytest.mark.parametrize(
    "code", ["cancelled", "feeder_empty", "feeder_jam", "not_found", "unknown"]
)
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
    monkeypatch.setattr("quill.io.scanning.wia_recovery.wia_scanners", lambda: [])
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


def test_session_restores_page_order_original_edits_images_and_selection(tmp_path):
    from base64 import b64decode

    from quill.io.scanning.session import read_session, write_session

    png = b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aLCsAAAAASUVORK5CYII="
    )
    image = tmp_path / "one.png"
    image.write_bytes(png)
    pages = [ScanPage(image, "ocr", "corrected", (1, 3), True), ScanPage(image, "二", "二")]
    session = tmp_path / "kept.qscan"
    write_session(session, pages, 1)
    restored = tmp_path / "reopened"
    restored.mkdir()
    copy, selected = read_session(session, restored)
    assert selected == 1
    assert [(p.original, p.corrected) for p in copy] == [("ocr", "corrected"), ("二", "二")]
    assert copy[0].selection == (1, 3)
    assert all(p.image.read_bytes() == png for p in copy)
    image.unlink()
    before = session.read_bytes()
    with pytest.raises(OSError):
        write_session(session, pages, 0)
    assert session.read_bytes() == before


def test_unexpected_session_member_is_never_extracted(tmp_path):
    from zipfile import ZipFile

    from quill.io.scanning.session import read_session

    path = tmp_path / "bad.qscan"
    with ZipFile(path, "w") as out:
        out.writestr("document.json", '{"version":1,"pages":[{}],"current":0}')
        out.writestr("../outside", b"invalid")
    destination = tmp_path / "private"
    destination.mkdir()
    with pytest.raises(ValueError):
        read_session(path, destination)
    assert list(destination.iterdir()) == []
    assert not (tmp_path / "outside").exists()
