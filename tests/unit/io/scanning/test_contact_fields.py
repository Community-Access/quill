from __future__ import annotations

import pytest

from quill.io.scanning.contact_fields import Contact, parse_contact_qr, suggest_contact


def test_ocr_fields_and_provenance() -> None:
    text = (
        "Jane Example\nSample LLC\nProject Director\nTel: +1 555 555 1212\n"
        "Mobile: (555) 555-2222\nFax: 555.555.3333\n"
        "jane@example.invalid\nhttps://example.invalid\n"
        "123 Sample St\nPhoenix AZ 85001"
    )
    result = suggest_contact(text)
    assert result.contact == Contact(
        first_name="Jane",
        last_name="Example",
        company="Sample LLC",
        job_title="Project Director",
        work_phones=("+1 555 555 1212",),
        mobile_phones=("(555) 555-2222",),
        faxes=("555.555.3333",),
        emails=("jane@example.invalid",),
        website="https://example.invalid",
        address="123 Sample St\nPhoenix AZ 85001",
    )
    assert result.provenance["first_name"].startswith("OCR suggestion")
    assert result.provenance["emails"].startswith("OCR text")


def test_ambiguity_does_not_invent() -> None:
    result = suggest_contact("Example Studio\nJane Example\nWelcome Today")
    assert result.contact.first_name == result.contact.last_name == ""
    assert result.contact.note == ""
    assert result.warnings


def test_qr_precedence_and_blank_note() -> None:
    qr = (
        "BEGIN:VCARD\r\nVERSION:3.0\r\nN:Exämple;Jäne;;;\r\n"
        "FN:Jäne Exämple\r\nORG:Sample\\; LLC\r\n"
        "TEL;TYPE=WORK,VOICE:+15555551212\r\nTEL;TYPE=CELL:+15555552222\r\n"
        "TEL;TYPE=FAX:+15555553333\r\nEMAIL:jane@example.invalid\r\n"
        "ADR:;;123 Sample St;Phoenix;AZ;85001;US\r\nNOTE:Private note\r\nEND:VCARD"
    )
    result = suggest_contact("OCR Name\nwrong@example.invalid\nTitle: Director", [qr])
    assert result.contact.first_name == "Jäne"
    assert result.contact.company == "Sample; LLC"
    assert result.contact.work_phones == ("+15555551212",)
    assert result.contact.mobile_phones == ("+15555552222",)
    assert result.contact.faxes == ("+15555553333",)
    assert result.contact.emails == ("jane@example.invalid",)
    assert result.contact.address == "123 Sample St, Phoenix, AZ, 85001, US"
    assert result.contact.job_title == "Director"
    assert result.contact.note == ""
    assert result.provenance["company"].startswith("Contact QR")
    assert result.provenance["job_title"].startswith("OCR")


def test_vcard_folding_and_mecard() -> None:
    qr = "BEGIN:VCARD\nVERSION:4.0\nFN:Jane Ex\n ample\nTEL;TYPE=cell:tel:+15555551212\nEND:VCARD"
    assert parse_contact_qr(qr) == Contact(
        first_name="Jane", last_name="Example", mobile_phones=("+15555551212",)
    )
    assert parse_contact_qr(
        "MECARD:N:Smith,Jane;TEL:5555551212;EMAIL:jane@example.invalid;;"
    ) == Contact(
        first_name="Jane",
        last_name="Smith",
        work_phones=("5555551212",),
        emails=("jane@example.invalid",),
    )


def test_conflicting_qr_does_not_merge_identities() -> None:
    result = suggest_contact(
        "Name: Review Person", ["MECARD:N:A,Example;;", "MECARD:N:B,Example;;"]
    )
    assert result.contact.first_name == "Review"
    assert result.warnings
    assert not any(v.startswith("Contact QR") for v in result.provenance.values())


@pytest.mark.parametrize(
    "payload",
    [
        "https://example.invalid",
        "BEGIN:VCARD\nN:Name;First",
        "MECARD:N:Name;",
        "BEGIN:VCARD\nEND:VCARD",
        "x" * 65537,
    ],
)
def test_noncontact_malformed_and_overlong_codes(payload: str) -> None:
    assert parse_contact_qr(payload) is None


def test_qr_image(tmp_path) -> None:
    zxing = pytest.importorskip("zxingcpp")
    image = pytest.importorskip("PIL.Image")
    from quill.io.scanning.contact_fields import read_contact_qr_payloads

    payload = "BEGIN:VCARD\nVERSION:3.0\nN:Example;Jane;;;\nEND:VCARD"
    barcode = zxing.create_barcode(payload, zxing.BarcodeFormat.QRCode)
    picture = image.fromarray(zxing.write_barcode_to_image(barcode, scale=4))
    path = tmp_path / "synthetic.png"
    picture.save(path)
    assert read_contact_qr_payloads(path) == (payload,)
