import base64
import io
import json
from dataclasses import replace
from email import policy
from email.parser import BytesParser

import pytest
from PIL import Image

from quill.core.ai import image_generation as images
from quill.core.ai import reviewed_picture_revision as revision
from quill.io.picture_clean_copy import prepare_share_picture


def picture(color):
    buffer = io.BytesIO()
    Image.new("RGB", (8, 6), color).save(buffer, "PNG")
    buffer.seek(0)
    return prepare_share_picture(buffer, "PNG")


def test_single_source_edit_uses_the_selected_png_and_returns_a_new_candidate(monkeypatch):
    source, modified = picture("green"), picture("blue")
    monkeypatch.setattr(revision, "load_provider_api_key", lambda _: "fictional")
    route = revision.revision_route("openai", safe_mode=False, ai_enabled=True)
    consent = revision.RevisionApproval(route, source.version, "Turn the fictional backdrop blue.")
    wire = []

    def open_request(request, **_kwargs):
        wire.append(request)
        payload = {"data": [{"b64_json": base64.b64encode(modified.encoded).decode()}]}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr("quill.core.net.context_for", lambda _: None)
    monkeypatch.setattr(images, "urlopen", open_request)
    result = revision.revise_picture(lambda: (source, True), lambda: route, consent, lambda: False)
    assert result == modified and source == picture("green")
    [request] = wire
    assert request.full_url == route.endpoint
    mime = BytesParser(policy=policy.default).parsebytes(
        ("Content-Type: " + request.get_header("Content-type") + "\r\n\r\n").encode() + request.data
    )
    parts = {
        part.get_param("name", header="content-disposition"): part for part in mime.iter_parts()
    }
    assert set(parts) == {"model", "prompt", "image"}
    assert parts["image"].get_payload(decode=True) == source.encoded
    assert parts["image"].get_filename() == "selected.png"
    assert parts["prompt"].get_content() == consent.instructions


def test_stale_sensitive_unavailable_cancelled_or_declined_revision_never_sends(monkeypatch):
    monkeypatch.setattr(images, "edit_image", lambda *a: pytest.fail("Unexpected request"))
    monkeypatch.setattr(revision, "load_provider_api_key", lambda _: "fictional")
    source = picture("red")
    route = revision.revision_route("openai", safe_mode=False, ai_enabled=True)
    consent = revision.RevisionApproval(route, source.version, "Change the sky.")
    for current, selected_route, approval, cancelled in (
        (None, route, consent, False),
        ((source, False), route, consent, False),
        ((source, True), None, consent, False),
        ((source, True), route, None, False),
        ((source, True), route, consent, True),
        ((source, True), route, replace(consent, version="stale"), False),
        ((source, True), replace(route, model="changed"), consent, False),
    ):
        with pytest.raises(ValueError):
            revision.revise_picture(
                lambda value=current: value,
                lambda r=selected_route: r,
                approval,
                lambda flag=cancelled: flag,
            )
    assert revision.revision_route("openai", safe_mode=True, ai_enabled=True) is None
    assert revision.revision_route("unsupported", safe_mode=False, ai_enabled=True) is None
    monkeypatch.setattr(revision, "load_provider_api_key", lambda _: "")
    with pytest.raises(ValueError):
        revision.revise_picture(lambda: (source, True), lambda: route, consent, lambda: False)
