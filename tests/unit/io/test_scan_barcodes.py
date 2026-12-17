"""Barcodes and QR codes on a scanned page (QUILL Scan 1.0.0, 2026-12-09)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from quill.io.scanning import barcodes
from quill.io.scanning.barcodes import Code, kind_of, note, read_codes, spoken, what_it_holds

zxingcpp = pytest.importorskip("zxingcpp")


def _code(text, fmt, scale):
    picture = zxingcpp.create_barcode(text, fmt).to_image(scale=scale)
    return picture if isinstance(picture, Image.Image) else Image.fromarray(picture)


def _page(tmp_path: Path, *placed) -> Path:
    page = Image.new("L", (900, 1200), 255)
    for picture, where in placed:
        page.paste(picture.convert("L"), where)
    path = tmp_path / "page.png"
    page.save(path)
    return path


def test_a_shipping_barcode_and_a_qr_code_are_read_top_to_bottom(tmp_path):
    path = _page(
        tmp_path,
        (_code("https://example.org/pay", zxingcpp.BarcodeFormat.QRCode, 6), (500, 700)),
        (_code("9400111899223100001234", zxingcpp.BarcodeFormat.Code128, 3), (50, 100)),
    )
    assert read_codes(path) == (
        Code("barcode", "9400111899223100001234"),
        Code("QR code", "https://example.org/pay"),
    )


def test_a_page_with_no_codes_and_an_unreadable_file_give_none(tmp_path):
    assert read_codes(_page(tmp_path)) == ()
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a picture")
    assert read_codes(broken) == ()


def test_without_the_decoder_a_page_still_reads(monkeypatch, tmp_path):
    import builtins

    real = builtins.__import__

    def refuse(name, *args, **kwargs):
        if name == "zxingcpp":
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", refuse)
    assert barcodes.read_codes(_page(tmp_path)) == ()


def test_what_is_said_is_short_and_the_note_holds_the_contents():
    qr = Code("QR code", "https://example.org/pay")
    assert spoken((qr,)) == "1 QR code: a web address. Alt+Enter shows it."
    assert spoken(()) == ""
    two = spoken((qr, Code("product barcode", "012345678905")))
    assert two.startswith("2 codes: QR code, a web address; product barcode, a number.")
    assert note(qr) == "QR code: https://example.org/pay"
    assert len(note(Code("QR code", "x" * 500))) <= barcodes.NOTE_LIMIT


def test_kinds_and_contents_in_plain_words():
    assert kind_of("QRCode") == "QR code" and kind_of("EAN13") == "product barcode"
    assert kind_of("Code128") == "barcode" and kind_of("PDF417") == "PDF417 code"
    assert what_it_holds("WIFI:S:Home;T:WPA;P:secret;;") == "Wi-Fi details"
    assert what_it_holds("mailto:a@b.org") == "an email address"
    assert what_it_holds("tel:+15551234567") == "a phone number"
    assert what_it_holds("Hello there") == "text"


def test_a_usps_label_gives_its_tracking_number_and_zip_once(tmp_path):
    """The first real label: a Data Matrix and a linear barcode, one tracking number."""
    gs1 = "(420)12345(92)0550111234567890123456"
    assert barcodes.tracking(gs1) == ("920550111234567890123456", "12345")
    assert what_it_holds(gs1) == "a USPS tracking number"
    assert note(Code("Data Matrix code", gs1)) == (
        "Data Matrix code: USPS tracking number 920550111234567890123456, to ZIP code 12345"
    )


def test_binary_data_is_never_read_out_as_words():
    assert not barcodes.is_words("v�D\x00f")
    assert note(Code("PDF417 code", "")) == "PDF417 code: data that is not words"
    assert spoken((Code("PDF417 code", ""),)) == (
        "1 PDF417 code: data that is not words. Alt+Enter shows it."
    )


def _real_scans() -> list[Path]:
    """The shipping-label page scanned for 1.0.0 final testing, where it is on disk.

    It carries a real name, address and tracking number, so it is never
    committed; the test reads it from the tester's QUILL Scan folder (or
    QUILL_SCAN_REAL_PAGES, a folder) and skips anywhere it is not.
    """
    import os

    folder = Path(os.environ.get("QUILL_SCAN_REAL_PAGES", r"C:\QS\data\temp"))
    if not folder.is_dir():
        return []
    found = [
        *folder.glob("quill-scan-*/capture-*.png"),
        *folder.glob("QUILL copied pictures/*/page 1 working image*.png"),
    ]
    return sorted(found)


@pytest.mark.parametrize("scan", _real_scans() or [None], ids=lambda p: p.name if p else "absent")
def test_the_real_shipping_label_reads_as_one_tracking_number_and_one_binary_code(scan):
    """Final testing's real page: a USPS label beside a flammability notice.

    Its Data Matrix and its linear barcode hold the same tracking number (one
    code, said once), and its PDF417 holds binary data (never read out). Only
    the shape of the tracking number and ZIP code is checked, never their value.
    """
    import re

    if scan is None:
        pytest.skip("the real scanned page is not on this computer")
    codes = read_codes(scan)
    assert [code.kind for code in codes] == ["PDF417 code", "Data Matrix code"]
    binary, label = codes
    assert binary.text == "" and note(binary) == "PDF417 code: data that is not words"
    shipped = barcodes.tracking(label.text)
    assert shipped is not None
    number, zip_code = shipped
    assert re.fullmatch(r"9[2-5]\d{20}", number) and re.fullmatch(r"\d{5}", zip_code)
    assert spoken(codes) == (
        "2 codes: PDF417 code, data that is not words; "
        "Data Matrix code, a USPS tracking number. Alt+Enter shows them."
    )
    assert note(label) == f"Data Matrix code: USPS tracking number {number}, to ZIP code {zip_code}"
