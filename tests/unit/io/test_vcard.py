from __future__ import annotations

import os
from pathlib import Path

import pytest

from quill.io.scanning.contact_fields import Contact, parse_contact_qr
from quill.io.vcard import export_contacts, render_vcards


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_unicode_folding_and_escaped_fields(version: str) -> None:
    contact = Contact(
        first_name="Jäne",
        last_name="Example",
        company="A; B, C",
        mobile_phones=("+15555551212",),
        emails=("jane@example.invalid",),
        address="Sample street\nSample city",
        note="é" * 100 + "\r\nBEGIN:VCARD",
    )
    output = render_vcards([contact], version=version)
    assert all(len(line) <= 75 for line in output.split(b"\r\n"))
    assert output.count(b"BEGIN:VCARD") == 2  # the second is an escaped literal
    assert output.count(b"\r\nBEGIN:VCARD") == 0
    assert b"ORG:A\\; B\\, C" in output
    result = parse_contact_qr(output.decode())
    assert result is not None
    assert result.first_name == "Jäne"
    assert result.mobile_phones == contact.mobile_phones
    assert result.emails == contact.emails
    assert result.note == ""


def test_single_file_and_no_overwrite(tmp_path: Path) -> None:
    path = tmp_path / "contacts.vcf"
    contacts = [Contact(first_name="Jane"), Contact(first_name="Jo")]
    assert export_contacts(contacts, path) == (path,)
    before = path.read_bytes()
    assert before.count(b"BEGIN:VCARD") == 2
    with pytest.raises(FileExistsError):
        export_contacts([Contact(first_name="Someone")], path)
    assert path.read_bytes() == before


def test_separate_files_collision_and_no_path_traversal(tmp_path: Path) -> None:
    contacts = [Contact(first_name="../NUL"), Contact(first_name="../NUL")]
    paths = export_contacts(contacts, tmp_path, separate=True)
    assert len(set(paths)) == 2
    assert all(p.parent == tmp_path and p.suffix == ".vcf" for p in paths)
    assert not list(tmp_path.glob(".quill-contact-*"))


def test_batch_rolls_back_on_racing_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    link = os.link
    collision = tmp_path / "Bob.vcf"

    def racing_link(source, target):
        if target == collision:
            collision.write_bytes(b"independent file")
        return link(source, target)

    monkeypatch.setattr(os, "link", racing_link)
    with pytest.raises(FileExistsError):
        export_contacts(
            [Contact(first_name="Alice"), Contact(first_name="Bob")], tmp_path, separate=True
        )
    assert not (tmp_path / "Alice.vcf").exists()
    assert collision.read_bytes() == b"independent file"
    assert not list(tmp_path.glob(".quill-contact-*"))


@pytest.mark.parametrize(
    "contact",
    [
        Contact(),
        Contact(first_name="A\x00B"),
        Contact(first_name="A", website="https://x\nEND:VCARD"),
    ],
)
def test_invalid_export_does_not_write(tmp_path: Path, contact: Contact) -> None:
    with pytest.raises(ValueError):
        export_contacts([contact], tmp_path / "contacts.vcf")
    assert not list(tmp_path.iterdir())
