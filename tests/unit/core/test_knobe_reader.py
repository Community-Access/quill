"""A ``.knobe.md`` opens read-only, as its text, with one result, in both editors (#4155)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from quill.core.document import Document
from quill.core.knobe import read_knobe
from quill.core.lite.open_prepare import PLAIN, prepare
from quill.io.export import UnsupportedSaveFormatError, write_document_as
from quill.io.open_read import opened_sentence, read_open_document

FIXTURES = Path(__file__).parent / "fixtures" / "knobe"


def _copy(tmp_path: Path, relative: str) -> Path:
    target = tmp_path / Path(relative).name
    shutil.copyfile(FIXTURES / relative, target)
    return target


def test_quill_opens_only_the_text_guarded_and_says_the_result_once(tmp_path: Path) -> None:
    path = _copy(tmp_path, "knobe-demo.knobe.md")
    before = path.read_bytes()
    document, book = read_open_document(path, path.suffix.lower())
    assert book is None
    assert "BEGIN KNOBE B64" not in document.text
    assert not document.text.startswith("---")
    assert document.text.strip()
    assert document.modified is False
    meta = document.source_metadata
    assert meta["read_only_guard"] is True and meta["source_kind"] == "knobe"
    said = opened_sentence(path.name, meta)
    assert said == (
        f"Opened {path.name}. Metadata and document text verified. The document text is "
        "shown, read-only. Document Provenance has the details."
    )
    assert path.read_bytes() == before  # opening never rewrites the file


def test_both_editors_show_the_same_text_and_say_the_same_sentence(tmp_path: Path) -> None:
    for relative in (
        "knobe-demo.knobe.md",
        "vectors/payload-modified.knobe.md",
        "vectors/body-modified.knobe.md",
        "vectors/multi-block.knobe.md",
        "vectors/unreadable.knobe.md",
    ):
        path = _copy(tmp_path, relative)
        document, _book = read_open_document(path, ".md")
        prepared = prepare(path, PLAIN)
        assert prepared.text == document.text, relative
        assert prepared.open_note == document.source_metadata["open_note"], relative
        assert prepared.mode == PLAIN


@pytest.mark.parametrize(
    ("vector", "expected"),
    [
        ("payload-modified", "Metadata seal does not match."),
        ("body-modified", "Document text differs from its seal."),
        ("unreadable", "Nothing was verified."),
    ],
)
def test_bad_news_is_in_the_sentence_said_at_open(vector: str, expected: str) -> None:
    opened = read_knobe(FIXTURES / "vectors" / f"{vector}.knobe.md")
    assert expected in opened.note
    assert "and document text verified" not in opened.note


def test_an_ambiguous_file_is_shown_whole_rather_than_guessed_at() -> None:
    opened = read_knobe(FIXTURES / "vectors" / "multi-block.knobe.md")
    assert opened.whole_file
    assert opened.text.count("-----BEGIN KNOBE B64-----") >= 2
    assert "The whole file is shown, read-only." in opened.note


def test_a_file_that_is_not_there_is_an_oserror(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        read_knobe(tmp_path / "gone.knobe.md")


def test_ordinary_text_is_never_written_under_a_knobe_name(tmp_path: Path) -> None:
    path = _copy(tmp_path, "knobe-demo.knobe.md")
    before = path.read_bytes()
    with pytest.raises(UnsupportedSaveFormatError):
        write_document_as(Document(text="edited", path=path), path)
    with pytest.raises(UnsupportedSaveFormatError):
        write_document_as(Document(text="new"), tmp_path / "Other.KNOBE.MD")
    assert path.read_bytes() == before
    assert not (tmp_path / "Other.KNOBE.MD").exists()
