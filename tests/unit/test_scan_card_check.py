"""Check redacted copy with AI (#4044): exact outbound bytes, solid masks, fail closed.

Synthetic, fictional card artwork and a stand-in transport only; nothing reaches
a network and no real identity image or value is used.
"""

import base64
import hashlib
import io
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image, ImageDraw

import quill.apps.scan_online_route as online_route
from quill.apps import scan_card_check
from quill.apps.scan_card_check import BORDERS, MASKED, CardCheckCommands
from quill.core.ai import reviewed_page_inspection as inspection
from quill.core.ai import reviewed_picture_alt as transport
from quill.io.scanning.card_outline import CardBounds
from quill.io.scanning.card_regions import regions

ROUTE = inspection.PictureRoute("openai", "https://api.openai.com", "test-model")
DESCRIBED = ("OpenAI", "https://api.openai.com", "test-model")
MASK = (20, 30, 50, 40)


@pytest.fixture
def outgoing(monkeypatch):
    calls = SimpleNamespace(sent=[], prompts=[], reply="Upright. No glare. All corners visible.")

    def post(endpoint, headers, body, provider, **kwargs):
        content = json.loads(body)["messages"][0]["content"]
        calls.prompts.append(content[0]["text"])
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


def fictional_card(tmp_path):
    """A plain card on a flat background, with fictional marks inside it."""
    path = tmp_path / "fictional-side.png"
    with Image.new("RGB", (400, 300), (235, 235, 235)) as image:
        draw = ImageDraw.Draw(image)
        draw.rectangle((60, 60, 340, 240), fill=(30, 60, 140))
        draw.text((120, 140), "FICTIONAL 0000", fill="white")
        image.info["comment"] = "fictional private filename"
        image.save(path)
    return path


def masked_box(size, mask):
    x, y, w, h = mask
    return (
        size[0] * x // 100 + 1,
        size[1] * y // 100 + 1,
        size[0] * (x + w) // 100 - 1,
        size[1] * (y + h) // 100 - 1,
    )


def test_masks_are_solid_and_no_metadata_leaves(tmp_path):
    picture = inspection.prepare_redacted_side(fictional_card(tmp_path), [MASK])
    with Image.open(io.BytesIO(picture.encoded)) as sent:
        sent.load()
        assert sent.format == "PNG" and not set(sent.info) - {"dpi"}
        covered = sent.convert("RGB").crop(masked_box(sent.size, MASK))
        assert covered.getcolors() == [(covered.width * covered.height, (0, 0, 0))]


def test_borders_only_hides_the_whole_interior(tmp_path):
    bounds = CardBounds(15, 20, 85, 80)
    picture = inspection.prepare_redacted_side(fictional_card(tmp_path), borders_only=bounds)
    band = inspection.BORDER_BAND
    interior = (15 + band, 20 + band, 70 - 2 * band, 60 - 2 * band)
    with Image.open(io.BytesIO(picture.encoded)) as sent:
        covered = sent.convert("RGB").crop(masked_box(sent.size, interior))
        assert covered.getcolors() == [(covered.width * covered.height, (0, 0, 0))]


@pytest.mark.parametrize(
    "masks, borders",
    [
        ((), None),
        ([(90, 90, 20, 20)], None),
        ([(0, 0, 0, 10)], None),
        ((), CardBounds(40, 40, 55, 55)),
        ((), (15, 20, 85, 80)),
    ],
)
def test_no_mask_or_a_bad_mask_prepares_nothing(tmp_path, masks, borders):
    with pytest.raises(ValueError):
        inspection.prepare_redacted_side(fictional_card(tmp_path), masks, borders_only=borders)


def test_the_request_carries_exactly_the_approved_redacted_bytes(tmp_path, handler, outgoing):
    picture = inspection.prepare_redacted_side(fictional_card(tmp_path), [MASK])
    answer = handler.check_card(picture.encoded, DESCRIBED)
    assert answer.startswith("Upright")
    assert outgoing.sent == [picture.encoded]
    assert "fictional" not in outgoing.prompts[0].lower()


def test_changed_connection_stale_approval_or_purpose_send_nothing(tmp_path, handler, outgoing):
    picture = inspection.prepare_redacted_side(fictional_card(tmp_path), [MASK])
    handler.current = None
    with pytest.raises(ValueError, match="Review again"):
        handler.check_card(picture.encoded, DESCRIBED)
    handler.current = inspection.PictureRoute("openai", "https://api.openai.com", "other")
    with pytest.raises(ValueError, match="Review again"):
        handler.check_card(picture.encoded, DESCRIBED)
    digest = hashlib.sha256(picture.encoded).hexdigest()
    for approval in (
        None,
        inspection.InspectionApproval(ROUTE, digest, "page OCR"),
        inspection.InspectionApproval(ROUTE, "0" * 64, "redacted card quality"),
    ):
        with pytest.raises(ValueError):
            inspection.check_redacted_side(picture.encoded, approval, lambda: ROUTE)
    assert outgoing.sent == []


@pytest.mark.parametrize(
    "reply", ["This card looks genuine.", "The licence is valid.", "", "x" * 2_001]
)
def test_answers_beyond_picture_quality_are_discarded(tmp_path, handler, outgoing, reply):
    outgoing.reply = reply
    picture = inspection.prepare_redacted_side(fictional_card(tmp_path), [MASK])
    with pytest.raises(ValueError):
        handler.check_card(picture.encoded, DESCRIBED)


class Host(CardCheckCommands):
    def __init__(self, route=DESCRIBED):
        self.said = []
        self.card_handler = SimpleNamespace(eligible_route=lambda: route)

    def say(self, message):
        self.said.append(message)


def test_safe_mode_blocks_before_anything_is_prepared(monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(ValueError, match="Safe Mode"):
        Host().card_route()


def test_no_eligible_connection_is_a_stated_refusal(monkeypatch):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    with pytest.raises(ValueError, match="billing-enabled API key"):
        Host(route=None).card_route()
    assert Host().card_route() == DESCRIBED


def test_a_mask_for_another_page_is_not_used():
    host = Host()
    host.share_mask = ("other-page", "v", MASK)
    assert host.accepted_mask(SimpleNamespace(page_id="this-page")) is None
    host.share_mask = ("this-page", "v", MASK)
    assert host.accepted_mask(SimpleNamespace(page_id="this-page")) == host.share_mask


def test_a_side_changed_after_its_mask_was_accepted_prepares_nothing(tmp_path):
    source = fictional_card(tmp_path)
    stale = ("page", "0" * 64, MASK)
    with pytest.raises(ValueError, match="changed"):
        CardCheckCommands.prepare_side(source, 0, MASKED, stale)
    current = ("page", regions(source).version, MASK)
    assert CardCheckCommands.prepare_side(source, 0, MASKED, current).encoded


def test_borders_only_needs_four_clear_edges(tmp_path):
    busy = tmp_path / "no-edges.png"
    with Image.new("RGB", (200, 100)) as image:
        ImageDraw.Draw(image).rectangle((0, 0, 99, 99), fill="white")
        image.save(busy)
    with pytest.raises(ValueError, match="Nothing was sent"):
        CardCheckCommands.prepare_side(busy, 0, BORDERS, None)
    assert CardCheckCommands.prepare_side(fictional_card(tmp_path), 0, BORDERS, None).encoded


def test_the_command_is_offered_only_for_a_sensitive_pair():
    from quill.apps.scan_pair import PairCommands

    host = PairCommands()
    host.busy, host.pages, host.current = False, [], None
    assert "card_ai" in dict((k, v) for k, v, *_ in host.pair_commands())
    assert host.pair_states()["card_ai"] is False
    assert scan_card_check.TITLE == "Check redacted copy with AI"
