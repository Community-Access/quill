"""OCR and Describe Image delete the temp captures they made, never user files."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.ui.capture_temp import discard_capture
from quill.ui.main_frame_image import ImageCaptureMixin


def _host(tmp_path: Path, monkeypatch, capture: Path):
    host = ImageCaptureMixin()
    host._wx = SimpleNamespace(ID_OK=1, ICON_ERROR=0, OK=0, SingleChoiceDialog=None)
    host._set_status = lambda _m: None
    monkeypatch.setattr(
        "quill.platform.windows.screen_capture.capture_clipboard_image", lambda _d: capture
    )
    return host


def test_clipboard_ocr_deletes_capture_on_completion_and_error(tmp_path, monkeypatch) -> None:
    for fail in (False, True):
        capture = tmp_path / f"cap{fail}.png"
        capture.write_bytes(b"x")
        host = _host(tmp_path, monkeypatch, capture)

        def run(path, confirm=False, fail=fail):
            assert path.exists()
            if fail:
                raise RuntimeError("boom")

        host._run_ocr_on_path = run
        if fail:
            with pytest.raises(RuntimeError):
                host.ocr_clipboard_image()
        else:
            host.ocr_clipboard_image()
        assert not capture.exists()


def test_describe_deletes_capture_but_not_user_file(tmp_path, monkeypatch) -> None:
    capture = tmp_path / "cap.png"
    capture.write_bytes(b"x")
    user = tmp_path / "mine.png"
    user.write_bytes(b"x")
    host = ImageCaptureMixin()

    monkeypatch.setattr(
        ImageCaptureMixin,
        "_describe_image_with_ai_flow",
        lambda self: setattr(self, "_picked_capture_temp", capture),
    )
    host.describe_image_with_ai()
    assert not capture.exists()

    monkeypatch.setattr(ImageCaptureMixin, "_describe_image_with_ai_flow", lambda self: None)
    host.describe_image_with_ai()
    assert user.exists()


def test_discard_ignores_missing(tmp_path) -> None:
    discard_capture(tmp_path / "gone.png")
