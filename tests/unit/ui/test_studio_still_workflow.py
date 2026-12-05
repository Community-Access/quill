"""Exercise Studio commands with synthetic files and stand-in native dialogs."""

import hashlib
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx
from PIL import Image

from quill.apps.studio_capture import StudioCaptureMixin
from quill.apps.studio_demo_finish import StudioDemoFinishMixin
from quill.core.studio_capture import verify_capture, verify_still_picture
from quill.ui.studio_picture_maker import PictureMakerDialog


def test_open_command_binds_selected_file_and_cancel(tmp_path, monkeypatch):
    path = tmp_path / "received.jpg"
    Image.new("RGB", (8, 6), "navy").save(path)
    dialog = SimpleNamespace(Destroy=lambda: None, GetPath=lambda: str(path))
    monkeypatch.setattr(wx, "FileDialog", lambda *args, **kwargs: dialog)
    reviewed = []
    host = StudioCaptureMixin()
    host.frame = None
    host._review_capture = lambda evidence, notes: reviewed.append(evidence)
    host._show_modal_dialog = lambda *args: wx.ID_OK
    host.open_capture_image()
    assert [e.sha256 for e in reviewed] == [hashlib.sha256(path.read_bytes()).hexdigest()]
    assert reviewed[0].image_format == "JPEG"
    host._show_modal_dialog = lambda *args: wx.ID_CANCEL
    host.open_capture_image()
    assert len(reviewed) == 1


def test_malformed_and_multi_page_tiff_rejected(tmp_path):
    path = tmp_path / "test.tif"
    path.write_bytes(b"corrupt")
    with pytest.raises(OSError):
        verify_still_picture(path, "Received")
    frame = Image.new("RGB", (3, 3))
    frame.save(path, save_all=True, append_images=[frame])
    with pytest.raises(ValueError, match="single still"):
        verify_still_picture(path, "Received")


def test_selected_version_uses_original_fingerprint(tmp_path):
    versions = []
    for index, colour in enumerate(("red", "blue")):
        path = tmp_path / f"{index}.png"
        Image.new("RGB", (4, 4), colour).save(path)
        versions.append(verify_capture(path, str(index)))
    reviewed = []
    selected = SimpleNamespace(GetSelection=lambda: 1, SetFocus=lambda: None)
    maker = SimpleNamespace(
        chosen=lambda: Path(versions[1].path),
        list=selected,
        version_evidence=versions,
        _inspect_version=reviewed.append,
    )
    PictureMakerDialog._on_inspect(maker, None)
    assert reviewed == [versions[1]]
    Image.new("RGB", (4, 4), "green").save(versions[1].path)
    with pytest.raises(ValueError, match="changed"):
        verify_capture(Path(reviewed[0].path), "selected", expected_sha256=reviewed[0].sha256)


def test_frame_entry_extracts_deliberately_selected_pixels(tmp_path, monkeypatch):
    import quill.apps.studio_demo_finish as finish

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg required for frame extraction")
    video = tmp_path / "two.mkv"
    for n, colour in enumerate(("red", "blue")):
        Image.new("RGB", (16, 16), colour).save(tmp_path / f"colour-{n}.png")
    subprocess.run(
        [
            ffmpeg,
            "-loglevel",
            "error",
            "-framerate",
            "1",
            "-i",
            str(tmp_path / "colour-%d.png"),
            "-c:v",
            "ffv1",
            str(video),
        ],
        check=True,
    )
    monkeypatch.setattr(finish, "app_data_dir", lambda: tmp_path)
    pictures = []
    host = SimpleNamespace(
        _demo_ffmpeg=lambda: ffmpeg, _review_capture=pictures.append, _announce=pytest.fail
    )
    StudioDemoFinishMixin._open_frame_at(host, video, 1)
    with Image.open(pictures[0].path) as image:
        assert image.convert("RGB").getpixel((0, 0)) == (0, 0, 255)
    assert "1 seconds" in pictures[0].target


def test_queued_pixels_exclude_transparent_content_and_metadata(tmp_path):
    from quill.core.ai.connection_caps import record_for
    from quill.core.studio_capture_ai import prepare_inspection

    source = tmp_path / "approved.png"
    picture = Image.new("RGBA", (3, 2), (255, 0, 0, 0))
    picture.putpixel((1, 1), (0, 0, 0, 255))
    picture.save(source, icc_profile=b"private-profile-marker")
    evidence = verify_still_picture(source, "flattened copy")
    request = prepare_inspection(evidence, record=record_for("own_key"), folder=tmp_path)
    with Image.open(request.path) as image:
        assert image.getpixel((0, 0)) == (255, 255, 255)
        assert image.getpixel((1, 1)) == (0, 0, 0)
        assert "icc_profile" not in image.info


@pytest.mark.parametrize("consent,has_key", [(wx.NO, True), (wx.YES, False)])
def test_decline_and_missing_key_never_approve(tmp_path, monkeypatch, consent, has_key):
    from quill.core.ai import own_key
    from quill.core.studio_capture_ai import PictureRoute
    from quill.ui.audio_studio.studio_ai_features import StudioAiFeaturesMixin

    monkeypatch.setattr(own_key, "has_own_key", lambda provider: has_key)
    route = PictureRoute("own_key", "vision", "test provider", "My own key", "https://example.test")
    messages = []

    def ask(message, *_):
        messages.append(message)
        return consent

    host = SimpleNamespace(
        _safe_mode=False,
        _studio_picture_route=lambda: route,
        _studio_route_provider=lambda _: "openai",
        _announce=lambda _: None,
        _choose_vision_connection=lambda: route,
        _show_message_box=ask,
    )
    path = tmp_path / "chosen.png"
    Image.new("RGB", (3, 3)).save(path)
    evidence = verify_still_picture(path, "Version 2")
    assert StudioAiFeaturesMixin._approve_capture_ai(host, evidence, "test question") is None
    if has_key:
        assert evidence.sha256 in messages[0] and "test question" in messages[0]
    else:
        assert not messages


@pytest.mark.parametrize("actions", [("Discard",), ("Keep",), ("Retake", "Keep")])
def test_temporary_capture_review(actions, tmp_path, monkeypatch):
    from contextlib import nullcontext

    import quill.apps.studio_capture as app
    from quill.platform.windows import studio_capture as platform

    seen = []
    remaining = iter(actions)

    def capture(folder, target):
        path = folder / "test.png"
        Image.new("RGB", (2, 2), "red" if not seen else "blue").save(path)
        return verify_capture(path, target)

    monkeypatch.setattr(platform, "physical_pixels", nullcontext)
    monkeypatch.setattr(platform, "desktop_target", lambda displays: "desktop")
    monkeypatch.setattr(platform, "display_targets", lambda: [])
    monkeypatch.setattr(platform, "capture_target", capture)
    monkeypatch.setattr(app, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(
        wx,
        "SingleChoiceDialog",
        lambda *args: SimpleNamespace(
            GetStringSelection=lambda: next(remaining), Destroy=lambda: None
        ),
    )
    host = SimpleNamespace(
        frame=None,
        _review_capture=seen.append,
        _announce=lambda _: None,
        _show_modal_dialog=lambda *_: wx.ID_OK,
    )
    StudioCaptureMixin.preview_desktop(host)
    assert len(seen) == len(actions)
    assert all(not Path(item.path).exists() for item in seen)
    if actions[-1] == "Keep":
        assert Path(host._last_capture.path).is_file()
        assert host._last_capture.sha256 == seen[-1].sha256
    else:
        assert not list(tmp_path.iterdir())


def test_ocr_reads_visible_png_from_chosen_jpeg(tmp_path, monkeypatch):
    from quill.core.studio_capture_ai import inspect_screenshot
    from quill.io import ocr

    source = tmp_path / "scan.jpg"
    Image.new("RGB", (6, 4), "blue").save(source)

    def recognize(snapshot):
        with Image.open(snapshot) as image:
            assert image.format == "PNG"
            assert image.getpixel((1, 1))[2] > 240
        return SimpleNamespace(text="fixture", lines=[], engine="test OCR")

    monkeypatch.setattr(ocr, "ocr_image", recognize)
    assert "fixture" in inspect_screenshot(verify_still_picture(source, "scan"))


def test_alt_suggestions_keep_human_text_and_generate_four_lengths(tmp_path):
    import json
    from unittest.mock import Mock

    from quill.ui.studio_picture_alt import LENGTHS, PictureAltDialog

    path = tmp_path / "diagram.png"
    Image.new("RGB", (7, 3), "green").save(path)
    evidence = verify_still_picture(path, "Version 2")
    fields = {name: Mock() for name in ("length", "purpose", "context", "suggest", "proposal")}
    fields["purpose"].GetStringSelection.return_value = "Complex"
    fields["length"].GetStringSelection.return_value = "Short"
    fields["context"].GetValue.return_value = "Assembly instructions"
    host = Mock()
    host._approve_capture_ai.return_value = "approved route"
    dialog = SimpleNamespace(
        **fields,
        host=host,
        evidence=evidence,
        drafts={"Short": "Human text"},
        lifetime=object(),
        proposals={},
    )
    samples = {label: f"Draft for {label}" for label in LENGTHS}

    def send(selected, parts, route, ready, failed, lifetime, *, raw_answer):
        assert selected == evidence and raw_answer
        assert all(label in parts[1] for label in LENGTHS)
        assert "Complex" in parts[1] and "Assembly instructions" in parts[1]
        ready(None, json.dumps(samples))

    host._studio_send_inspection.side_effect = send
    PictureAltDialog._suggest(dialog, None)
    host._studio_send_inspection.assert_called_once()
    assert dialog.proposals == samples and dialog.drafts == {"Short": "Human text"}
    dialog.proposal.ChangeValue.assert_called_with("Draft for Short")
    dialog.purpose.GetStringSelection.return_value = "Decorative"
    PictureAltDialog._suggest(dialog, None)
    host._studio_send_inspection.assert_called_once()


def test_safe_copy_command_binds_review_to_selected_bytes(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from quill.core.studio_capture_ai import revision_pixels
    from quill.ui import picture_share_review
    from quill.ui.studio_capture_chat import ScreenshotChatDialog

    source = tmp_path / "selected.png"
    Image.new("RGBA", (4, 4), "green").save(source)
    evidence = verify_still_picture(source, "Version two")
    dialog = SimpleNamespace(host=SimpleNamespace(), evidence=evidence, _say=Mock())
    review = Mock(return_value=False)
    monkeypatch.setattr(picture_share_review, "review_frame_copy", review)
    ScreenshotChatDialog._safe_copy(dialog, None)
    parent, host, label, pixels, drafts = review.call_args.args
    assert parent is dialog and host is dialog.host and drafts is host._safe_picture_drafts
    assert evidence.target in label and evidence.sha256 in label
    assert pixels == revision_pixels(evidence)
    dialog._say.assert_not_called()
    Image.new("RGB", (4, 4), "red").save(source)
    ScreenshotChatDialog._safe_copy(dialog, None)
    assert review.call_count == 1
    assert "changed" in dialog._say.call_args.args[0]
