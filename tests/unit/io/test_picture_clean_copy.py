import os
from xml.etree import ElementTree

import pytest
from PIL import Image, PngImagePlugin

from quill.io.picture_clean_copy import prepare_share_picture
from quill.io.picture_description_read import read_description


@pytest.mark.parametrize("fmt,ext", [("PNG", "png"), ("JPEG", "jpg")])
def test_share_round_trip(tmp_path, fmt, ext):
    source = tmp_path / "original.png"
    image = Image.new("RGBA", (80, 40), (255, 0, 0, 0))
    image.paste("blue", (40, 0, 80, 40))
    private = b"fictional-private-marker"
    tags = PngImagePlugin.PngInfo()
    tags.add_text("XML:com.adobe.xmp", private.decode())
    exif = Image.Exif()
    exif[270] = private.decode()
    exif[34853] = {1: "N", 2: (12, 3, 4)}
    tags.add_text("Raw profile type thumbnail", private.hex())
    image.save(source, pnginfo=tags, exif=exif)
    before = source.read_bytes()
    picture = prepare_share_picture(source, fmt, [(50, 0, 50, 100)])
    clean = tmp_path / f"clean.{ext}"
    picture.save(clean)
    assert private not in clean.read_bytes()
    with Image.open(clean) as result:
        assert result.getpixel((15, 20)) == (255, 255, 255)
        assert result.getpixel((65, 20)) == (0, 0, 0)
        assert not result.getexif()
    described = tmp_path / f"described.{ext}"
    text = "Québec & tea\n第二行"
    picture.save(described, (picture.version, "Two halves", text), app="QUILL Scan")
    with Image.open(described) as result:
        packet = result.info.get("xmp") or result.info["XML:com.adobe.xmp"]
        root = ElementTree.fromstring(packet)
        fields = {
            n.tag.rsplit("}", 1)[-1]: n.findtext(".//{*}li")
            for n in root.iter()
            if n.find("{*}Alt") is not None
        }
        assert fields == {
            "description": f"Two halves\n\n{text}",
            "AltTextAccessibility": "Two halves",
            "ExtDescrAccessibility": text,
        }
        assert not result.getexif()  # a safe copy never gains EXIF
    found = read_description(described)
    assert found is not None and found.provenance.app == "QUILL Scan"
    assert found.provenance.reviewed_at and not found.provenance.origin
    with pytest.raises(FileExistsError):
        picture.save(clean)
    with pytest.raises(ValueError, match="Review"):
        prepare_share_picture(source, fmt).save(clean, (picture.version, text, ""))
    assert source.read_bytes() == before
    assert set(tmp_path.iterdir()) == {source, clean, described}


def test_unsupported(tmp_path):
    with pytest.raises(ValueError, match="PNG or JPEG"):
        prepare_share_picture(tmp_path / "unused", "TIFF")


def test_embedded_jpeg_preview_and_trailing_bytes_removed(tmp_path):
    import io
    import struct

    thumbnail = io.BytesIO()
    Image.new("RGB", (4, 4), "yellow").save(thumbnail, "JPEG")
    image = io.BytesIO()
    Image.new("RGB", (20, 20), "green").save(image, "JPEG")
    preview = b"JFXX\x00\x10" + thumbnail.getvalue()
    source = tmp_path / "camera.jpg"
    source.write_bytes(
        image.getvalue()[:2]
        + b"\xff\xe0"
        + struct.pack(">H", len(preview) + 2)
        + preview
        + image.getvalue()[2:]
        + b"fictional path and original trailer"
    )
    output = tmp_path / "clean.jpg"
    prepare_share_picture(source, "JPEG").save(output)
    assert thumbnail.getvalue() not in output.read_bytes()
    assert b"fictional path" not in output.read_bytes()


def test_export_failure_leaves_no_file(tmp_path, monkeypatch):
    source = tmp_path / "page.png"
    Image.new("RGB", (4, 4)).save(source)

    def unsupported_link(*args):
        raise OSError("Volume does not support hard links")

    operation = "rename" if os.name == "nt" else "link"
    monkeypatch.setattr(os, operation, unsupported_link)
    with pytest.raises(OSError):
        prepare_share_picture(source, "PNG").save(tmp_path / "new.png")
    assert list(tmp_path.iterdir()) == [source]
