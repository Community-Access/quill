"""The words go into the file: a described picture is read back, field by field.

Every way the Picture Maker saves a picture with words -- Save As with the AI
check's description, and Save with description with the chosen alternative
text -- must leave a file whose description a phone, Windows and a photo
library can read without QUILL. These tests open the saved bytes with readers
that are not the writer (Pillow's EXIF, PNG text chunks, the XMP parsed as XML)
and check each field: IPTC Alt Text (Accessibility), IPTC Extended Description
(Accessibility), XMP dc:description, EXIF ImageDescription and the Windows
Comments field. Synthetic pictures only.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

from quill.io.picture_metadata import write_accessible_copy

NS = {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "dc": "http://purl.org/dc/elements/1.1/",
    "iptc": "http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/",
}
ALT = "Mrs. Claus waves from Santa's sleigh."
LONG = "A watercolour card.\nSanta keeps his curly mustache; Mrs. Claus is clean-shaven."
XP_COMMENT = 0x9C9C
IMAGE_DESCRIPTION = 270


def source(folder: Path, kind: str = "PNG", name: str = "card") -> Path:
    path = folder / f"{name}.{'png' if kind == 'PNG' else 'jpg'}"
    Image.new("RGB", (48, 32), "navy").save(path, kind)
    return path


def xmp_of(data: bytes) -> ET.Element:
    """The one XMP packet in *data*, parsed; fails when there is none or two."""
    packets = re.findall(rb"<x:xmpmeta.*?</x:xmpmeta>", data, re.DOTALL)
    assert len(packets) == 1, f"expected one XMP packet, found {len(packets)}"
    return ET.fromstring(packets[0])


def alt_value(root: ET.Element, tag: str) -> str:
    """The x-default text of an rdf:Alt property such as dc:description."""
    found = root.find(f".//{tag}/rdf:Alt/rdf:li", NS)
    assert found is not None, f"{tag} is missing"
    return found.text or ""


@pytest.mark.parametrize("suffix", [".jpg", ".png"])
def test_every_field_holds_the_words(tmp_path, suffix):
    saved = write_accessible_copy(source(tmp_path), tmp_path / f"out{suffix}", ALT, LONG)
    data = saved.read_bytes()
    root = xmp_of(data)
    assert alt_value(root, "iptc:AltTextAccessibility") == ALT
    assert alt_value(root, "iptc:ExtDescrAccessibility") == LONG
    assert alt_value(root, "dc:description").startswith(ALT)
    assert "clean-shaven" in alt_value(root, "dc:description")
    with Image.open(saved) as picture:
        if suffix == ".jpg":
            exif = picture.getexif()
            assert exif[IMAGE_DESCRIPTION].startswith(ALT)  # iPhone Photos' caption
            comment = bytes(exif[XP_COMMENT]).decode("utf-16-le").rstrip("\x00")
            assert comment.startswith(ALT)  # Windows Explorer's Comments
        else:
            assert picture.text["Description"].startswith(ALT)
        assert picture.size == (48, 32)  # the picture itself is intact


def test_the_words_survive_a_reload_and_reencode_elsewhere(tmp_path):
    """A JPEG from a PNG source is re-encoded once and still carries its words."""
    saved = write_accessible_copy(source(tmp_path), tmp_path / "card.jpg", ALT)
    with Image.open(io.BytesIO(saved.read_bytes())) as picture:
        assert picture.format == "JPEG"
        assert picture.getexif()[IMAGE_DESCRIPTION] == ALT
    root = xmp_of(saved.read_bytes())
    assert root.find(".//iptc:ExtDescrAccessibility", NS) is None  # none was given


def test_awkward_characters_are_kept_and_never_break_the_file(tmp_path):
    words = 'Café "Noël" <sign> & a 5 € price, 雪'
    saved = write_accessible_copy(source(tmp_path), tmp_path / "x.png", words, words + " more")
    root = xmp_of(saved.read_bytes())  # still well-formed XML
    assert alt_value(root, "iptc:AltTextAccessibility") == words
    jpeg = write_accessible_copy(source(tmp_path), tmp_path / "x.jpg", words)
    with Image.open(jpeg) as picture:
        exif = picture.getexif()
        # EXIF ImageDescription is ASCII by the standard: accents fold, nothing breaks.
        assert exif[IMAGE_DESCRIPTION].startswith("Cafe")
        assert bytes(exif[XP_COMMENT]).decode("utf-16-le").rstrip("\x00") == words
    assert alt_value(xmp_of(jpeg.read_bytes()), "iptc:AltTextAccessibility") == words


def test_a_jpeg_source_keeps_its_pixels_byte_for_byte(tmp_path):
    original = source(tmp_path, "JPEG")
    saved = write_accessible_copy(original, tmp_path / "copy.jpg", ALT)
    scan = original.read_bytes()
    image_data = scan[scan.index(b"\xff\xda") :]  # from the start of the scan data
    assert saved.read_bytes().endswith(image_data)


def test_an_xmp_packet_already_there_is_merged_not_doubled(tmp_path):
    first = write_accessible_copy(source(tmp_path), tmp_path / "one.jpg", "First words.")
    again = write_accessible_copy(first, tmp_path / "two.jpg", ALT, LONG)
    root = xmp_of(again.read_bytes())
    assert alt_value(root, "dc:description").startswith(ALT)
    assert "First words." not in alt_value(root, "dc:description")


def test_the_source_is_never_changed_and_never_replaced(tmp_path):
    original = source(tmp_path)
    before = original.read_bytes()
    beside = write_accessible_copy(original, original, ALT)
    assert beside != original and original.read_bytes() == before
    assert b"AltTextAccessibility" not in before


def test_the_picture_makers_save_as_puts_the_check_inside(tmp_path):
    """Save As in the Picture Maker: the AI check's description, without its verdict."""
    from quill.ui.picture_maker_keep import CHECK_MARK, save_with_words

    text = f"Asked for: a card{CHECK_MARK}Yes. Mrs. Claus is clean-shaven. Santa waves."
    target = tmp_path / "kept.jpg"
    target.write_bytes(b"an older file the person chose to replace")
    said = save_with_words(source(tmp_path), target, text)
    assert said == "Saved kept.jpg, with its description inside."
    root = xmp_of(target.read_bytes())
    assert alt_value(root, "iptc:AltTextAccessibility") == "Mrs. Claus is clean-shaven."
    assert alt_value(root, "iptc:ExtDescrAccessibility") == (
        "Mrs. Claus is clean-shaven. Santa waves."
    )
    assert "Yes" not in alt_value(root, "dc:description")


def test_the_tag_windows_save_with_description_writes_the_chosen_words(
    tmp_path, wx_session_app, monkeypatch
):
    """Save with description in Picture tag and alt text: the edited alt, and Long."""
    import wx

    from quill.ui import dialog_contract
    from quill.ui.picture_tag_dialog import PictureTagDialog

    target = tmp_path / "chosen.jpg"

    class Picker:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def GetPath(self):
            return str(target)

    monkeypatch.setattr(wx, "FileDialog", Picker)
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *a, **k: wx.ID_OK)
    parent = wx.Frame(None)
    spoken: list[str] = []
    dialog = PictureTagDialog(parent, source(tmp_path), ask=None, announce=spoken.append)
    try:
        dialog.drafts["Long"] = LONG
        dialog.alt.SetValue("My own words for the card.")
        dialog.save_described()
        assert spoken[-1] == "Saved chosen.jpg with its description inside."
        root = xmp_of(target.read_bytes())
        assert alt_value(root, "iptc:AltTextAccessibility") == "My own words for the card."
        assert alt_value(root, "iptc:ExtDescrAccessibility") == LONG
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_nothing_is_saved_without_words(tmp_path, wx_session_app):
    import wx

    from quill.ui.picture_tag_dialog import PictureTagDialog

    parent = wx.Frame(None)
    spoken: list[str] = []
    dialog = PictureTagDialog(parent, source(tmp_path), ask=None, announce=spoken.append)
    try:
        dialog.save_described()
        assert spoken[-1] == "Write the alternative text first; nothing was saved."
        assert list(tmp_path.glob("*.jpg")) == []
    finally:
        dialog.Destroy()
        parent.Destroy()
