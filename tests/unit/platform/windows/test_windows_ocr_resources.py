"""Shared OCR must release the input on every WinRT exit path (#3478)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from quill.io.ocr import OcrUnavailableError, ocr_image
from quill.platform.windows import windows_ocr as native


@pytest.mark.parametrize(
    "stage", ["success", "decoder", "bitmap", "language", "missing", "recognize"]
)
def test_ocr_releases_its_input_and_owned_bitmap(tmp_path, monkeypatch, stage):
    source = tmp_path / "temporary-page.png"
    source.write_bytes(b"synthetic page")
    stream = source.open("rb")
    bitmap = Mock()
    decoder = Mock(get_software_bitmap_async=AsyncMock(return_value=bitmap))
    factory = Mock(create_async=AsyncMock(return_value=decoder))
    file = Mock(open_async=AsyncMock(return_value=stream))
    language = Mock()
    line = SimpleNamespace(text="Sample", words=[])
    engine = Mock(recognize_async=AsyncMock(return_value=SimpleNamespace(lines=[line])))
    engines = Mock()
    engines.try_create_from_language.return_value = engine
    engines.try_create_from_user_profile_languages.return_value = engine
    monkeypatch.setattr(native, "_WINRT_AVAILABLE", True)
    monkeypatch.setattr(native, "FileAccessMode", SimpleNamespace(READ=1))
    monkeypatch.setattr(
        native, "StorageFile", Mock(get_file_from_path_async=AsyncMock(return_value=file))
    )
    monkeypatch.setattr(native, "BitmapDecoder", factory)
    monkeypatch.setattr(native, "Language", language)
    monkeypatch.setattr(native, "OcrEngine", engines)

    if stage == "decoder":
        factory.create_async.side_effect = OSError("decode failed")
    elif stage == "bitmap":
        decoder.get_software_bitmap_async.side_effect = OSError("bitmap failed")
    elif stage == "language":
        language.side_effect = ValueError("invalid language")
    elif stage == "missing":
        engines.try_create_from_user_profile_languages.return_value = None
    elif stage == "recognize":
        engine.recognize_async.side_effect = OSError("recognition failed")

    try:
        if stage == "success":
            result = ocr_image(source, language="en-US")
            assert result.text == "Sample\n" and result.lines[0].text == "Sample"
            engine.recognize_async.assert_awaited_once_with(bitmap)
        elif stage == "language":
            with pytest.raises(OcrUnavailableError, match="bad tag"):
                ocr_image(source, language="bad tag")
        elif stage == "missing":
            with pytest.raises(OcrUnavailableError, match="language pack"):
                ocr_image(source)
        else:
            with pytest.raises(OSError, match="failed"):
                ocr_image(source)
        assert stream.closed
        if stage in {"decoder", "bitmap"}:
            bitmap.close.assert_not_called()
        else:
            bitmap.close.assert_called_once_with()
        assert source.read_bytes() == b"synthetic page"
        source.unlink()  # A leaked reader holds the input open on Windows.
    finally:
        stream.close()


@pytest.mark.parametrize(
    "available",
    [native.winrt_ocr_importable()],
    ids=["winrt" if native.winrt_ocr_importable() else "no-winrt"],
)
def test_installed_backend_leaves_a_temporary_image_removable(tmp_path, available):
    from PIL import Image

    source = tmp_path / "page.png"
    with Image.new("RGB", (128, 128), "white") as image:
        image.save(source)
    original = source.read_bytes()
    if available:
        try:
            ocr_image(source)
        except OcrUnavailableError as error:
            assert "language pack" in str(error)
    else:
        with pytest.raises(OcrUnavailableError, match="not available"):
            ocr_image(source)
    assert source.read_bytes() == original
    source.unlink()
    assert not source.exists()
