from threading import Event

import pytest
from PIL import Image

from quill.io.scanning.folder_documents import import_folder_documents
from quill.io.scanning.session import read_session


def picture(path, color="white"):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (20, 20), color).save(path)


def test_folder_import_order_collisions_failures_and_originals(tmp_path):
    source, output, work = (tmp_path / name for name in ("source", "out", "work"))
    source.mkdir()
    output.mkdir()
    work.mkdir()
    picture(source / "page 2.png")
    picture(source / "page 10.png")
    picture(source / "sub" / "page 2.png", "black")
    (source / "bad.png").write_bytes(b"not an image")
    (source / "notes.txt").write_text("private", encoding="utf-8")
    (source / ".hidden.png").write_bytes(b"hidden")
    collision = output / "page 10.qscan"
    collision.write_bytes(b"existing document")
    originals = {path: path.read_bytes() for path in source.rglob("*") if path.is_file()}
    progress = []
    results, stopped = import_folder_documents(
        source,
        output,
        work,
        subfolders=True,
        cancel=Event(),
        progress=lambda index, total, path: progress.append((index, total, path.name)),
    )
    assert not stopped
    assert [item.source.relative_to(source).as_posix() for item in results] == [
        ".hidden.png",
        "bad.png",
        "notes.txt",
        "page 2.png",
        "page 10.png",
        "sub/page 2.png",
    ]
    assert [item.status for item in results] == [
        "skipped",
        "failed",
        "saved",
        "saved",
        "failed",
        "failed",
    ]
    assert (output / "notes.qscan").is_file()
    assert progress[-1][:2] == (6, 6)
    assert collision.read_bytes() == b"existing document"
    assert all(path.read_bytes() == content for path, content in originals.items())
    opened = tmp_path / "opened"
    opened.mkdir()
    pages, _ = read_session(output / "page 2.qscan", opened)
    assert len(pages) == 1 and not pages[0].attempted
    assert str(source / "page 2.png") in " ".join(pages[0].notes)
    assert not any(note.startswith("Watch item:") for note in pages[0].notes)


def test_folder_import_keeps_pdf_pages_together_and_existing_text(tmp_path):
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pypdfium2")
    source, output, work = (tmp_path / name for name in ("source", "out", "work"))
    source.mkdir()
    output.mkdir()
    work.mkdir()
    pdf_path = source / "letter.pdf"
    pdf = fitz.open()
    text = "This page carries enough existing PDF text to preserve without reading it again."
    pdf.new_page(width=400, height=400).insert_text((20, 30), text, fontsize=8)
    pdf.new_page(width=100, height=100)
    pdf.save(pdf_path)
    pdf.close()
    before = pdf_path.read_bytes()
    results, stopped = import_folder_documents(
        source,
        output,
        work,
        subfolders=False,
        cancel=Event(),
        progress=lambda *_: None,
    )
    assert not stopped and [item.status for item in results] == ["saved"]
    opened = tmp_path / "opened"
    opened.mkdir()
    pages, _ = read_session(output / "letter.qscan", opened)
    assert len(pages) == 2 and pages[0].corrected == text and not pages[1].attempted
    assert pdf_path.read_bytes() == before


def test_folder_stop_keeps_finished_documents_and_limits_subfolders(tmp_path):
    source, output, work = (tmp_path / name for name in ("source", "out", "work"))
    source.mkdir()
    output.mkdir()
    work.mkdir()
    picture(source / "one.png")
    picture(source / "two.png")
    picture(source / "sub" / "three.png")
    stop = Event()
    results, stopped = import_folder_documents(
        source,
        output,
        work,
        subfolders=False,
        cancel=stop,
        progress=lambda *_: stop.set(),
    )
    assert stopped and len(results) == 1 and results[0].status == "saved"
    assert (output / "one.qscan").is_file()
    assert not (output / "two.qscan").exists()
    assert not (output / "three.qscan").exists()


def test_unavailable_folder_reports_error_without_outputs(tmp_path):
    with pytest.raises(ValueError, match="unavailable"):
        import_folder_documents(
            tmp_path / "missing",
            tmp_path,
            tmp_path,
            subfolders=False,
            cancel=Event(),
            progress=lambda *_: None,
        )
    assert list(tmp_path.iterdir()) == []
