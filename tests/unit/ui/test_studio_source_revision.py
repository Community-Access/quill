"""Source-image editing uses a stand-in transport and synthetic pixels."""

import base64
import io
import json
from dataclasses import replace
from email import policy
from email.parser import BytesParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx
from PIL import Image

from quill.apps.studio_picture_maker import StudioPictureMakerMixin
from quill.core.ai import image_generation as images
from quill.core.ai.picture_maker import PictureConnection
from quill.core.studio_capture import verify_still_picture
from quill.core.studio_capture_ai import revision_pixels


@pytest.fixture
def edit(tmp_path, monkeypatch):
    from quill.core import assistant_ai, net
    from quill.core.ai import model_manager

    path = tmp_path / "original.png"
    Image.new("RGBA", (3, 2), (255, 0, 0, 0)).save(path)
    evidence = verify_still_picture(path, "Version 2")
    provider = PictureConnection(
        provider_label="Test provider", image_provider="openai", api_key="fixture"
    )
    host = Mock()
    host._safe_mode = False
    host._picture_connection.return_value = provider
    host._show_message_box.return_value = wx.YES
    host._picture_folder.return_value = tmp_path
    host._ai_service.return_value = SimpleNamespace(own_key_active=True, own_key_provider="openai")
    monkeypatch.setattr(net, "context_for", lambda _: None)
    monkeypatch.setattr(model_manager, "load_ai_enabled", lambda: True)
    monkeypatch.setattr(assistant_ai, "load_provider_api_key", lambda _: "fixture")
    monkeypatch.setattr(images, "urlopen", Mock(side_effect=AssertionError("unexpected request")))
    return host, evidence, provider


@pytest.mark.parametrize("reason", ["decline", "missing_key", "unsupported", "changed"])
def test_refusal_never_queues_a_request(edit, reason):
    host, evidence, provider = edit
    if reason == "decline":
        host._show_message_box.return_value = wx.NO
    elif reason == "missing_key":
        host._picture_connection.return_value = replace(provider, api_key="")
    elif reason == "unsupported":
        host._picture_connection.return_value = replace(provider, image_provider="gemini")
    else:
        Image.new("RGB", (2, 2)).save(evidence.path)
    failed = Mock()
    StudioPictureMakerMixin._request_revision(host, evidence, "Edit it", Mock(), Mock(), failed)
    failed.assert_called_once()
    host._task_manager.submit.assert_not_called()
    images.urlopen.assert_not_called()


def test_wire_contains_approved_pixels_and_only_the_selected_instructions(edit, monkeypatch):
    import hashlib

    host, evidence, _provider = edit
    instructions = "Replace the background with blue."
    source = Path(evidence.path).read_bytes()
    approved = revision_pixels(evidence)
    result = io.BytesIO()
    Image.new("RGB", (3, 2), "blue").save(result, "PNG")
    wire = []

    def fake_open(request, **_kwargs):
        wire.append(request)
        return io.BytesIO(
            json.dumps({
                "data": [{"b64_json": base64.b64encode(result.getvalue()).decode()}]
            }).encode()
        )

    monkeypatch.setattr(images, "urlopen", fake_open)
    done = Mock()
    StudioPictureMakerMixin._request_revision(
        host, evidence, instructions, SimpleNamespace(is_alive=True), done, pytest.fail
    )
    message = host._show_message_box.call_args.args[0]
    assert all(
        value in message
        for value in (
            instructions,
            evidence.sha256,
            images.DEFAULT_MODELS["openai"],
            images.EDIT_ENDPOINT,
            hashlib.sha256(approved).hexdigest(),
        )
    )
    assert not wire
    _, work = host._task_manager.submit.call_args.args
    output = work(cancellation_token=Mock())
    host._task_manager.submit.call_args.kwargs["on_success"](None, output)
    assert len(wire) == 1 and wire[0].full_url == images.EDIT_ENDPOINT
    mime = BytesParser(policy=policy.default).parsebytes(
        ("Content-Type: " + wire[0].get_header("Content-type") + "\r\n\r\n").encode() + wire[0].data
    )
    parts = {
        part.get_param("name", header="content-disposition"): part for part in mime.iter_parts()
    }
    assert set(parts) == {"model", "prompt", "image"}
    assert parts["prompt"].get_content() == instructions
    assert parts["model"].get_content() == images.DEFAULT_MODELS["openai"]
    assert parts["image"].get_payload(decode=True) == approved
    assert parts["image"].get_filename() == "selected.png"
    assert output != Path(evidence.path) and Path(evidence.path).read_bytes() == source
    assert evidence.sha256 in done.call_args.args[1]
    with Image.open(output) as child:
        assert child.getpixel((0, 0)) == (0, 0, 255)


def test_cancelled_queued_revision_never_calls_transport(edit):
    host, evidence, _ = edit
    lifetime = SimpleNamespace(is_alive=True)
    StudioPictureMakerMixin._request_revision(host, evidence, "Edit", lifetime, Mock(), pytest.fail)
    lifetime.is_alive = False
    work = host._task_manager.submit.call_args.args[1]
    with pytest.raises(ValueError, match="permission changed"):
        work(cancellation_token=Mock())
    images.urlopen.assert_not_called()
