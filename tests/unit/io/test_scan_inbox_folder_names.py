"""A file whose cut-down name ends in a space or dot still opens (2026-12-27).

Scan draws each PDF page into a working folder named after the first 20
characters of the file name. "The Weekly Avocet - #733.pdf" cut to
"The Weekly Avocet - ", and Windows drops a trailing space from a folder it
creates, so the next write into that path failed and the PDF "could not be
opened".
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.io.scanning import inbox

pdfium = pytest.importorskip("pypdfium2")


def _pdf(path: Path, pages: int = 2) -> Path:
    document = pdfium.PdfDocument.new()
    for _ in range(pages):
        document.new_page(612.0, 792.0)
    document.save(str(path))
    document.close()
    return path


@pytest.mark.parametrize(
    ("stem", "expected"),
    [
        ("The Weekly Avocet - #733", "The Weekly Avocet -"),
        ("Notes from the meeting...", "Notes from the meeti"),
        ("short.", "short"),
        ("   ", "file"),
    ],
)
def test_the_folder_part_never_ends_in_a_space_or_dot(stem: str, expected: str) -> None:
    assert inbox._folder_part(Path(f"{stem}.pdf")) == expected


def test_a_pdf_whose_cut_name_ends_in_a_space_opens(tmp_path: Path) -> None:
    source = _pdf(tmp_path / "The Weekly Avocet - #733.pdf")
    work = tmp_path / "work"
    work.mkdir()

    pages = inbox.expand([source], work)

    assert [page.name for page in pages] == [
        "The Weekly Avocet - #733.pdf, page 1",
        "The Weekly Avocet - #733.pdf, page 2",
    ]


def test_a_text_file_whose_cut_name_ends_in_a_space_opens(tmp_path: Path) -> None:
    source = tmp_path / "Shopping list for - the week.txt"
    source.write_text("Milk and bread.\n", encoding="utf-8")
    work = tmp_path / "work"
    work.mkdir()

    assert inbox.expand([source], work)
