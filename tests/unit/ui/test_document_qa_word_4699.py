"""Document Q&A reads a Word file's text, not its ZIP bytes (#4699 D125).

Synthetic documents only; no AI is called.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from quill.ui.ai_document_qa_dialog import read_document_for_questions


def _word(path: Path, paragraphs: list[str]) -> Path:
    docx = pytest.importorskip("docx")
    document = docx.Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))
    return path


def test_a_word_document_gives_its_text(tmp_path: Path) -> None:
    path = _word(tmp_path / "minutes.docx", ["The budget passed.", "Next meeting Tuesday."])
    text = read_document_for_questions(path)
    assert "The budget passed." in text
    assert "Next meeting Tuesday." in text
    assert "PK" not in text and "word/document.xml" not in text


def test_an_empty_word_document_is_refused(tmp_path: Path) -> None:
    path = _word(tmp_path / "blank.docx", [])
    with pytest.raises(ValueError, match="no text"):
        read_document_for_questions(path)


def test_a_word_bomb_is_refused_not_expanded(tmp_path: Path) -> None:
    from quill.core.safe_archive import DecompressionBombError

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", b"\0" * (4 * 1024 * 1024))
    path = tmp_path / "bomb.docx"
    path.write_bytes(buf.getvalue())
    with pytest.raises(DecompressionBombError):
        read_document_for_questions(path)


def test_a_binary_file_is_refused_and_text_still_reads(tmp_path: Path) -> None:
    binary = tmp_path / "photo.jpg"
    binary.write_bytes(b"\xff\xd8\xff\xe0\0\x10JFIF\0")
    with pytest.raises(ValueError, match="not a text document"):
        read_document_for_questions(binary)
    notes = tmp_path / "notes.md"
    notes.write_text("# Agenda\n\nItem one.", encoding="utf-8")
    assert read_document_for_questions(notes) == "# Agenda\n\nItem one."
