"""Scan's Try online OCR on the shared reviewed route: exact payload, fail closed.

Synthetic pages and a fake transport only; nothing reaches a network.
"""

import base64
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image, ImageDraw

import quill.apps.scan_online_route as online_route
from quill.core.ai import reviewed_page_inspection as inspection
from quill.core.ai import reviewed_picture_alt as transport
from quill.io.scanning.document import ScanPage
from quill.io.scanning.online_review import review_scan

ROUTE = inspection.PictureRoute("openai", "https://api.openai.com", "test-model")
DESCRIBED = ("OpenAI", "https://api.openai.com", "test-model")


@pytest.fixture
def outgoing(monkeypatch):
    calls = SimpleNamespace(sent=[], reply="Fictional line one")

    def post(endpoint, headers, body, provider, **kwargs):
        content = json.loads(body)["messages"][0]["content"]
        calls.sent.append(base64.b64decode(content[1]["image_url"]["url"].split(",")[1]))
        return calls.reply, None

    monkeypatch.setattr(transport, "_post_chat", post)
    monkeypatch.setattr(transport, "load_provider_api_key", lambda _: "synthetic")
    return calls


@pytest.fixture
def handler(monkeypatch):
    route = online_route.SharedOcrRoute(SimpleNamespace(say=Mock()))
    route.current = ROUTE
    monkeypatch.setattr(route, "picture_route", lambda: route.current)
    return route


def reviewed(tmp_path):
    source = tmp_path / "fictional-page.png"
    with Image.new("RGBA", (120, 40), (255, 255, 255, 0)) as image:
        ImageDraw.Draw(image).text((4, 10), "Fictional", fill="gray")
        image.save(source)
    return review_scan(ScanPage(source), confirmed_non_sensitive=True)


def test_the_request_carries_exactly_the_reviewed_bytes(tmp_path, handler, outgoing):
    raster = reviewed(tmp_path)
    assert handler.eligible_route() == DESCRIBED
    assert handler.transcribe(raster.pixels, DESCRIBED) == "Fictional line one"
    assert outgoing.sent == [raster.pixels]


def test_no_route_or_a_changed_route_sends_nothing(tmp_path, handler, outgoing):
    raster = reviewed(tmp_path)
    handler.current = None
    assert handler.eligible_route() is None
    with pytest.raises(ValueError, match="Review again"):
        handler.transcribe(raster.pixels, DESCRIBED)
    handler.current = inspection.PictureRoute("openai", "https://api.openai.com", "other-model")
    with pytest.raises(ValueError, match="Review again"):
        handler.transcribe(raster.pixels, DESCRIBED)
    assert outgoing.sent == []


def test_bytes_that_are_not_the_clean_derivative_send_nothing(tmp_path, handler, outgoing):
    from io import BytesIO

    from PIL import PngImagePlugin

    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("private", "fictional hidden phrase")
    with BytesIO() as stream:
        Image.new("RGB", (20, 10), "white").save(stream, "PNG", pnginfo=metadata)
        carrying_metadata = stream.getvalue()
    with pytest.raises(ValueError, match="changed"):
        handler.transcribe(carrying_metadata, DESCRIBED)
    assert outgoing.sent == []


def test_an_unrecognized_page_is_a_stated_outcome_not_text(tmp_path, handler, outgoing):
    outgoing.reply = "[unrecognized]"
    with pytest.raises(ValueError, match="could not recognize"):
        handler.transcribe(reviewed(tmp_path).pixels, DESCRIBED)


def test_safe_mode_and_ai_off_reach_the_shared_eligibility_check(monkeypatch):
    seen = []
    monkeypatch.setattr(
        online_route,
        "eligible_picture_route",
        lambda service, *, safe_mode, ai_enabled: seen.append((safe_mode, ai_enabled)),
    )
    monkeypatch.setattr(online_route, "load_ai_enabled", lambda: False)
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    route = online_route.SharedOcrRoute(SimpleNamespace(say=Mock()))
    monkeypatch.setattr(route, "_ai_service", lambda: object())
    assert route.eligible_route() is None
    assert seen == [(True, False)]


def test_scan_builds_the_shared_route_when_no_handler_is_set(monkeypatch):
    from quill.apps.scan_online import OnlineOcrCommands

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(online_route.SharedOcrRoute, "eligible_route", lambda self: DESCRIBED)
    host = OnlineOcrCommands()
    host.current = None
    assert host.online_route() == DESCRIBED
    assert isinstance(host.online_handler, online_route.SharedOcrRoute)
    host.current = SimpleNamespace(pair_id="fictional", side="Front")
    with pytest.raises(ValueError, match="Sensitive sides stay local"):
        host.online_route()
