import base64
import hashlib
import io
import json

import pytest
from PIL import Image, ImageDraw

from quill.core.ai import reviewed_page_inspection as inspection
from quill.core.ai import reviewed_picture_alt as transport
from quill.io.scanning.card_outline import CardBounds, render_outline

ROUTE = inspection.PictureRoute("openai", "https://api.openai.com", "test-model")


@pytest.fixture
def outgoing(monkeypatch):
    calls = []

    def post(endpoint, headers, body, provider, **kwargs):
        content = json.loads(body)["messages"][0]["content"]
        png = base64.b64decode(content[1]["image_url"]["url"].split(",")[1])
        calls.append((content[0]["text"], png))
        return ("centered" if "outline" in content[0]["text"] else "A  B"), None

    monkeypatch.setattr(transport, "_post_chat", post)
    monkeypatch.setattr(transport, "load_provider_api_key", lambda _: "synthetic")
    return calls


def test_framing_accepts_only_geometry_and_rejects_stale_routes(outgoing):
    bounds = CardBounds(15, 20, 85, 80)
    png = render_outline(bounds)
    consent = inspection.InspectionApproval(
        ROUTE, hashlib.sha256(png).hexdigest(), "diagram framing"
    )
    for wrong_input in (png, Image.new("RGB", (20, 20))):
        with pytest.raises(ValueError):
            inspection.inspect_framing(wrong_input, consent, lambda: ROUTE)
    with pytest.raises(ValueError):
        inspection.inspect_framing(bounds, consent, lambda: None)
    with pytest.raises(ValueError):
        inspection.inspect_framing(CardBounds(10, 20, 85, 80), consent, lambda: ROUTE)
    assert not outgoing
    assert inspection.inspect_framing(bounds, consent, lambda: ROUTE) == "centered"
    assert [png for _, png in outgoing] == [render_outline(bounds)]


def test_page_only_ocr_with_fictional_columns(outgoing):
    page = Image.new("RGB", (180, 80), "white")
    draw = ImageDraw.Draw(page)
    draw.text((4, 12), "A", fill="gray")
    draw.text((108, 12), "B", fill="gray")
    page.info["comment"] = "fictional private source filename"
    derivative = inspection.prepare_ocr_page(page, non_sensitive=True)
    consent = inspection.InspectionApproval(ROUTE, derivative.version, "page OCR")
    for selection, approval, route in (
        (None, consent, ROUTE),
        ((page, False), consent, ROUTE),
        ((page, True), None, ROUTE),
        ((page, True), consent, None),
        ((Image.new("RGB", (3, 3)), True), consent, ROUTE),
        (
            (page, True),
            inspection.InspectionApproval(ROUTE, derivative.version, "diagram framing"),
            ROUTE,
        ),
    ):
        with pytest.raises(ValueError):
            inspection.transcribe_page(
                lambda selected=selection: selected, approval, lambda pinned=route: pinned
            )
    assert not outgoing
    assert inspection.transcribe_page(lambda: (page, True), consent, lambda: ROUTE) == "A  B"
    [(prompt, png)] = outgoing
    assert png == derivative.encoded and "filename" not in prompt
    with Image.open(io.BytesIO(png)) as sent:
        assert not sent.info and sent.tobytes() == page.tobytes()


def test_route_eligibility_is_read_again_without_network(monkeypatch):
    from types import SimpleNamespace

    from quill.core.ai import own_key, own_key_providers

    service = SimpleNamespace(
        connection_in_use="own_key",
        own_key_provider=ROUTE.provider,
        can_do=lambda capability: capability == "pictures",
        connection_model=lambda _: ROUTE.model,
    )
    monkeypatch.setattr(own_key, "has_own_key", lambda _: True)
    monkeypatch.setattr(own_key_providers, "host_for", lambda _: ROUTE.host)
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) == ROUTE
    assert inspection.eligible_picture_route(service, safe_mode=True, ai_enabled=True) is None
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=False) is None
    service.can_do = lambda _: False
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) is None
    service.can_do = lambda _: True
    monkeypatch.setattr(own_key, "has_own_key", lambda _: False)
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) is None


def test_auto_reaches_the_own_key_when_it_is_the_ready_picture_connection(monkeypatch):
    """Auto chosen, a Gemini key saved: Check with AI, Describe and Ask About This
    Page all once said a picture AI was needed, because "auto" is not "own_key"
    (2026-12-08). Auto now asks which ready connection can see pictures."""
    from types import SimpleNamespace

    from quill.core.ai import own_key, own_key_providers

    asked = []

    def auto_connection(requires):
        asked.append(requires)
        return "own_key"

    service = SimpleNamespace(
        connection_in_use="auto",
        auto_connection=auto_connection,
        own_key_provider=ROUTE.provider,
        can_do=lambda capability: capability == "pictures",
        connection_model=lambda _: ROUTE.model,
    )
    monkeypatch.setattr(own_key, "has_own_key", lambda _: True)
    monkeypatch.setattr(own_key_providers, "host_for", lambda _: ROUTE.host)
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) == ROUTE
    assert asked == [("pictures",)]
    service.auto_connection = lambda requires: ""  # Auto has nothing that sees pictures
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) is None
    service.auto_connection = lambda requires: "chatgpt"  # Auto picked another connection
    assert inspection.eligible_picture_route(service, safe_mode=False, ai_enabled=True) is None
