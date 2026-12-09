"""The one writer and reader of a picture's words, format by format and field by field.

Each cell of the matrix in ``quill/io/picture_metadata.py`` (and the QUILL
Studio PRD) has a test here: every field written into a JPEG, PNG, TIFF and
WebP copy is read back -- by QUILL's reader and, where Pillow knows the field,
by Pillow -- and the pixels, every page and every animation frame are the
same as the source's. HEIC, GIF and BMP are refused in words. Synthetic
pictures only (#2278, #2279, #2281).
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

import pytest
from PIL import Image

from quill.io import picture_metadata as pm
from quill.io.picture_description_read import read_description
from quill.io.picture_xmp import (
    ALT_TEXT_LIMIT,
    DescribedCopyError,
    Provenance,
    merged_xmp_packet,
    picture_words,
    read_xmp_fields,
    shorten_at_sentences,
)

LONG = (
    "Mrs. Okafor stands at the open door of a red brick house, holding a wreath of holly. "
    "Snow lies on the steps and on the hedge beside them. A ginger cat watches from the "
    "window above, its tail curled around a potted fern. Two children in bright coats are "
    "building a snowman on the lawn, which is already taller than the younger one."
)
NON_ASCII = 'Café "Noël" <sign> & a 5 € price, 雪 — مرحبا'
PROVENANCE = Provenance(
    origin="edited",
    described_by="My own key (Anthropic)",
    model="claude-sonnet-5",
    style="Accessibility",
    described_at="2026-12-09T10:00:00",
    edited_at="2026-12-09T11:30:00",
    app="QUILL Studio",
)
FORMATS = [
    ("JPEG", ".jpg", {}),
    ("PNG", ".png", {}),
    ("TIFF", ".tif", {}),
    ("WEBP", ".webp", {"quality": 80}),
    ("WEBP", ".webp", {"lossless": True}),
]
IDS = ["jpeg", "png", "tiff", "webp-lossy", "webp-lossless"]


def _source(folder: Path, fmt: str, suffix: str, options: dict) -> Path:
    path = folder / f"source{suffix}"
    mode = "RGBA" if fmt in ("PNG", "WEBP") else "RGB"
    image = Image.new(mode, (64, 40), (200, 30, 90, 255) if mode == "RGBA" else (200, 30, 90))
    image.paste((10, 120, 240) + ((128,) if mode == "RGBA" else ()), (32, 0, 64, 40))
    image.save(path, fmt, **options)
    return path


def _pixels(path: Path) -> bytes:
    with Image.open(path) as opened:
        opened.load()
        return opened.tobytes()


@pytest.mark.parametrize(("fmt", "suffix", "options"), FORMATS, ids=IDS)
def test_every_field_round_trips_and_the_pixels_stay(tmp_path, fmt, suffix, options) -> None:
    source = _source(tmp_path, fmt, suffix, options)
    before = source.read_bytes()
    words = picture_words(LONG, title="The front door", provenance=PROVENANCE)
    copy = pm.write_described_copy(source, tmp_path / "out" / f"copy{suffix}", words)
    assert source.read_bytes() == before  # the original is only read
    assert _pixels(copy) == _pixels(source)  # never re-encoded
    found = read_description(copy)
    assert found is not None
    assert found.description == LONG  # dc:description
    assert found.alt == words.alt and len(found.alt) <= ALT_TEXT_LIMIT  # IPTC alt text
    assert found.extended == LONG  # IPTC extended: the alt text was shortened
    assert found.title == "The front door"  # dc:title
    assert found.provenance == PROVENANCE and found.by_quill  # QUILL's namespace
    assert "XMP" in found.fields


@pytest.mark.parametrize(("fmt", "suffix"), [("JPEG", ".jpg"), ("TIFF", ".tif")])
def test_the_windows_fields_are_written_where_the_format_has_them(tmp_path, fmt, suffix) -> None:
    source = _source(tmp_path, fmt, suffix, {})
    copy = pm.write_described_copy(source, tmp_path / f"copy{suffix}", NON_ASCII)
    with Image.open(copy) as opened:
        exif = opened.getexif()
        assert exif[0x010E].startswith("Cafe")  # ImageDescription: ASCII, accents folded
        comment = bytes(exif[0x9C9C]).decode("utf-16-le").rstrip("\x00")
        assert comment == NON_ASCII  # XPComment: Windows Explorer's Comments
    assert read_description(copy).fields == ("XMP", "Windows comment", "EXIF")


def test_a_png_keeps_its_description_text_chunk(tmp_path) -> None:
    copy = pm.write_described_copy(_source(tmp_path, "PNG", ".png", {}), tmp_path / "c.png", "A")
    with Image.open(copy) as opened:
        assert opened.text["Description"] == "A"
    assert read_description(copy).fields == ("XMP", "PNG text")


def test_a_webp_carries_its_words_in_xmp_alone(tmp_path) -> None:
    source = tmp_path / "opaque.webp"
    Image.new("RGB", (30, 20), "teal").save(source, "WEBP", quality=80)
    data = source.read_bytes()
    assert data[12:16] in (b"VP8 ", b"VP8L")  # a simple WebP, with no VP8X header
    copy = pm.write_described_copy(source, tmp_path / "c.webp", "Two colours.")
    out = copy.read_bytes()
    assert out[12:16] == b"VP8X" and out[20] & 0x04  # the XMP flag is set
    assert struct.unpack("<I", out[4:8])[0] == len(out) - 8  # the RIFF size is right
    assert _pixels(copy) == _pixels(source)  # the new header changed no pixel
    assert read_description(copy).fields == ("XMP",)


@pytest.mark.parametrize(("fmt", "suffix", "options"), FORMATS, ids=IDS)
def test_non_ascii_words_survive_every_format(tmp_path, fmt, suffix, options) -> None:
    source = _source(tmp_path, fmt, suffix, options)
    copy = pm.write_described_copy(source, tmp_path / f"c{suffix}", NON_ASCII)
    found = read_description(copy)
    assert found.alt == NON_ASCII and found.description == NON_ASCII
    assert found.extended == ""  # short words need no extended description


def test_characters_xml_cannot_hold_are_dropped_and_the_words_kept(tmp_path) -> None:
    words = picture_words("A bell\x07 rings\x00 twice.")
    assert words.alt == "A bell rings twice."


@pytest.mark.parametrize(
    ("fmt", "suffix", "frames"),
    [("PNG", ".png", 3), ("WEBP", ".webp", 3), ("TIFF", ".tif", 3), ("GIF", ".gif", 0)],
)
def test_animated_and_many_page_pictures_keep_every_frame(tmp_path, fmt, suffix, frames) -> None:
    colours = ("red", "green", "blue")
    images = [Image.new("RGB", (20, 20), c) for c in colours]
    source = tmp_path / f"anim{suffix}"
    images[0].save(source, fmt, save_all=True, append_images=images[1:], duration=100)
    if not frames:
        with pytest.raises(DescribedCopyError, match="GIF pictures have no place"):
            pm.write_described_copy(source, tmp_path / f"c{suffix}", "A traffic light.")
        return
    copy = pm.write_described_copy(source, tmp_path / f"c{suffix}", "A traffic light.")
    with Image.open(source) as a, Image.open(copy) as b:
        assert b.n_frames == a.n_frames == frames
        for frame in range(frames):
            a.seek(frame)
            b.seek(frame)
            assert a.convert("RGB").tobytes() == b.convert("RGB").tobytes()
    assert read_description(copy).alt == "A traffic light."


@pytest.mark.parametrize("suffix", [".heic", ".heif", ".gif", ".bmp"])
def test_formats_that_cannot_carry_words_say_so(tmp_path, suffix) -> None:
    why = pm.cannot_carry(suffix)
    assert why.endswith(".") and why[0].isupper()
    if suffix in (".heic", ".heif"):
        assert "without changing the picture itself" in why and "JPEG copy" in why
    source = tmp_path / f"a{suffix}"
    source.write_bytes(b"not really a picture")
    with pytest.raises(DescribedCopyError, match="left out"):
        pm.write_described_copy(source, tmp_path / f"b{suffix}", "Words.")


def test_a_bigtiff_is_refused_in_words() -> None:
    with pytest.raises(DescribedCopyError, match="BigTIFF"):
        pm.with_words(b"II+\x00" + b"\x00" * 12, "Words.")


def test_words_too_long_for_a_jpeg_are_refused_never_cut(tmp_path) -> None:
    source = _source(tmp_path, "JPEG", ".jpg", {})
    huge = "雪" * 30_000  # about 90 KB as UTF-8: more than one XMP segment holds
    with pytest.raises(DescribedCopyError, match="too long"):
        pm.write_described_copy(source, tmp_path / "c.jpg", huge)
    copy = pm.write_described_copy(_source(tmp_path, "PNG", ".png", {}), tmp_path / "c.png", huge)
    assert read_description(copy).description == huge  # a PNG has room


def test_a_large_picture_is_never_decoded_to_read_its_words(tmp_path, monkeypatch) -> None:
    source = tmp_path / "big.png"
    Image.new("RGB", (6000, 4000), "white").save(source, compress_level=1)
    copy = pm.write_described_copy(source, tmp_path / "c.png", "A white wall.")
    monkeypatch.setattr(Image.Image, "load", lambda self: pytest.fail("decoded the pixels"))
    assert read_description(copy).alt == "A white wall."


# -- the words themselves ---------------------------------------------------------- #


def test_alt_text_of_250_characters_or_fewer_is_used_as_it_is() -> None:
    text = "A" * 240 + " is short."
    assert shorten_at_sentences(text) == text
    words = picture_words(text)
    assert words.alt == text and words.extended == "" and words.description == text


def test_longer_alt_text_is_whole_sentences_and_the_full_text_is_extended() -> None:
    words = picture_words(LONG)
    assert words.alt == (
        "Mrs. Okafor stands at the open door of a red brick house, holding a wreath of holly. "
        "Snow lies on the steps and on the hedge beside them. A ginger cat watches from the "
        "window above, its tail curled around a potted fern."
    )
    assert words.extended == LONG and words.description == LONG


def test_one_very_long_sentence_is_shortened_at_a_clause_never_through_a_word() -> None:
    sentence = "A long table set for a feast, " + "with plates and candles and bowls of fruit " * 8
    short = shorten_at_sentences(sentence)
    assert len(short) <= ALT_TEXT_LIMIT and short.endswith("…")
    assert sentence.startswith(short.rstrip("…"))
    assert short.rstrip("…").split()[-1] in sentence.split()


def test_an_abbreviation_is_not_the_end_of_a_sentence() -> None:
    text = "Dr. Lee and Mrs. Park wave. " + "x" * 240
    assert shorten_at_sentences(text) == "Dr. Lee and Mrs. Park wave."


def test_a_separate_extended_description_is_kept_as_written() -> None:
    words = picture_words("", alt="A card.", extended="A watercolour card of a robin.")
    assert words.alt == "A card." and words.extended == "A watercolour card of a robin."
    assert words.description == "A card.\n\nA watercolour card of a robin."


def test_no_words_at_all_is_refused() -> None:
    with pytest.raises(DescribedCopyError):
        picture_words("   ")


# -- merging and reading ------------------------------------------------------------ #

_THEIRS = (
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF '
    'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" '
    'xmlns:xmp="http://ns.adobe.com/xap/1.0/" '
    'xmlns:Iptc4xmpCore="http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/" xmp:Rating="5">'
    "<Iptc4xmpCore:Location>Harbour</Iptc4xmpCore:Location>"
    '<Iptc4xmpCore:AltTextAccessibility><rdf:Alt><rdf:li xml:lang="x-default">Old alt'
    "</rdf:li></rdf:Alt></Iptc4xmpCore:AltTextAccessibility>"
    "</rdf:Description></rdf:RDF></x:xmpmeta>"
)


def test_a_merge_replaces_the_old_accessibility_text_and_keeps_the_rest() -> None:
    merged = merged_xmp_packet(_THEIRS.encode(), picture_words("New alt."))
    text = merged.decode()
    assert "Old alt" not in text and 'xmp:Rating="5"' in text and "Harbour" in text
    assert read_xmp_fields(merged).alt == "New alt."


def test_words_written_by_another_app_are_read_and_not_called_quill_s(tmp_path) -> None:
    source = tmp_path / "phone.jpg"
    image = Image.new("RGB", (8, 8))
    exif = image.getexif()
    exif[0x9C9C] = "Grandma at the beach".encode("utf-16-le") + b"\x00\x00"
    out = io.BytesIO()
    image.save(out, "JPEG", exif=exif.tobytes())
    source.write_bytes(out.getvalue())
    found = read_description(source)
    assert found.alt == "Grandma at the beach" and not found.by_quill
    assert found.fields == ("Windows comment",)


def test_a_picture_with_no_words_and_an_unreadable_file_give_none(tmp_path) -> None:
    plain = tmp_path / "plain.png"
    Image.new("RGB", (4, 4)).save(plain)
    broken = tmp_path / "broken.jpg"
    broken.write_bytes(b"\xff\xd8 not a picture")
    assert read_description(plain) is None
    assert read_description(broken) is None
    assert read_description(tmp_path / "missing.jpg") is None


def test_the_reader_never_expands_an_entity() -> None:
    packet = (
        '<!DOCTYPE x [<!ENTITY big "aaaaaaaaaa">]><x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
        'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:description><rdf:Alt><rdf:li '
        'xml:lang="x-default">&big; &amp; tea</rdf:li></rdf:Alt></dc:description>'
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    )
    assert read_xmp_fields(packet).description == "&big; & tea"


def test_the_provenance_sentence_says_who_wrote_it_and_when_you_edited_it() -> None:
    assert PROVENANCE.sentence() == (
        "Written by AI (My own key (Anthropic), claude-sonnet-5, Accessibility style) on "
        "2026-12-09. Edited by you on 2026-12-09. Saved by QUILL Studio."
    )
    assert Provenance().sentence() == ""
