"""QUILL Scan reads Kurzweil 1000 documents (.kes): the reader, ported from Dotted Page, and the
way their pages come into a Scan document (``inbox.expand``)."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest
from PIL import Image

from quill.core.error_codes import CodedError
from quill.io.scanning import inbox, kurzweil
from quill.io.scanning.compound_file import CompoundFile, CompoundFileError
from quill.io.scanning.document import ScanPage
from tests.unit.io.kes_fixture import (
    BODY,
    HEADING,
    SECTOR,
    book,
    boxed,
    compound_file,
    rtf,
    scan,
    values,
)

# --- the compound file -----------------------------------------------------------------------


def test_streams_large_and_small_are_read(tmp_path: Path) -> None:
    large, small = bytes(range(256)) * 40, b"short stream"
    path = tmp_path / "a.cfb"
    path.write_bytes(compound_file({"Big": large, "Folder/Small": small, "Folder/Empty": b""}))
    with CompoundFile(path) as cfb:
        assert cfb.read("Big") == large
        assert cfb.read("folder/SMALL") == small  # names are compared ignoring case
        assert cfb.read("Folder/Empty") == b""
        assert cfb.storages() == ["Folder"]
        assert not cfb.exists("Folder/Missing")
        with pytest.raises(CompoundFileError):
            cfb.read("Missing")


def test_the_reader_agrees_with_olefile(tmp_path: Path) -> None:
    olefile = pytest.importorskip("olefile")
    path = book(tmp_path / "book.kes")
    reference = olefile.OleFileIO(str(path))
    try:
        with CompoundFile(path) as cfb:
            for parts in reference.listdir():
                name = "/".join(parts)
                assert cfb.read(name) == reference.openstream(name).read(), name
    finally:
        reference.close()


def test_a_file_copied_part_way_is_refused(tmp_path: Path) -> None:
    """What is there is read; a stream the copy did not reach the end of is refused, not short."""
    whole = compound_file({"Small": b"small", "Big": bytes(9000)})
    path = tmp_path / "part.cfb"
    path.write_bytes(whole[: len(whole) - 3 * SECTOR])
    with CompoundFile(path) as cfb:
        assert cfb.read("Small") == b"small"
        with pytest.raises(CompoundFileError):
            cfb.read("Big")


def test_a_chain_that_goes_round_is_refused(tmp_path: Path) -> None:
    data = bytearray(compound_file({"Big": bytes(5000)}))
    last = len(data) // SECTOR - 2  # the last sector's number (sector 0 follows the header)
    struct.pack_into("<I", data, SECTOR + 4 * last, last)
    path = tmp_path / "loop.cfb"
    path.write_bytes(bytes(data))
    with CompoundFile(path) as cfb, pytest.raises(CompoundFileError):
        cfb.read("Big")


def test_a_short_last_sector_is_read(tmp_path: Path) -> None:
    """Kurzweil can leave the file's last sector incomplete; what the stream needs is there."""
    data = bytes(range(200)) * 30
    whole = compound_file({"Big": data})
    path = tmp_path / "short.cfb"
    path.write_bytes(whole[: len(whole) - (SECTOR - len(data) % SECTOR)])
    with CompoundFile(path) as cfb:
        assert cfb.read("Big") == data


def test_other_files_are_not_compound_files(tmp_path: Path) -> None:
    path = tmp_path / "text.kes"
    path.write_text("not a compound file " * 40)
    with pytest.raises(CompoundFileError):
        CompoundFile(path)


def test_both_errors_carry_their_own_codes() -> None:
    assert issubclass(kurzweil.KesError, CompoundFileError)
    assert issubclass(CompoundFileError, CodedError)
    assert kurzweil.KesError.code != CompoundFileError.code


# --- value streams and RTF -------------------------------------------------------------------


def test_the_last_value_of_a_name_counts() -> None:
    data = values(Count=1, Name="first") + values(Count=2)[len(kurzweil.VALUES_MAGIC) :]
    assert kurzweil.read_values(data) == {"Count": 2, "Name": "first"}
    # a kind of value it does not know (99) ends the stream, keeping what came before
    assert kurzweil.read_values(data + b"\x02\x00X\x00\x63\x00") == {"Count": 2, "Name": "first"}
    assert kurzweil.tags({"Tag": "K1Conf=98.74;K1Res=300"}) == {"K1Conf": "98.74", "K1Res": "300"}
    with pytest.raises(kurzweil.KesError):
        kurzweil.read_values(b"something else")


def test_words_have_their_boxes_and_lines() -> None:
    text = kurzweil.read_rtf(
        rtf(boxed(HEADING) + b"\\softline \\par " + boxed(BODY) + b"\\softline \\par ")
    )
    lines = [[token.text for token in line.tokens] for line in text.lines]
    assert lines == [["Chapter", "One"], ["The", "first", "line."]]
    assert text.lines[0].tokens[1].box == kurzweil.Box(320, 100, 420, 150)
    assert [line.paragraph for line in text.lines] == [0, 1]
    assert text.language == 1033
    assert text.text == "Chapter One\n\nThe first line."


def test_tables_of_fonts_and_colors_are_not_text() -> None:
    assert kurzweil.read_rtf(rtf(b"Text")).text == "Text"


def test_characters_in_hex_unicode_and_other_code_pages() -> None:
    # The space after a control word ends it and is not text. \f1 is Central European, where
    # 0xB9 is a with an ogonek.
    text = kurzweil.read_rtf(rtf(b"caf\\'e9 \\u8364?5 \\emdash \\f1 \\'b9"))
    assert text.text == "café €5 —ą"


def test_a_word_the_rtf_wraps_is_one_word() -> None:
    """RTF writers break their own lines anywhere, even in a word: those breaks are not text."""
    page = kurzweil.read_rtf(rtf(b"{\\*\\kesr 1,1,90,20}Intro\r\nduction"))
    assert page.lines[0].tokens[0].text == "Introduction"


def test_one_box_over_several_words_is_shared_out() -> None:
    tokens = kurzweil.read_rtf(rtf(b"{\\*\\kesr 0,0,110,20}ab cdefgh")).lines[0].tokens
    assert [token.text for token in tokens] == ["ab", "cdefgh"]
    first, second = tokens[0].box, tokens[1].box
    assert first is not None and second is not None
    assert first.x1 <= second.x0
    assert second.x1 == 110


def test_a_word_broken_at_a_line_end_is_joined_again() -> None:
    page = kurzweil.read_rtf(
        rtf(
            b"{\\*\\kesr 0,0,90,20}state {\\*\\kesr 100,0,150,20}con\\-\\softline "
            b"{\\*\\kesr 0,30,60,50}tract \\par "
        )
    )
    assert page.text == "state contract"


def test_a_line_kurzweil_did_not_end_is_found_by_its_boxes() -> None:
    """A word lower on the page than the last one starts a new line of the same paragraph."""
    page = kurzweil.read_rtf(rtf(boxed(HEADING) + boxed(BODY) + b"\\par "))
    assert page.text == "Chapter One\nThe first line."


def test_typed_text_has_paragraphs() -> None:
    page = kurzweil.read_rtf(rtf(b"Typed.\\par Again.\\par "))
    assert page.text == "Typed.\n\nAgain."


# --- the document ----------------------------------------------------------------------------


def test_pages_follow_the_sections_and_leave_out_deleted_ones(tmp_path: Path) -> None:
    with kurzweil.KesFile(book(tmp_path / "a.kes", order="2;0;")) as opened:
        assert opened.page_numbers() == [3, 1]  # the list numbers from 0; page 2 was deleted
        assert opened.version == "8.0"
        page = opened.page(1)
        assert page.confidence == 97.5
        assert page.dpi == 100


def test_a_compound_file_that_is_not_kurzweil_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "a.kes"
    path.write_bytes(compound_file({"WordDocument": bytes(100)}))
    with pytest.raises(kurzweil.KesError, match="not a Kurzweil 1000 document"):
        kurzweil.KesFile(path)


# --- into a Scan document --------------------------------------------------------------------


def test_scan_accepts_kurzweil_documents() -> None:
    assert inbox.accepted(Path("Old Book.KES"))


def test_a_kurzweil_book_becomes_pages_with_kurzweils_text(tmp_path: Path) -> None:
    pages = inbox.expand([book(tmp_path / "Old Book.kes")], tmp_path / "work")
    assert [page.name for page in pages] == [f"Old Book.kes, page {n}" for n in range(1, 5)]
    scanned, typed, empty, unscanned = pages

    assert scanned.text == "Chapter One\n\nThe first line."
    assert scanned.taken_from == "the Kurzweil 1000 document"
    assert scanned.notes == ()
    with Image.open(scanned.picture) as picture:
        assert picture.size == (850, 1100)
        assert picture.mode == "L"  # Group 4 black and white, as grayscale
        assert round(picture.info["dpi"][0]) == 100

    # Typed in Kurzweil: its text, on a blank letter-size page, and a note saying why.
    assert typed.text == "Typed in Kurzweil.\n\nSecond paragraph."
    assert typed.taken_from
    assert typed.notes == ("Kurzweil kept no picture of this page, so its picture is blank.",)
    with Image.open(typed.picture) as picture:
        assert picture.size == (2550, 3300)  # 8.5 by 11 inches at 300 dpi
        assert picture.getextrema() == (255, 255)

    # Kurzweil read the empty scan and found nothing: that is the page's reading.
    assert empty.text == "" and empty.taken_from
    # Neither scan nor text: kept, so the page numbers stay in step with Kurzweil's.
    assert unscanned.text == "" and unscanned.taken_from and unscanned.notes


def test_the_pages_become_scan_pages(tmp_path: Path) -> None:
    """Each picture passes the same checks a picture from a file does."""
    for number, incoming in enumerate(inbox.expand([book(tmp_path / "b.kes")], tmp_path / "w")):
        page = ScanPage(tmp_path / f"page-{number}.png")
        inbox.import_image(incoming.picture, page.image, 10**9)
        assert page.image.is_file()


def test_a_damaged_scan_keeps_its_page_and_its_text(tmp_path: Path) -> None:
    path = book(tmp_path / "a.kes", extra={"Page 1/Text Bitmap": b"II*\x00" + bytes(5000)})
    first = inbox.expand([path], tmp_path / "work")[0]
    assert first.text == "Chapter One\n\nThe first line."
    assert first.notes == ("Kurzweil's picture of this page could not be read, so it is blank.",)
    with Image.open(first.picture) as picture:
        assert picture.getextrema() == (255, 255)


def test_a_scan_without_text_is_left_for_scan_to_read(tmp_path: Path) -> None:
    """No RTF at all means Kurzweil never read the page: Scan reads it."""
    path = tmp_path / "a.kes"
    path.write_bytes(
        compound_file({
            "File Data": values(Main_Section_Count=1, Section_0_Pages="0;"),
            "Page 1/Text Bitmap": scan([]),
        })
    )
    [page] = inbox.expand([path], tmp_path / "work")
    assert page.taken_from == "" and page.text == ""


def test_other_files_called_kes_are_refused_by_name(tmp_path: Path) -> None:
    path = tmp_path / "Notes.kes"
    path.write_text("not a compound file " * 40)
    with pytest.raises(ValueError, match=r"Notes\.kes is not a Kurzweil 1000 document"):
        inbox.expand([path], tmp_path / "work")


def test_a_book_longer_than_a_document_is_refused_before_any_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(inbox, "MAX_PAGES", 3)
    work = tmp_path / "work"
    with pytest.raises(ValueError, match="has 4 pages, and a Scan document holds at most 3"):
        inbox.expand([book(tmp_path / "Long.kes")], work)
    assert not list(work.rglob("*.png"))


def test_stopping_keeps_the_pages_already_made(tmp_path: Path) -> None:
    asked = iter([False, False, False, True])  # once before the file, then before each page
    pages = inbox.expand([book(tmp_path / "a.kes")], tmp_path / "work", lambda: next(asked))
    assert len(pages) == 2
