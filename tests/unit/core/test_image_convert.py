"""Real local images exercise the conversion and its loss gates."""

from pathlib import Path

import pytest
from PIL import Image

from quill.core import image_convert
from quill.core.image_convert import (
    ImageApprovalRequired,
    ImageConversionCancelled,
    ImageConversionError,
    available_formats,
    convert_image,
    inspect_image,
    optional_format_notices,
    source_version,
)


def _animation(path: Path, *, loop: int = 0) -> None:
    first = Image.new("RGB", (4, 3), "red")
    second = Image.new("RGB", (4, 3), "blue")
    first.save(path, save_all=True, append_images=[second], duration=[100, 200], loop=loop)


def test_format_discovery_matches_installed_pillow() -> None:
    formats = {item.name: item for item in available_formats()}
    assert formats["PNG"].readable and formats["PNG"].writable
    assert ".png" in formats["PNG"].extensions
    assert formats["GIF"].multi_frame_writer


def test_heif_is_discovered_without_another_feature_registering_it() -> None:
    import importlib.util
    import subprocess
    import sys

    if importlib.util.find_spec("pillow_heif") is None:
        pytest.skip("pillow-heif is not installed")
    code = (
        "from PIL import Image; Image.init(); "
        "assert 'HEIF' not in Image.OPEN; "
        "from quill.core.image_convert import available_formats; "
        "formats = {f.name: f for f in available_formats()}; "
        "assert formats['HEIF'].readable and '.heic' in formats['HEIF'].extensions"
    )
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)


@pytest.mark.parametrize("suffix", [".heic", ".heif"])
def test_real_heif_write_and_read_preserve_transparency(tmp_path: Path, suffix: str) -> None:
    pytest.importorskip("pillow_heif")
    formats = {item.name: item for item in available_formats()}
    if "HEIF" not in formats or not formats["HEIF"].writable:
        pytest.skip("HEIF encoder is not available")
    source = tmp_path / "source.png"
    heif = tmp_path / f"converted{suffix}"
    result = tmp_path / "roundtrip.png"
    image = Image.new("RGBA", (16, 8))
    for x in range(16):
        for y in range(8):
            image.putpixel((x, y), (80, 120, 160, (0, 1, 128, 255)[x % 4]))
    image.save(source)

    inspection = inspect_image(source, "HEIF")
    assert inspection.has_transparency and not inspection.flatten_approval_required
    convert_image(source, heif, "HEIF")
    with Image.open(heif) as decoded:
        assert decoded.format == "HEIF"
        assert decoded.convert("RGBA").getchannel("A").tobytes() == image.getchannel("A").tobytes()
    convert_image(heif, result, "PNG")
    with Image.open(result) as decoded:
        assert decoded.convert("RGBA").getchannel("A").tobytes() == image.getchannel("A").tobytes()


def test_multi_image_heif_requires_first_frame_consent(tmp_path: Path) -> None:
    pytest.importorskip("pillow_heif")
    if not any(item.name == "HEIF" and item.writable for item in available_formats()):
        pytest.skip("HEIF encoder is not available")
    source, output = tmp_path / "source.heic", tmp_path / "result.png"
    first = Image.new("RGB", (4, 4), "red")
    second = Image.new("RGB", (4, 4), "blue")
    first.save(source, format="HEIF", save_all=True, append_images=[second])
    assert inspect_image(source, "PNG").frame_count == 2
    with pytest.raises(ImageApprovalRequired) as approval:
        convert_image(source, output, "PNG")
    assert approval.value.first_frame and not output.exists()
    result = convert_image(source, output, "PNG", allow_first_frame=True)
    assert result.frame_count == 1


def _without_heif(monkeypatch: pytest.MonkeyPatch) -> None:
    Image.init()
    for name in ("OPEN", "SAVE", "SAVE_ALL", "MIME"):
        table = getattr(Image, name).copy()
        table.pop("HEIF", None)
        monkeypatch.setattr(Image, name, table)
    monkeypatch.setattr(
        Image,
        "EXTENSION",
        {key: value for key, value in Image.EXTENSION.items() if value != "HEIF"},
    )
    monkeypatch.setattr(Image, "ID", [name for name in Image.ID if name != "HEIF"])
    monkeypatch.setattr(image_convert, "_heif_status", None)


@pytest.mark.parametrize("broken", [False, True])
def test_missing_or_broken_heif_is_reported_without_breaking_png(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, broken: bool
) -> None:
    _without_heif(monkeypatch)

    def register() -> None:
        if broken:
            Image.register_open("HEIF", lambda _f: None)
            Image.register_extension("HEIF", ".heic")
            raise OSError("broken optional native library")
        raise ModuleNotFoundError("missing", name="pillow_heif")

    monkeypatch.setattr(image_convert, "_register_heif", register)
    formats = {item.name: item for item in available_formats()}
    notice = optional_format_notices()[0]
    assert "HEIF support" in notice
    assert ("initialized" if broken else "not installed") in notice
    assert "HEIF" not in formats and "HEIF" not in Image.ID
    assert Image.EXTENSION.get(".heic") != "HEIF"
    source, output = tmp_path / "source.png", tmp_path / "output.png"
    Image.new("RGB", (2, 2), "red").save(source)
    result = convert_image(source, output, "PNG")
    assert output.exists()
    assert notice in result.notices
    with pytest.raises(ImageConversionError, match="HEIF support"):
        convert_image(source, tmp_path / "result.heic", "HEIF")
    invalid_heif = tmp_path / "invalid.heic"
    invalid_heif.write_bytes(b"not an image")
    with pytest.raises(ImageConversionError, match="HEIF support"):
        inspect_image(invalid_heif, "PNG")


def test_heif_without_encoder_reports_read_only(monkeypatch: pytest.MonkeyPatch) -> None:
    _without_heif(monkeypatch)

    def register() -> None:
        Image.register_open("HEIF", lambda _f: None)
        Image.register_extension("HEIF", ".heic")

    monkeypatch.setattr(image_convert, "_register_heif", register)
    formats = {item.name: item for item in available_formats()}
    assert formats["HEIF"].readable and not formats["HEIF"].writable
    assert "encoder" in optional_format_notices()[0]
    with pytest.raises(ImageConversionError, match="encoder"):
        image_convert._target_format("HEIF")
    Image.register_save("HEIF", lambda *_args: None)
    assert not optional_format_notices()


def test_orientation_is_applied_and_metadata_loss_is_reported(tmp_path: Path) -> None:
    source = tmp_path / "source.jpg"
    output = tmp_path / "result.png"
    image = Image.new("RGB", (3, 2), "red")
    exif = image.getexif()
    exif[274] = 6
    exif[270] = "description"
    image.save(source, exif=exif, icc_profile=b"profile")
    original = source.read_bytes()

    result = convert_image(source, output, "PNG")

    with Image.open(output) as converted:
        assert converted.size == (2, 3)
        assert not converted.getexif().get(270)
        assert "icc_profile" not in converted.info
    assert any("metadata" in notice.lower() for notice in result.notices)
    assert source.read_bytes() == original


def test_transparency_requires_approval_and_selected_background(tmp_path: Path) -> None:
    source = tmp_path / "alpha.png"
    output = tmp_path / "result.bmp"
    Image.new("RGBA", (2, 2), (200, 0, 0, 128)).save(source)
    inspection = inspect_image(source, "BMP")
    assert inspection.has_transparency and inspection.flatten_approval_required

    with pytest.raises(ImageApprovalRequired) as approval:
        convert_image(source, output, "BMP")
    assert approval.value.flatten and not approval.value.first_frame
    with pytest.raises(ImageConversionError, match="background"):
        convert_image(source, output, "BMP", allow_flatten=True)
    assert not output.exists()

    result = convert_image(source, output, "BMP", allow_flatten=True, background=(0, 0, 200))
    with Image.open(output) as converted:
        assert converted.getpixel((0, 0)) == (100, 0, 100)
    assert any("flattened" in notice for notice in result.notices)


def test_transparency_preserved_for_png(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "result.png"
    image = Image.new("RGBA", (2, 1))
    image.putdata([(1, 2, 3, 0), (4, 5, 6, 127)])
    image.save(source)
    convert_image(source, output, "PNG")
    with Image.open(output) as converted:
        assert converted.convert("RGBA").getchannel("A").tobytes() == bytes([0, 127])


def test_animation_is_preserved_and_verified(tmp_path: Path) -> None:
    source = tmp_path / "source.gif"
    output = tmp_path / "result.png"
    _animation(source)
    result = convert_image(source, output, "PNG")
    assert result.frame_count == 2
    with Image.open(output) as converted:
        assert converted.n_frames == 2
        assert converted.info["loop"] == 0
        for index, (color, duration) in enumerate([("red", 100), ("blue", 200)]):
            converted.seek(index)
            converted.load()
            assert converted.convert("RGB").getpixel((0, 0)) == Image.new(
                "RGB", (1, 1), color
            ).getpixel((0, 0))
            assert converted.info["duration"] == duration


@pytest.mark.parametrize(("target", "suffix"), [("GIF", ".gif"), ("WEBP", ".webp")])
def test_gif_animation_to_registered_animated_formats(
    tmp_path: Path, target: str, suffix: str
) -> None:
    if not any(item.name == target and item.multi_frame_writer for item in available_formats()):
        pytest.skip(f"{target} animation writer is not installed")
    source = tmp_path / "source.gif"
    output = tmp_path / f"result{suffix}"
    _animation(source)
    result = convert_image(source, output, target)
    assert result.frame_count == 2
    with Image.open(output) as converted:
        assert converted.n_frames == 2
        assert converted.info["loop"] == 0
        for index, duration in enumerate((100, 200)):
            converted.seek(index)
            converted.load()
            assert converted.info["duration"] == duration


def test_animation_needs_approval_before_static_conversion(tmp_path: Path) -> None:
    source = tmp_path / "source.gif"
    output = tmp_path / "result.jpg"
    _animation(source)
    with pytest.raises(ImageApprovalRequired) as approval:
        convert_image(source, output, "JPEG")
    assert approval.value.first_frame
    assert not output.exists()
    result = convert_image(source, output, "JPEG", allow_first_frame=True)
    assert result.frame_count == 1
    assert any("other frames are lost" in notice for notice in result.notices)
    with Image.open(output) as converted:
        assert getattr(converted, "n_frames", 1) == 1


def test_animated_transparency_requires_both_approvals(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "result.jpg"
    first = Image.new("RGBA", (3, 2), (255, 0, 0, 100))
    second = Image.new("RGBA", (3, 2), (0, 0, 255, 180))
    first.save(source, save_all=True, append_images=[second], duration=[100, 200], loop=0)
    with pytest.raises(ImageApprovalRequired) as approval:
        convert_image(source, output, "JPEG")
    assert approval.value.first_frame and approval.value.flatten
    with pytest.raises(ImageApprovalRequired) as approval:
        convert_image(source, output, "JPEG", allow_first_frame=True)
    assert approval.value.flatten and not approval.value.first_frame
    assert not output.exists()
    result = convert_image(
        source, output, "JPEG", allow_first_frame=True, allow_flatten=True, background=(0, 0, 0)
    )
    assert result.frame_count == 1


def test_finite_cross_format_loop_requires_first_frame_approval(tmp_path: Path) -> None:
    source = tmp_path / "source.gif"
    _animation(source, loop=2)
    inspection = inspect_image(source, "PNG")
    assert inspection.first_frame_approval_required


def test_supported_animation_can_be_explicitly_reduced_to_first_frame(tmp_path: Path) -> None:
    source = tmp_path / "source.gif"
    output = tmp_path / "result.png"
    _animation(source)
    assert inspect_image(source, "PNG", first_frame_only=True).first_frame_approval_required
    with pytest.raises(ImageApprovalRequired):
        convert_image(source, output, "PNG", first_frame_only=True)
    result = convert_image(source, output, "PNG", first_frame_only=True, allow_first_frame=True)
    assert result.frame_count == 1
    with Image.open(output) as converted:
        assert getattr(converted, "n_frames", 1) == 1


def test_animated_transparency_is_preserved_in_apng(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    first = Image.new("RGBA", (3, 2), (255, 0, 0, 100))
    second = Image.new("RGBA", (3, 2), (0, 0, 255, 180))
    first.save(source, save_all=True, append_images=[second], duration=[100, 200], loop=0)
    result = convert_image(source, output, "PNG")
    assert result.frame_count == 2
    with Image.open(output) as converted:
        for index, alpha in enumerate((100, 180)):
            converted.seek(index)
            assert converted.convert("RGBA").getpixel((0, 0))[3] == alpha


def test_unrepresentable_frame_timing_fails_without_output(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "result.gif"
    first = Image.new("RGB", (3, 2), "red")
    second = Image.new("RGB", (3, 2), "blue")
    first.save(source, save_all=True, append_images=[second], duration=[105, 200], loop=0)
    with pytest.raises(ImageConversionError, match="frame timing"):
        convert_image(source, output, "GIF")
    assert not output.exists()
    result = convert_image(source, output, "GIF", first_frame_only=True, allow_first_frame=True)
    assert result.frame_count == 1


def test_existing_output_and_original_are_never_overwritten(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    Image.new("RGB", (1, 1), "red").save(source)
    original = source.read_bytes()
    output.write_bytes(b"existing")
    for path in (source, output):
        with pytest.raises(ImageConversionError, match="Cannot publish"):
            convert_image(source, path, "PNG")
    assert source.read_bytes() == original
    assert output.read_bytes() == b"existing"


def test_invalid_or_mismatched_target_does_not_create_output(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "result.jpg"
    Image.new("RGB", (1, 1)).save(source)
    with pytest.raises(ImageConversionError, match="extension"):
        convert_image(source, output, "PNG")
    with pytest.raises(ImageConversionError, match="registered writer"):
        inspect_image(source, "NOT_A_FORMAT")
    assert not output.exists()


def test_staging_failure_never_publishes_partial_output(tmp_path: Path, monkeypatch) -> None:
    import os

    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    Image.new("RGB", (2, 2), "red").save(source)

    def fail(_fd: int) -> None:
        raise OSError("disk failure")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(ImageConversionError, match="Cannot publish"):
        convert_image(source, output, "PNG")
    assert not output.exists()
    assert not list(tmp_path.glob(".quill-image-*.stage"))


def test_cancel_before_publication_removes_staging_file(tmp_path: Path, monkeypatch) -> None:
    import os

    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    Image.new("RGB", (2, 2), "red").save(source)
    stopped = False
    sync = os.fsync

    def stop_after_sync(fd: int) -> None:
        nonlocal stopped
        sync(fd)
        stopped = True

    monkeypatch.setattr(os, "fsync", stop_after_sync)
    with pytest.raises(ImageConversionCancelled):
        convert_image(source, output, "PNG", cancelled=lambda: stopped)
    assert not output.exists()
    assert not list(tmp_path.glob(".quill-image-*.stage"))


def test_output_conflict_at_publish_time_keeps_existing_file(tmp_path: Path, monkeypatch) -> None:
    from quill.core import image_convert

    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    Image.new("RGB", (2, 2), "red").save(source)
    publish = image_convert._publish

    def race(staged, destination):
        output.write_bytes(b"other writer")
        publish(staged, destination)

    monkeypatch.setattr(image_convert, "_publish", race)
    with pytest.raises(ImageConversionError, match="Cannot publish"):
        convert_image(source, output, "PNG")
    assert output.read_bytes() == b"other writer"
    assert not list(tmp_path.glob(".quill-image-*.stage"))


def test_source_changed_during_staging_is_not_published(tmp_path: Path, monkeypatch) -> None:
    import os

    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    Image.new("RGB", (2, 2), "red").save(source)
    version = source_version(source)
    sync = os.fsync

    def change_after_sync(fd: int) -> None:
        sync(fd)
        source.write_bytes(b"changed")

    monkeypatch.setattr(os, "fsync", change_after_sync)
    with pytest.raises(ImageConversionError, match="source changed"):
        convert_image(source, output, "PNG", expected_source=version)
    assert not output.exists()
    assert not list(tmp_path.glob(".quill-image-*.stage"))
