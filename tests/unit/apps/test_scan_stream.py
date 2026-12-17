"""Scan's menu, local text review and transfer, using synthetic pages only."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

pytest.importorskip("wx")
from quill.apps import scan_stream
from quill.apps.scan_menu_table import ScanMenus
from quill.apps.scan_text_export import DocumentTextExport
from quill.core.devices import vr_transfer
from quill.core.devices.vr_stream import CardInfo
from quill.io.scanning.attempts import ScanRecognitionLine
from quill.io.scanning.document import ScanPage
from quill.ui.send_to_vr_stream import Sender


@pytest.fixture
def window(tmp_path, monkeypatch):
    page = ScanPage(
        tmp_path / "page.png", original="OCR alternative", corrected="NOTES\nCafé <b>\nTest."
    )
    page.reading = SimpleNamespace(
        lines=[ScanRecognitionLine(line) for line in page.corrected.splitlines()]
    )
    frame = SimpleNamespace(
        current=page,
        pages=[ScanPage(tmp_path / "other", corrected="Other page"), page],
        editor=SimpleNamespace(GetValue=lambda: page.corrected),
        busy=False,
        say=Mock(),
        _announce=Mock(),
        share_mask=None,
    )
    monkeypatch.setattr(scan_stream, "review_dialog", Mock(return_value=True))
    monkeypatch.setattr(scan_stream, "send_local", Mock())
    return frame


@pytest.mark.parametrize(
    ("attr", "value"),
    [
        ("sensitive", True),
        ("pair_id", "pair"),
        ("side", "back"),
        ("connect_job", "job"),
        ("corrected", " "),
        ("candidate", "alternate"),
    ],
)
def test_ineligible(window, attr, value):
    setattr(window.current, attr, value)
    DocumentTextExport.send_stream(window)
    scan_stream.review_dialog.assert_not_called()
    scan_stream.send_local.assert_not_called()


def test_picture_mask_cannot_redact_text(window):
    window.share_mask = (window.current.page_id, "version", (1, 2, 3, 4))
    DocumentTextExport.send_stream(window)
    scan_stream.review_dialog.assert_not_called()
    scan_stream.send_local.assert_not_called()


def test_cancel_and_changed_review(window):
    scan_stream.review_dialog.return_value = False
    DocumentTextExport.send_stream(window)

    def change(*args, **kwargs):
        window.current.corrected = "changed"
        return True

    scan_stream.review_dialog.side_effect = change
    DocumentTextExport.send_stream(window)
    scan_stream.send_local.assert_not_called()


def test_menu_review_to_text_shelf(window, tmp_path):
    menu = MagicMock()
    menu.feature_rows.return_value = {}
    menu.send_stream = lambda: DocumentTextExport.send_stream(window)
    rows = ScanMenus.menu_table(menu)[0][1]
    route = next(r for r in rows if r and r[0] == "send_stream")
    assert route[1].endswith("\tAlt+Shift+V")
    route[2]()
    review = scan_stream.review_dialog.call_args.kwargs
    assert review["require_consent"] and review["comparison"] == [
        ("Page 2 text", window.current.corrected)
    ]
    _, _, prepare, eligible = scan_stream.send_local.call_args.args
    assert eligible()
    item = prepare(tmp_path)
    root = tmp_path / "card"
    root.mkdir()
    card = CardInfo(root, "", 1, 2**28, "FAT32")
    result = vr_transfer.transfer(
        card, vr_transfer.plan([item], card), check=lambda: None, progress=lambda _: None
    )
    assert "Sent 1" in result
    (path,) = (root / "$VRText" / "Scans").glob("*.html")
    html = path.read_text(encoding="utf-8")
    assert "<h2>NOTES</h2>" in html and "Café &lt;b&gt;" in html
    assert all(x not in html for x in ("Other page", "OCR alternative", "page.png"))
    assert window.current.original == "OCR alternative"
    window.current.side = "front"
    assert not eligible()
    dialog = SimpleNamespace(
        action=Mock(), jobs=[1], local=SimpleNamespace(eligible=eligible), finish=Mock()
    )
    Sender.advance(dialog, None)
    assert "Nothing sent" in dialog.finish.call_args.args[0]
