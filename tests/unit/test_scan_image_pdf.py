"""QUILL Scan's images-only PDF: the pictures as scanned, sized and coloured right, no text."""

import threading

import pytest
from PIL import Image

from quill.io.scanning.image_pdf import ImagePage, export_image_pdf, page_dpi

pypdf = pytest.importorskip("pypdf")


def export(pages, target, **kwargs):
    return export_image_pdf(pages, target, threading.Event(), **kwargs)


def sizes(target):
    reader = pypdf.PdfReader(target)
    return [(float(p.mediabox.width), float(p.mediabox.height)) for p in reader.pages]


def only_image(target, index=0):
    (image,) = pypdf.PdfReader(target).pages[index].images
    return image.image


def test_a_300_dpi_scan_is_a_letter_page_in_grey(tmp_path):
    scan = tmp_path / "scan.png"
    Image.new("L", (2550, 3300), 230).save(scan)  # no resolution in the file
    target = tmp_path / "letter.pdf"
    assert export([ImagePage(scan, 0, 300)], target, title="Electric bill") == 1
    assert sizes(target) == [(612.0, 792.0)]
    assert only_image(target).mode == "L"
    reader = pypdf.PdfReader(target)
    assert reader.metadata.title == "Electric bill"
    assert reader.metadata.creator == "QUILL Scan"
    assert reader.trailer["/Root"]["/ViewerPreferences"]["/DisplayDocTitle"]
    assert reader.pages[0].extract_text().strip() == ""


def test_the_files_own_resolution_is_used_when_scan_did_not_ask(tmp_path):
    picture = tmp_path / "a5.png"
    Image.new("RGB", (874, 1240), (200, 30, 30)).save(picture, dpi=(150, 150))
    target = tmp_path / "a5.pdf"
    export([ImagePage(picture)], target)
    width, height = sizes(target)[0]
    assert round(width) == round(874 * 72 / 150) and round(height) == round(1240 * 72 / 150)
    assert only_image(target).mode == "RGB"  # colour stays colour


def test_a_photo_saying_72_dpi_is_fitted_to_a_letter_page_not_a_poster(tmp_path):
    photo = tmp_path / "photo.jpg"
    Image.effect_noise((4032, 3024), 60).convert("RGB").save(photo, dpi=(72, 72))
    target = tmp_path / "photo.pdf"
    export([ImagePage(photo)], target)
    width, height = sizes(target)[0]
    assert (round(width), round(height)) == (792, 594)  # landscape, 11 inches wide


def test_a_jpeg_goes_in_byte_for_byte_and_a_turned_one_is_turned(tmp_path):
    photo = tmp_path / "photo.jpg"
    Image.effect_noise((300, 200), 60).convert("RGB").save(photo, quality=70)
    target = tmp_path / "photo.pdf"
    export([ImagePage(photo), ImagePage(photo, 1)], target)
    reader = pypdf.PdfReader(target)
    first = reader.pages[0]["/Resources"]["/XObject"]["/Page"].get_object()
    assert first["/Filter"] == "/DCTDecode"
    assert first.get_data() == photo.read_bytes()
    assert reader.pages[1].images[0].image.size == (200, 300)


def test_text_and_line_art_is_lossless_and_black_and_white_stays_one_bit(tmp_path):
    form = tmp_path / "form.png"
    image = Image.new("L", (400, 500), 255)
    image.paste(0, (50, 50, 350, 60))
    image.save(form)
    bilevel = tmp_path / "signed.png"
    image.convert("1").save(bilevel)
    target = tmp_path / "form.pdf"
    export([ImagePage(form), ImagePage(bilevel)], target)
    reader = pypdf.PdfReader(target)
    xobject = reader.pages[0]["/Resources"]["/XObject"]["/Page"].get_object()
    assert xobject["/Filter"] == "/FlateDecode"
    assert reader.pages[0].images[0].image.tobytes() == image.tobytes()
    bits = reader.pages[1]["/Resources"]["/XObject"]["/Page"].get_object()
    assert bits["/BitsPerComponent"] == 1


def test_an_existing_file_is_never_replaced_unless_agreed(tmp_path):
    scan = tmp_path / "scan.png"
    Image.new("L", (100, 100), 200).save(scan)
    target = tmp_path / "taken.pdf"
    target.write_bytes(b"mine")
    with pytest.raises(FileExistsError):
        export([ImagePage(scan)], target)
    assert target.read_bytes() == b"mine"
    export([ImagePage(scan)], target, overwrite=True)
    assert target.read_bytes().startswith(b"%PDF")


def test_a_cancelled_export_writes_nothing_and_keeps_the_pictures(tmp_path):
    scan = tmp_path / "scan.png"
    Image.new("L", (100, 100), 200).save(scan)
    stop = threading.Event()
    stop.set()
    target = tmp_path / "never.pdf"
    with pytest.raises(ValueError, match="cancelled"):
        export_image_pdf([ImagePage(scan)], target, stop)
    assert not target.exists()
    assert scan.exists()
    assert [p.name for p in tmp_path.iterdir()] == ["scan.png"]  # no temporary left


def test_a_page_never_outgrows_what_a_viewer_shows():
    assert page_dpi((60000, 100), None, 0) >= 60000 / 200
    assert page_dpi((850, 1100), (100, 100), 0) == 100
    assert page_dpi((850, 1100), (100, 100), 300) == 300
    assert page_dpi((400, 300), None, 0) == 72  # a small picture stays small
