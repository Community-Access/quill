from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from quill.io.scanning.document import ScanPage
from quill.io.scanning.feeder import Feeder, spool_feeder


@pytest.mark.parametrize(
    "code", [None, "cancelled", "feeder_jam", "feeder_empty", "offline", "timeout"]
)
def test_retains_delivered_pages_in_order(monkeypatch, tmp_path: Path, code):
    feeder = Feeder("Test", "d", "source-1", True)
    monkeypatch.setattr("quill.io.scanning.feeder.discover_feeders", lambda: [feeder])
    handle = MagicMock()

    def start(device, callback, **settings):
        assert device == "d"
        assert settings["duplex"] and settings["source"] == "source-1"
        for n in (1, 2):
            page = SimpleNamespace(width=3, height=3, to_png=lambda n=n: bytes([n]))
            callback(SimpleNamespace(kind="page", number=n, page=page, scan=handle))
        callback(
            SimpleNamespace(
                kind="done", number=2, error=SimpleNamespace(code=code) if code else None
            )
        )
        return handle

    monkeypatch.setattr(
        "quill.io.scanning.feeder.import_module", lambda _: SimpleNamespace(start_scan=start)
    )
    kept = []
    status = spool_feeder(feeder, True, tmp_path, 5, 100, Event(), kept.append)
    assert [p.read_bytes() for p in kept] == [b"\x01", b"\x02"]
    assert "2 feeder pages retained" in status
    assert ("Acquisition complete" in status) == (code is None)


def test_missing_source_and_unsupported_duplex(monkeypatch, tmp_path):
    feeder = Feeder("Test", "d", "feed", False)
    monkeypatch.setattr("quill.io.scanning.feeder.discover_feeders", lambda: [feeder])
    for source, two in [(feeder, True), (Feeder("Test", "other", "feed", False), False)]:
        assert "unavailable" in spool_feeder(source, two, tmp_path, 5, 100, Event(), lambda p: None)
    assert not list(tmp_path.iterdir())


def test_manual_duplex_interleaves_bottom_back_pass_after_fronts(tmp_path):
    from quill.apps.scan_feeder import FeederCommands

    class Host(FeederCommands):
        def __init__(self):
            self.messages = []
            self.pages = []
            self.current = None
            self.redrawn = None

        def finish(self, message):
            self.messages.append(message)

        def say(self, message):
            self.messages.append(message)

        def redraw_pages(self, focus):
            self.redrawn = focus

        def batch_ocr(self, _choose):
            raise AssertionError("This test did not request reading.")

    paths = [tmp_path / f"{name}.png" for name in ("f1", "f2", "b1", "b2")]
    for path in paths:
        path.write_bytes(path.name.encode())
    fronts = [ScanPage(paths[0]), ScanPage(paths[1])]
    backs = [ScanPage(paths[2]), ScanPage(paths[3])]
    host = Host()
    host.pages = [*fronts, *backs]
    host.current = fronts[0]

    host._finish_manual_duplex(fronts, backs, "fronts", "backs", None, False)

    assert [page.image.name for page in host.pages] == [
        "f1.png",
        "b2.png",
        "f2.png",
        "b1.png",
    ]
    assert [page.metadata["duplex_side"] for page in host.pages] == [
        "Front",
        "Back",
        "Front",
        "Back",
    ]


@pytest.mark.parametrize(
    "numbers,slots,budget,expected",
    [
        ([1, 3], 4, 100, "Unexpected page sequence"),
        ([1, 2], 1, 100, "limit reached"),
        ([1, 2], 3, 1, "available document budget"),
        ([1, 2, 3], 4, 100, "Storage could not keep up"),
    ],
)
def test_partial_spool_stops_safely(monkeypatch, tmp_path, numbers, slots, budget, expected):
    feeder = Feeder("Test", "d", "adf", False)
    monkeypatch.setattr("quill.io.scanning.feeder.discover_feeders", lambda: [feeder])
    handle = MagicMock()

    def start(device, notify, **settings):
        for n in numbers:
            notify(
                SimpleNamespace(
                    kind="page",
                    number=n,
                    scan=handle,
                    page=SimpleNamespace(width=1, height=1, to_png=lambda: b"x"),
                )
            )
        notify(SimpleNamespace(kind="done", number=len(numbers), error=None))
        return handle

    monkeypatch.setattr(
        "quill.io.scanning.feeder.import_module", lambda _: SimpleNamespace(start_scan=start)
    )
    retained = []
    assert expected in spool_feeder(
        feeder, False, tmp_path, slots, budget, Event(), retained.append
    )
    assert len(retained) == (2 if len(numbers) == 3 else 1)
    handle.cancel.assert_called()
