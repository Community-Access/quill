import base64
import hashlib
import io
from dataclasses import replace
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.core.ai import plan_pictures
from quill.core.ai.connection_caps import record_for
from quill.core.ai.reviewed_picture_alt import AltRequest, answer_question, suggest_drafts


def png_bytes():
    out = io.BytesIO()
    Image.new("RGB", (3, 3), "white").save(out, "PNG")
    return out.getvalue()


def service():
    account = SimpleNamespace(
        state=SimpleNamespace(
            account_label="test@example.invalid",
            subject="fixture",
            client_id="fixture-client",
            connected_at="now",
        ),
        signed_in=True,
    )
    return SimpleNamespace(
        chatgpt=account,
        connection_in_use="chatgpt",
        can_do=lambda capability, connection: (capability, connection) == ("pictures", "chatgpt"),
        connection_model=lambda _: "fixture-vision",
        capability_record=lambda route: record_for(route, model="fixture-vision"),
    )


def test_reviewed_question_sends_exact_bytes_as_plan_image_with_no_tools(monkeypatch):
    selected = service()
    route = plan_pictures.plan_picture_route(selected)
    raw = png_bytes()
    seen = []

    def respond(account, **kwargs):
        seen.append((account, kwargs))
        return SimpleNamespace(text="A white square.")

    monkeypatch.setattr(plan_pictures, "respond_on_plan", respond)
    approved = AltRequest(
        "chatgpt",
        route.endpoint,
        route.model,
        hashlib.sha256(raw).hexdigest(),
        "What is this?",
        plan_send=lambda pixels: route.send(
            pixels, "What is this?", lambda: plan_pictures.plan_picture_route(selected)
        ),
    )
    assert answer_question(raw, approved) == "A white square."
    assert len(seen) == 1
    account, args = seen[0]
    assert account is selected.chatgpt and args["model"] == route.model
    assert "tools" not in args
    [message] = args["items"]
    question, image = message["content"]
    assert question == {"type": "input_text", "text": "What is this?"}
    assert image["type"] == "input_image"
    assert base64.b64decode(image["image_url"].split(",", 1)[1]) == raw
    with pytest.raises(ValueError, match="picture changed"):
        answer_question(raw + b"changed", approved)
    selected.chatgpt.state.subject = "switched"
    with pytest.raises(ValueError, match="account or model changed"):
        answer_question(raw, approved)
    assert len(seen) == 1


def test_plan_alt_text_uses_the_same_validated_four_draft_contract():
    raw = png_bytes()
    approved = AltRequest(
        "chatgpt",
        "not-called",
        "fixture-vision",
        hashlib.sha256(raw).hexdigest(),
        "Draft alt text",
        plan_send=lambda _: (
            '{"Concise":"Square","Short":"A white square.",'
            '"Medium":"A small white square.",'
            '"Long / extended description":"A plain white square."}'
        ),
    )
    assert suggest_drafts(raw, approved)["Short"] == "A white square."
    with pytest.raises(ValueError):
        suggest_drafts(raw, replace(approved, plan_send=lambda _: '{"Short":"A square."}'))


def test_unsupported_model_or_signed_out_user_has_no_plan_route():
    selected = service()
    selected.can_do = lambda *_: False
    assert plan_pictures.plan_picture_route(selected) is None
    selected.can_do = lambda *_: True
    selected.chatgpt.signed_in = False
    assert plan_pictures.plan_picture_route(selected) is None


def test_a_service_without_the_plan_has_no_route_rather_than_an_error():
    assert plan_pictures.plan_picture_route(None) is None
    assert plan_pictures.plan_picture_route(SimpleNamespace()) is None
