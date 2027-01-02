"""Separate watch delivery never overwrites or mutates watched inputs."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PIL import Image

from quill.io import picture_metadata
from quill.io.picture_xmp import picture_words
from quill.io.scanning.alt_text import FROM_FILE_NOTE
from quill.io.scanning.session import read_session
from quill.io.scanning.watch_delivery import deliver_separate_document
from quill.io.scanning.watched_folders import SEPARATE_DOCUMENT, StagedScan, WatchedFolders
from tests.unit.io.kes_fixture import book


def item(staged: Path, original: Path, item_id: str = "a" * 32) -> StagedScan:
    return StagedScan(item_id, original, "profile", SEPARATE_DOCUMENT, "ready", staged, 1, "")


def unpack(document: Path, destination: Path):
    destination.mkdir()
    return read_session(document, destination)[0]


def test_image_alt_text_source_provenance_and_no_ocr(tmp_path):
    original = tmp_path / "source.png"
    Image.new("RGB", (20, 20), "white").save(original)
    staged = tmp_path / "staged.png"
    picture_metadata.write_described_copy(original, staged, picture_words("A white page."))
    before_original, before_staged = original.read_bytes(), staged.read_bytes()
    output = tmp_path / "output"
    output.mkdir()

    document = deliver_separate_document(item(staged, original), output)
    assert document.name == f"scan-{'a' * 32}.qscan"
    [page] = unpack(document, tmp_path / "opened")
    assert page.alt_short == "A white page."
    assert page.alt_version == ""
    assert FROM_FILE_NOTE in page.notes
    assert f"Source file (1/1): {original}" in page.notes
    assert f"Watch item: {'a' * 32}" in page.notes
    assert page.source_file == ""  # Scan must not automatically recycle the original.
    assert not page.attempted and page.original == ""
    assert original.read_bytes() == before_original and staged.read_bytes() == before_staged

    assert deliver_separate_document(item(staged, original), output) == document
    assert original.read_bytes() == before_original and staged.read_bytes() == before_staged


def test_multipage_pdf_preserves_text_and_waiting_pages(tmp_path):
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pypdfium2")
    staged = tmp_path / "staged.pdf"
    pdf = fitz.open()
    words = "This page carries enough existing PDF text to preserve without recognizing it again."
    pdf.new_page(width=400, height=400).insert_text((20, 30), words, fontsize=8)
    pdf.new_page(width=100, height=100)
    pdf.save(staged)
    pdf.close()
    before = staged.read_bytes()
    original = tmp_path / "original.pdf"
    output = tmp_path / "out"
    output.mkdir()
    document = deliver_separate_document(item(staged, original), output)
    pages = unpack(document, tmp_path / "opened")
    assert len(pages) == 2
    assert pages[0].original == pages[0].corrected == words
    assert pages[0].attempted and "Text taken from the PDF, not read again." in pages[0].notes
    assert not pages[1].attempted and pages[1].original == ""
    assert all(f"Source file (1/1): {original}" in page.notes for page in pages)
    assert staged.read_bytes() == before


def test_multipage_kes_retains_text_and_notes(tmp_path):
    staged = book(tmp_path / "staged.kes")
    before = staged.read_bytes()
    original = tmp_path / "original.kes"
    output = tmp_path / "out"
    output.mkdir()
    document = deliver_separate_document(item(staged, original), output)
    pages = unpack(document, tmp_path / "opened")
    assert len(pages) == 4
    assert pages[0].original == "Chapter One\n\nThe first line."
    assert pages[1].original == "Typed in Kurzweil.\n\nSecond paragraph."
    assert "Text taken from the Kurzweil 1000 document, not read again." in pages[1].notes
    assert "Kurzweil kept no picture of this page, so its picture is blank." in pages[1].notes
    assert all(f"Source file (1/1): {original}" in page.notes for page in pages)
    assert staged.read_bytes() == before


def test_concurrent_target_and_unsupported_link_fail_closed(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (8, 8), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    target = output / f"scan-{scan.item_id}.qscan"
    link = watch_delivery.os.link

    def competing_link(completed, destination):
        target.write_bytes(b"other document")
        link(completed, destination)

    monkeypatch.setattr(watch_delivery.os, "link", competing_link)
    with pytest.raises(FileExistsError):
        deliver_separate_document(scan, output)
    assert target.read_bytes() == b"other document"
    target.unlink()

    def no_links(completed, destination):
        raise OSError("hard links unsupported")

    monkeypatch.setattr(watch_delivery.os, "link", no_links)
    monkeypatch.setattr(watch_delivery.os, "rename", no_links)
    with pytest.raises(OSError, match="unsupported"):
        deliver_separate_document(scan, output)
    assert not target.exists()
    assert list(output.iterdir()) == []
    assert scan.state == "ready"


@pytest.mark.skipif(os.name != "nt", reason="Windows' rename refuses a taken name")
def test_a_usb_stick_without_hard_links_still_gets_the_document(tmp_path, monkeypatch):
    """exFAT and FAT32 answer "Incorrect function" to a hard link."""
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (8, 8), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    target = output / f"scan-{scan.item_id}.qscan"

    def no_links(_completed, _destination):
        raise OSError("Incorrect function")

    def taken_first(_completed, _destination):
        target.write_bytes(b"other document")
        raise OSError("Incorrect function")

    monkeypatch.setattr(watch_delivery.os, "link", taken_first)
    with pytest.raises(FileExistsError):
        deliver_separate_document(scan, output)
    assert target.read_bytes() == b"other document"
    target.unlink()

    monkeypatch.setattr(watch_delivery.os, "link", no_links)
    assert deliver_separate_document(scan, output) == target
    assert list(output.iterdir()) == [target]


def test_page_failure_and_limits_leave_no_document(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    before = source.read_bytes()
    monkeypatch.setattr(watch_delivery, "MAX_SESSION", 1)
    with pytest.raises(ValueError):
        deliver_separate_document(scan, output)
    assert list(output.iterdir()) == []
    assert source.read_bytes() == before and scan.state == "ready"


def test_staged_input_change_prevents_publication(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    import_image = watch_delivery.import_image

    def changing_input(path, target, remaining):
        evidence = import_image(path, target, remaining)
        path.write_bytes(b"replacement")
        return evidence

    monkeypatch.setattr(watch_delivery, "import_image", changing_input)
    with pytest.raises(OSError, match="changed"):
        deliver_separate_document(item(source, source), output)
    assert list(output.iterdir()) == []


def test_save_failure_never_publishes_partial_document(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()

    def failed_save(path, pages, current):
        path.write_bytes(b"partial")
        raise OSError("disk full")

    monkeypatch.setattr(watch_delivery, "write_session", failed_save)
    with pytest.raises(OSError, match="disk full"):
        deliver_separate_document(item(source, source), output)
    assert list(output.iterdir()) == []


def test_restart_after_publication_confirms_same_document(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    link = watch_delivery.os.link
    rename = watch_delivery.os.rename

    def interrupt_after_link(completed, destination):
        link(completed, destination)
        raise OSError("interrupted after publishing")

    def interrupted_rename(*_args):
        raise OSError("interrupted after publishing")

    monkeypatch.setattr(watch_delivery.os, "link", interrupt_after_link)
    monkeypatch.setattr(watch_delivery.os, "rename", interrupted_rename)
    with pytest.raises(OSError, match="interrupted"):
        deliver_separate_document(scan, output)
    target = output / f"scan-{scan.item_id}.qscan"
    published = target.read_bytes()
    monkeypatch.setattr(watch_delivery.os, "link", link)
    monkeypatch.setattr(watch_delivery.os, "rename", rename)
    assert deliver_separate_document(scan, output) == target
    assert target.read_bytes() == published
    assert list(output.iterdir()) == [target]


def test_restart_rejects_modified_output_and_changed_staged_input(tmp_path):
    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    target = deliver_separate_document(scan, output)
    saved = target.read_bytes()
    target.write_bytes(b"unrelated file")
    with pytest.raises(FileExistsError, match="changed"):
        deliver_separate_document(scan, output)
    assert target.read_bytes() == b"unrelated file"
    target.write_bytes(saved)
    Image.new("RGB", (20, 20), "black").save(source)
    with pytest.raises(ValueError, match="does not match"):
        deliver_separate_document(scan, output)
    assert target.read_bytes() == saved


def test_restart_before_publication_retries_without_overwriting(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    link = watch_delivery.os.link
    rename = watch_delivery.os.rename

    def interrupt_before_link(*_args):
        raise OSError("interrupted before publishing")

    monkeypatch.setattr(watch_delivery.os, "link", interrupt_before_link)
    monkeypatch.setattr(watch_delivery.os, "rename", interrupt_before_link)
    with pytest.raises(OSError, match="interrupted"):
        deliver_separate_document(scan, output)
    assert list(output.iterdir()) == []
    monkeypatch.setattr(watch_delivery.os, "link", link)
    monkeypatch.setattr(watch_delivery.os, "rename", rename)
    assert deliver_separate_document(scan, output).is_file()


def test_missing_or_damaged_receipt_never_confirms_existing_document(tmp_path):
    source = tmp_path / "page.png"
    Image.new("RGB", (20, 20), "white").save(source)
    output = tmp_path / "out"
    output.mkdir()
    scan = item(source, source)
    target = output / f"scan-{scan.item_id}.qscan"
    target.write_bytes(b"unrelated")
    with pytest.raises(FileExistsError, match="no delivery receipt"):
        deliver_separate_document(scan, output)
    receipt = source.parent / f".delivery-{scan.item_id}.json"
    receipt.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid delivery receipt"):
        deliver_separate_document(scan, output)
    assert target.read_bytes() == b"unrelated"


def test_pdf_page_limit_refuses_partial_document(tmp_path, monkeypatch):
    from quill.io.scanning import watch_delivery

    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pypdfium2")
    source = tmp_path / "two.pdf"
    pdf = fitz.open()
    pdf.new_page(width=100, height=100)
    pdf.new_page(width=100, height=100)
    pdf.save(source)
    pdf.close()
    output = tmp_path / "out"
    output.mkdir()
    monkeypatch.setattr(watch_delivery, "MAX_PAGES", 1)
    with pytest.raises(ValueError, match="page count"):
        deliver_separate_document(item(source, source), output)
    assert list(output.iterdir()) == []


def test_rejects_nonready_invalid_id_and_missing_output(tmp_path):
    source = tmp_path / "page.png"
    Image.new("RGB", (8, 8), "white").save(source)
    scan = item(source, source)
    with pytest.raises(ValueError, match="output directory"):
        deliver_separate_document(scan, tmp_path / "missing")
    with pytest.raises(ValueError, match="ID"):
        deliver_separate_document(item(source, source, "../unsafe"), tmp_path)
    with pytest.raises(ValueError, match="ready"):
        deliver_separate_document(
            StagedScan(scan.item_id, source, "profile", "current_session", "ready", source, 1, ""),
            tmp_path,
        )


def test_real_watch_queue_stays_ready_until_caller_acknowledges(tmp_path):
    watched = tmp_path / "watched"
    watched.mkdir()
    original = watched / "page.jpg"
    Image.new("RGB", (20, 20), "white").save(original)
    original_bytes = original.read_bytes()
    output = tmp_path / "output"
    output.mkdir()
    state = tmp_path / "state"
    with WatchedFolders(state, settle_seconds=0) as backend:
        profile = backend.add_folder(watched, process_existing=True)
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        assert backend.stage_once()
        scan = backend.items("ready")[0]
        document = deliver_separate_document(scan, output)
        assert backend.items("ready")[0].item_id == scan.item_id
    with WatchedFolders(state, settle_seconds=0) as backend:
        scan = backend.items("ready")[0]
        assert deliver_separate_document(scan, output) == document
        assert backend.items("ready")[0].item_id == scan.item_id
        assert backend.acknowledge(scan.item_id)
        assert original.read_bytes() == original_bytes
