import base64
import hashlib
import io
import json

import pytest
from PIL import Image

from quill.core import assistant_ai
from quill.core.ai import reviewed_picture_alt as alt


def image_request():
    image = io.BytesIO()
    Image.new("RGB", (12, 8), "blue").save(image, "PNG")
    pixels = image.getvalue()
    return pixels, alt.AltRequest(
        "openai",
        "https://api.openai.com",
        "test-model",
        hashlib.sha256(pixels).hexdigest(),
        alt.alt_prompt("Complex", "Map"),
    )


def test_one_approved_request_contains_reviewed_pixels(monkeypatch):
    pixels, approval = image_request()
    variants = dict(
        zip(
            alt.LENGTHS,
            ["Map", "A city map.", "Two routes cross.", "The northern route crosses the river."],
            strict=True,
        )
    )
    calls = []

    def post(endpoint, headers, body, provider, **kwargs):
        message = json.loads(body)["messages"][0]["content"]
        calls.append(base64.b64decode(message[1]["image_url"]["url"].split(",")[1]))
        assert message[0]["text"] == approval.prompt
        return json.dumps(variants), None

    monkeypatch.setattr(alt, "_post_chat", post)
    monkeypatch.setattr(alt, "load_provider_api_key", lambda provider: "synthetic-test-key")
    assert alt.suggest_drafts(pixels, approval) == variants
    assert calls == [pixels]


@pytest.mark.parametrize(
    "payload",
    [
        {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]},
        {"stop_reason": "max_tokens", "content": []},
        {"candidates": [{"finishReason": "MAX_TOKENS"}]},
        {"status": "incomplete"},
    ],
)
def test_truncated_response_is_rejected_before_parsing(monkeypatch, payload):
    pixels, approval = image_request()
    attempts = []

    def response(*args, **kwargs):
        attempts.append(1)
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(assistant_ai, "urlopen", response)
    monkeypatch.setattr(assistant_ai, "_context_for", lambda _: None)
    monkeypatch.setattr(alt, "load_provider_api_key", lambda _: "synthetic-test-key")
    with pytest.raises(ValueError, match="complete drafts"):
        alt.suggest_drafts(pixels, approval)
    assert attempts == [1]
    assert alt.incomplete_response(payload)


@pytest.mark.parametrize(
    "answer",
    [
        "{}",
        "{",
        "[]",
        json.dumps(dict.fromkeys(alt.LENGTHS, "")),
        json.dumps(dict.fromkeys(alt.LENGTHS, 3)),
    ],
)
def test_incomplete_or_malformed_variants_are_refused(answer):
    with pytest.raises(ValueError, match="Reviewed text is retained"):
        alt.parse_drafts(answer)


def test_changed_pixels_or_missing_key_never_send(monkeypatch):
    pixels, approval = image_request()
    monkeypatch.setattr(alt, "_post_chat", lambda *a, **kw: pytest.fail("Unexpected request"))
    monkeypatch.setattr(alt, "load_provider_api_key", lambda _: "")
    with pytest.raises(ValueError, match="changed"):
        alt.suggest_drafts(pixels + b"changed", approval)
    with pytest.raises(ValueError, match="Nothing was sent"):
        alt.suggest_drafts(pixels, approval)


def test_a_refusal_says_the_providers_own_reason_without_the_key(monkeypatch):
    """Found by the live run on 2026-12-08: an account out of credit read as
    "did not return a complete result", so a person could not tell why."""
    pixels, approval = image_request()
    from quill.core.assistant_ai import _FetchError

    reason = _FetchError(
        "http_error", "HTTP 429: You have no credits remaining (key synthetic-test-key).", 429
    )
    monkeypatch.setattr(alt, "_post_chat", lambda *a, **kw: ("", reason))
    monkeypatch.setattr(alt, "load_provider_api_key", lambda provider: "synthetic-test-key")
    with pytest.raises(ValueError) as raised:
        alt.answer_question(pixels, approval)
    said = str(raised.value)
    assert said.startswith("The provider did not return a complete answer. Nothing was changed.")
    assert "OpenAI said: HTTP 429: You have no credits remaining" in said
    assert "synthetic-test-key" not in said and "[your key]" in said
    assert "_FetchError" not in said and "category=" not in said


def test_a_stray_extra_key_is_ignored_but_an_object_for_a_length_is_refused():
    """What gpt-4o-mini actually sent on 2026-12-08: an echoed context key, and
    the Long draft as an object. The first is harmless; the second is no text."""
    drafts = {key: f"{key} words" for key in alt.LENGTHS}
    assert alt.parse_drafts(json.dumps({**drafts, "Nearby context": "A bill."})) == drafts
    nested = {**drafts, "Long / extended description": {"Company": "Riverbend"}}
    with pytest.raises(ValueError, match="Reviewed text is retained"):
        alt.parse_drafts(json.dumps(nested))


def test_the_prompt_asks_for_plain_text_and_keeps_the_context_apart():
    prompt = alt.alt_prompt("Informative", "A utility bill")
    assert "exactly these four keys" in prompt and "never an object" in prompt
    assert "Nearby context:" not in prompt and "A utility bill" in prompt


def test_a_suggestion_fills_empty_lengths_and_never_overwrites_unasked() -> None:
    """One box (2026-12-09): suggestions land in it, the person's words are kept."""
    from quill.core.ai import reviewed_picture_alt as core

    suggested = {"Concise": "A bill", "Short": "A water bill.", "Medium": "M", "Long": "L"}
    drafts = {"Short": "My own words", "Medium": ""}
    said = core.merge_suggestions(drafts, suggested, "Short", replace_shown=False)
    assert drafts["Short"] == "My own words" and drafts["Medium"] == "M"
    assert drafts["Concise"] == "A bill" and said == core.SUGGESTION_KEPT_YOURS
    said = core.merge_suggestions(drafts, suggested, "Short", replace_shown=True)
    assert drafts["Short"] == "A water bill." and said == core.SUGGESTION_IN_BOX
    assert core.needs_replace_question("My own words", "A water bill.")
    assert not core.needs_replace_question("  ", "A water bill.")
    assert not core.needs_replace_question("A water bill.", "A water bill. ")


def test_keeping_every_length_says_nothing_was_changed() -> None:
    from quill.core.ai import reviewed_picture_alt as core

    drafts = dict.fromkeys(("Concise", "Short"), "Mine")
    said = core.merge_suggestions(
        drafts, {"Concise": "A", "Short": "B"}, "Short", replace_shown=False
    )
    assert drafts == {"Concise": "Mine", "Short": "Mine"} and said == core.SUGGESTION_ALL_KEPT
