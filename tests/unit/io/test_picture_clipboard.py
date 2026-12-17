"""Copy Picture with Description's bytes (#2280): CF_HTML offsets, alt escaping, formats."""

from __future__ import annotations

import io
import os
import re
import struct
from pathlib import Path

import pytest
from PIL import Image

from quill.core.html_to_markdown import extract_cf_html_fragment
from quill.io import picture_clipboard as pc

HOSTILE = 'He said "hi" & <b>left</b>\'s\r\nnext line\tcafé — 日本 😀\x07\u200b\u202e end'


def _png(size=(30, 20), mode="RGBA", colour=(200, 30, 30, 128)) -> bytes:
    out = io.BytesIO()
    Image.new(mode, size, colour).save(out, "PNG")
    return out.getvalue()


def _jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (40, 10), (0, 90, 200)).save(out, "JPEG")
    return out.getvalue()


def _offsets(payload: bytes) -> dict[str, int]:
    header = payload.split(b"<html", 1)[0].decode("ascii")
    return {k: int(v) for k, v in re.findall(r"(\w+):(\d{10})\r\n", header)}


def _img_tag(payload: bytes) -> str:
    fragment = extract_cf_html_fragment(payload.decode("utf-8"))
    match = re.match(r"<img [^>]*>", fragment)
    assert match is not None
    return match.group(0)


# -- CF_HTML ------------------------------------------------------------------------ #


@pytest.mark.parametrize(
    "fragment",
    [
        '<img src="x.png" alt="a">',
        "",
        "<p>caf&#233;</p>",
        "<p>raw UTF-8 too: café 日本</p>",  # the builder counts bytes, not characters
    ],
)
def test_the_offsets_point_at_the_document_and_the_fragment(fragment: str) -> None:
    payload = pc.cf_html(fragment)
    at = _offsets(payload)
    assert set(at) == {"StartHTML", "EndHTML", "StartFragment", "EndFragment"}
    assert payload.startswith(b"Version:0.9\r\nStartHTML:")
    assert payload[at["StartHTML"] :].startswith(b"<html>")
    assert at["EndHTML"] == len(payload)
    assert payload[at["StartFragment"] : at["EndFragment"]] == fragment.encode("utf-8")
    assert payload[: at["StartFragment"]].endswith(b"<!--StartFragment-->")
    assert payload[at["EndFragment"] :].startswith(b"<!--EndFragment-->")
    assert payload.endswith(b"</html>")


def test_qills_own_reader_gets_the_fragment_back_by_marker_and_by_offset() -> None:
    fragment = pc.picture_fragment("data:image/png;base64,AAAA", pc.alt_text(HOSTILE))
    payload = pc.cf_html(fragment).decode("utf-8")
    assert extract_cf_html_fragment(payload) == fragment
    # Without the comment markers the reader falls back to the header offsets,
    # which are character offsets there: true because the fragment is ASCII.
    unmarked = payload.replace("<!--StartFragment-->", "#" * 20).replace(
        "<!--EndFragment-->", "#" * 18
    )
    assert extract_cf_html_fragment(unmarked) == fragment


# -- alt text ----------------------------------------------------------------------- #


def test_hostile_alt_text_cannot_leave_its_attribute_and_stays_ascii() -> None:
    payload = pc.build_payload(pc.HTML, _png(), HOSTILE)
    assert payload.html is not None
    tag = _img_tag(payload.html)
    assert tag.isascii()
    alt = re.search(r' alt="([^"]*)"', tag)
    assert alt is not None and tag.count('"') == 8  # src, alt, width, height: four pairs
    value = alt.group(1)
    assert "<" not in value and ">" not in value and "'" not in value
    assert "&quot;hi&quot; &amp; &lt;b&gt;left&lt;/b&gt;&#39;s next line" in value
    assert "caf&#233; &#8212; &#26085;&#26412; &#128512; end" in value
    # The bell, the zero-width space and the right-to-left override are gone,
    # and the line break became a space: alt text is one phrase.
    assert "&#7;" not in value and "&#8203;" not in value and "&#8238;" not in value
    assert "&#13;" not in value and "&#10;" not in value


def test_escape_html_handles_each_dangerous_character() -> None:
    assert pc.escape_html("a&b<c>d\"e'f") == "a&amp;b&lt;c&gt;d&quot;e&#39;f"
    assert pc.escape_html("é\n") == "&#233;&#10;"
    assert pc.escape_html("\x00\x1f\x7f") == ""


def test_a_decorative_picture_copies_with_alt_present_and_empty() -> None:
    payload = pc.build_payload(pc.HTML, _png(), "Words kept for later", purpose="Decorative")
    assert ' alt=""' in _img_tag(payload.html or b"")
    assert payload.text is None  # no description travels as words either
    assert pc.copied_sentence(pc.HTML, "Words", "decorative") == (
        "Copied the picture, marked decorative, with empty alt text."
    )


def test_a_picture_not_yet_described_still_has_an_alt_and_says_it_has_no_words() -> None:
    payload = pc.build_payload(pc.HTML, _png(), "  \n ")
    # Never a missing attribute: that is read as the address, a page of base64.
    assert ' alt=""' in _img_tag(payload.html or b"")
    assert pc.copied_sentence(pc.HTML, "") == (
        "Copied the picture with no alt text: it has no description yet."
    )


def test_a_page_not_yet_described_takes_its_read_text_as_alt_and_says_so() -> None:
    # QUILL Scan final testing, 2026-12-09: Word's View Alt Text was empty for a
    # scanned page, though the sheet (and the reader) expect its read text.
    payload = pc.build_payload(pc.HTML, _png(), "", paragraphs=["Dear Jane,\nThank you.", "Bob"])
    # The opening only: the whole text follows the picture as paragraphs.
    assert ' alt="Dear Jane, Thank you."' in _img_tag(payload.html or b"")
    assert pc.copied_sentence(pc.HTML, "", read_text="Dear Jane") == (
        "Copied the picture with the start of its read text as alt text, and the "
        "text after it: it has no description yet."
    )
    described = pc.build_payload(pc.HTML, _png(), "A letter", paragraphs=["Dear Jane"])
    assert ' alt="A letter"' in _img_tag(described.html or b"")
    decorative = pc.build_payload(
        pc.HTML, _png(), "", purpose="Decorative", paragraphs=["Dear Jane"]
    )
    assert ' alt=""' in _img_tag(decorative.html or b"")


def test_the_picture_travels_inside_the_html_as_a_png_data_uri() -> None:
    payload = pc.build_payload(pc.HTML, _jpeg(), "A blue bar")
    tag = _img_tag(payload.html or b"")
    assert 'src="data:image/png;base64,iVBOR' in tag
    assert 'width="40" height="10"' in tag
    assert payload.text == "A blue bar"


# -- each format -------------------------------------------------------------------- #


def test_each_choice_writes_only_its_own_formats(tmp_path: Path) -> None:
    picture = tmp_path / "p.png"
    picture.write_bytes(_png())
    made = {
        key: pc.build_payload(key, _png(), "A red square", file=picture).formats
        for key in (pc.HTML, pc.BITMAP, pc.PNG, pc.TEXT, pc.FILE, pc.EVERYTHING)
    }
    assert made == {
        pc.HTML: (pc.HTML, pc.TEXT),
        pc.BITMAP: (pc.BITMAP,),
        pc.PNG: (pc.PNG,),
        pc.TEXT: (pc.TEXT,),
        pc.FILE: (pc.FILE,),
        pc.EVERYTHING: (pc.HTML, pc.PNG, pc.BITMAP, pc.TEXT, pc.FILE),
    }


def test_text_keeps_paragraphs_and_adds_the_read_text() -> None:
    payload = pc.build_payload(
        pc.TEXT, _png(), "First\u200b line.\n\n\n\nSecond.", paragraphs=["Read text.", " "]
    )
    assert payload.text == "First line.\n\nSecond.\n\nRead text."


def test_nothing_to_copy_is_a_sentence_not_an_empty_clipboard() -> None:
    with pytest.raises(pc.NothingToCopyError) as raised:
        pc.build_payload(pc.TEXT, _png(), "kept words", purpose="Decorative")
    assert raised.value.args[0].startswith("This picture is marked Decorative")
    with pytest.raises(pc.NothingToCopyError):
        pc.build_payload(pc.TEXT, _png(), "")
    with pytest.raises(pc.NothingToCopyError):
        pc.build_payload(pc.FILE, _png(), "words")


def test_png_keeps_transparency_and_a_jpeg_is_converted() -> None:
    original = _png()
    assert pc.png_bytes(original) is original
    converted = pc.png_bytes(_jpeg())
    assert pc.picture_mime(converted) == "image/png"
    with Image.open(io.BytesIO(pc.build_payload(pc.PNG, original, "").png or b"")) as back:
        assert back.mode == "RGBA" and back.getpixel((0, 0))[3] == 128


def test_the_bitmap_is_a_cf_dib_with_no_file_header() -> None:
    dib = pc.dib_bytes(_png(size=(30, 20)))
    size, width, height, planes, bits = struct.unpack("<IiiHH", dib[:16])
    assert (size, width, height, planes, bits) == (40, 30, 20, 1, 24)
    assert not dib.startswith(b"BM")
    row = (30 * 3 + 3) // 4 * 4
    assert len(dib) >= 40 + row * 20


def test_the_file_is_a_dropfiles_list_of_wide_paths() -> None:
    paths = [Path(r"C:\Pictures\one.png"), Path(r"C:\Pictures\two é.png")]
    data = pc.dropfiles(paths)
    offset, x, y, nc, wide = struct.unpack("<IiiII", data[:20])
    assert (offset, x, y, nc, wide) == (20, 0, 0, 0, 1)
    names = data[20:].decode("utf-16-le")
    assert names == "C:\\Pictures\\one.png\0C:\\Pictures\\two é.png\0\0"


def test_mime_sniffing() -> None:
    assert pc.picture_mime(_png()) == "image/png"
    assert pc.picture_mime(_jpeg()) == "image/jpeg"
    assert pc.picture_mime(b"GIF89a....") == "image/gif"
    assert pc.picture_mime(b"RIFF\0\0\0\0WEBPVP8 ") == "image/webp"
    assert pc.picture_mime(b"nothing") == ""


# -- staging and words -------------------------------------------------------------- #


def test_a_staged_copy_has_a_safe_name_its_own_folder_and_old_ones_are_tidied(
    tmp_path: Path,
) -> None:
    old = tmp_path / "old"
    old.mkdir()
    os.utime(old, (1, 1))
    first = pc.stage_picture(_jpeg(), 'Page 1: a "bill" / letter?', tmp_path)
    second = pc.stage_picture(_png(), 'Page 1: a "bill" / letter?', tmp_path)
    assert first.name == "Page 1 a bill letter.png"
    assert first.parent != second.parent and first.read_bytes().startswith(b"\x89PNG")
    assert not old.exists()
    assert pc.safe_file_name("...") == "picture"


def test_each_format_says_what_was_copied_once() -> None:
    assert pc.copied_sentence(pc.HTML, "A cat") == (
        "Copied the picture with its description as alt text."
    )
    assert pc.copied_sentence(pc.FILE, "A cat") == "Copied the picture as a file."
    assert pc.copied_sentence(pc.TEXT, "A cat") == "Copied the description."
    assert pc.format_by_key("nonsense") is pc.FORMATS[0]
    assert len({f.label for f in pc.FORMATS}) == len(pc.FORMATS)


def test_a_staged_copy_carries_its_words_unless_decorative(tmp_path: Path) -> None:
    """Every way of copying a picture as a file puts the words in it (2026-12-09)."""
    described = pc.stage_picture(
        _png(), "Page 1", tmp_path, words="Riverbend Water Company bill"
    ).read_bytes()
    assert b"Riverbend Water Company bill" in described and b"Page 1" in described
    bare = pc.stage_picture(_png(), "Page 1", tmp_path).read_bytes()
    assert b"Riverbend" not in bare
    decorative = pc.stage_picture(
        _png(), "Page 1", tmp_path, words="A border", purpose="Decorative"
    ).read_bytes()
    assert b"A border" not in decorative


def test_read_text_alt_is_only_the_opening_when_the_text_follows() -> None:
    """The whole page in alt and again after the picture read it twice (2026-12-09)."""
    long = "Riverbend Water Company. " + "Amount due is fifty-eight dollars. " * 10
    alt = pc.read_text_alt(long + "\n\nSecond paragraph.")
    assert alt.startswith("Riverbend Water Company.") and len(alt) <= pc.READ_TEXT_ALT_LIMIT
    assert "Second paragraph" not in alt
    assert pc.read_text_alt("Words", "Decorative") == ""
