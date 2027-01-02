from __future__ import annotations

import os
from pathlib import Path

import pytest

from quill.io import vcard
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


@pytest.fixture(params=["rename", "create"])
def no_hard_links(request, monkeypatch: pytest.MonkeyPatch) -> str:
    """A USB stick: os.link answers as exFAT does (seen on a real exFAT drive)."""
    if request.param == "rename" and os.name != "nt":
        pytest.skip("Only Windows refuses to rename onto an existing file.")

    def refuse(source, target):
        raise OSError(22, "Incorrect function", str(source), 1, str(target))

    monkeypatch.setattr(os, "link", refuse)
    monkeypatch.setattr(vcard, "_RENAME_KEEPS_EXISTING", request.param == "rename")
    return request.param


@pytest.mark.parametrize("separate", [False, True])
def test_contacts_save_on_a_drive_without_hard_links(
    tmp_path: Path, no_hard_links: str, separate: bool
) -> None:
    contacts = [Contact(first_name="Alice"), Contact(first_name="Bob")]
    target = tmp_path if separate else tmp_path / "contacts.vcf"
    paths = export_contacts(contacts, target, separate=separate)
    assert sorted(tmp_path.iterdir()) == sorted(paths)  # and no working file left
    assert b"".join(path.read_bytes() for path in paths) == render_vcards(contacts)
    with pytest.raises(FileExistsError):
        export_contacts(contacts, target, separate=separate)
    assert b"".join(path.read_bytes() for path in paths) == render_vcards(contacts)


def test_without_hard_links_a_file_that_appears_meanwhile_is_kept(
    tmp_path: Path, no_hard_links: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    collision = tmp_path / "Bob.vcf"
    refuse = os.link

    def racing_link(source, target):
        if target == collision:
            collision.write_bytes(b"independent file")
        refuse(source, target)

    monkeypatch.setattr(os, "link", racing_link)
    with pytest.raises(FileExistsError):
        export_contacts(
            [Contact(first_name="Alice"), Contact(first_name="Bob")], tmp_path, separate=True
        )
    assert list(tmp_path.iterdir()) == [collision]
    assert collision.read_bytes() == b"independent file"


def test_a_stick_that_fills_up_leaves_no_half_written_contact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    staged = tmp_path / "staged.tmp"
    staged.write_bytes(b"BEGIN:VCARD")

    def full(_fd):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "fsync", full)
    with pytest.raises(OSError, match="No space"):
        vcard._copy_new(staged, tmp_path / "contacts.vcf")
    assert list(tmp_path.iterdir()) == [staged]
