"""QUILL Scan's AI features against the real providers, with real keys.

Opt-in only: skipped unless ``QUILL_SCAN_LIVE=1``, never in CI. Keys come from
the environment as ``QUILL_SCAN_LIVE_ANTHROPIC_API_KEY`` and so on (see
:func:`keyed`); QUILL reads its usual names as a fallback, so nothing is ever
written to a key store. A provider without a key in the environment is
skipped. Every picture is a made-up page drawn here; no real document is sent.

Each test calls the same request code the Scan command does once its
confirmation is answered Yes; the commands' own wiring (the questions, the
dialogs, nothing sent on No) is covered offline in tests/unit/apps. Written
2026-12-08 for the QUILL Scan 1.0 regression run (C:\\QS\\setup.md).
"""

from __future__ import annotations

import hashlib
import io
import os

import pytest
from PIL import Image, ImageDraw, ImageFont

from quill.core.ai import own_key as _own_key

pytestmark = [
    pytest.mark.skipif(
        os.environ.get("QUILL_SCAN_LIVE") != "1", reason="live AI: set QUILL_SCAN_LIVE=1"
    ),
    pytest.mark.timeout(240),  # a real image edit takes longer than the suite's 30 s
]

#: Taken when this file loads, before the suite's autouse fixture replaces it
#: with "no key" for every test (tests/conftest.py); :func:`keyed` puts it back.
_REAL_HAS_OWN_KEY = _own_key.has_own_key

PROVIDERS = {
    "claude": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}

LETTER = (
    "Riverbend Water Company\n"
    "Invoice 4471\n"
    "Date: 3 November 2026\n"
    "Amount due: $58.20\n"
    "Due by: 1 December 2026"
)


def keyed(provider, monkeypatch):
    """Hand this test the key it was given under ``QUILL_SCAN_LIVE_<NAME>``.

    The suite hides every ambient provider key from every test
    (tests/conftest.py ``_no_ambient_provider_api_keys``), so the live run
    passes them under names of its own and they are set back here, for this
    test only, under the name QUILL reads.
    """
    name = PROVIDERS[provider]
    value = os.environ.get(f"QUILL_SCAN_LIVE_{name}", "").strip()
    if not value:
        pytest.skip(f"no {provider} key given for the live run")
    monkeypatch.setenv(name, value)
    monkeypatch.setattr(_own_key, "has_own_key", _REAL_HAS_OWN_KEY)
    return provider


def font(size):
    for name in ("arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


@pytest.fixture
def letter(tmp_path):
    """A made-up bill, drawn large and clean, saved as a page image."""
    image = Image.new("RGB", (1200, 700), "white")
    draw = ImageDraw.Draw(image)
    for row, line in enumerate(LETTER.splitlines()):
        draw.text((80, 70 + row * 110), line, fill="black", font=font(60))
    path = tmp_path / "fictional-bill.png"
    image.save(path)
    return path


@pytest.fixture
def frame(quill_data_dir, wx_session_app, monkeypatch):
    """A bare window holding Scan's own AI host, its connection set per test."""
    import wx

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)

    class Bare(wx.Frame):
        said: list[str]

        def say(self, message):
            self.said.append(message)

    made = Bare(None)
    made.said = []
    yield made
    made.Destroy()


def route_for(frame, provider):
    from quill.apps.scan_online_route import SharedOcrRoute

    handler = SharedOcrRoute(frame)
    settings = handler._ai_host().settings
    settings.ai_connection = "own_key"
    settings.ai_own_key_provider = provider
    settings.ai_own_key_model = ""
    route = handler.picture_route()
    return handler, route


# -- text: Ask, and Compare OCR Results with AI -------------------------------- #


@pytest.mark.parametrize("provider", list(PROVIDERS))
def test_ask_about_the_page_text(provider, monkeypatch):
    from quill.core.ai.own_key import ask_with_own_key

    keyed(provider, monkeypatch)
    answer = ask_with_own_key(
        "chat",  # what Scan's Ask window sends (hosted_ai_service_requests)
        "How much is due, and by when?",
        [f"Page: 1 of 1\n{LETTER}"],
        provider=provider,
    )
    # The family instruction asks for words a screen reader says well, so a
    # model may write "fifty-eight dollars and twenty cents".
    assert "58.20" in answer or "fifty-eight" in answer.lower(), answer[:300]


@pytest.mark.parametrize("provider", list(PROVIDERS))
def test_compare_ocr_results_with_ai(provider, monkeypatch):
    from quill.core.ai.app_requests import scan_comparison_prompt
    from quill.core.ai.own_key import ask_with_own_key

    keyed(provider, monkeypatch)
    report = (
        "Line 4. Windows OCR: Amount due: $58.20. Tesseract: Amount due: $58.Z0.\n"
        "Line 5. Windows OCR: Due by: 1 December 2026. Tesseract: Due by: 1 December 2026."
    )
    answer = ask_with_own_key("ask", scan_comparison_prompt(report), provider=provider)
    assert answer.strip() and ("58" in answer or "4" in answer), answer[:300]


# -- pictures: the own-key picture route --------------------------------------- #


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_the_picture_route_is_offered_for_a_picture_capable_key(frame, provider, monkeypatch):
    keyed(provider, monkeypatch)
    _handler, route = route_for(frame, provider)
    assert route is not None and route.provider == provider


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_try_online_ocr_reads_the_page(frame, letter, provider, monkeypatch):
    from quill.core.ai.reviewed_page_inspection import prepare_ocr_page

    keyed(provider, monkeypatch)
    handler, route = route_for(frame, provider)
    assert route is not None
    with Image.open(letter) as image:
        pixels = prepare_ocr_page(image, non_sensitive=True).encoded
    text = handler.transcribe(pixels, handler.described(route))
    flat = " ".join(text.split())
    assert "4471" in flat and "58.20" in flat, text[:300]


def alt_request(frame, letter, provider, prompt):
    from quill.core.ai.reviewed_picture_alt import AltRequest
    from quill.io.scanning.alt_text import page_picture

    _handler, route = route_for(frame, provider)
    assert route is not None
    picture, _size = page_picture(letter, 0)
    return picture, AltRequest(route.provider, route.host, route.model, picture.version, prompt)


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_suggest_alt_text_drafts_all_four_lengths(frame, letter, provider, monkeypatch):
    from quill.core.ai.reviewed_picture_alt import alt_prompt, suggest_drafts

    keyed(provider, monkeypatch)
    picture, request = alt_request(
        frame, letter, provider, alt_prompt("Informative", "A utility bill")
    )
    drafts = suggest_drafts(picture.encoded, request)
    filled = {name: text for name, text in drafts.items() if text.strip()}
    assert len(filled) == 4, drafts
    assert any("water" in text.lower() or "invoice" in text.lower() for text in filled.values())


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_ask_about_this_page_picture_and_describe(frame, letter, provider, monkeypatch):
    from quill.core.ai.reviewed_picture_alt import answer_question

    keyed(provider, monkeypatch)
    picture, request = alt_request(
        frame, letter, provider, "Question: Which company sent this, and what is the amount due?"
    )
    answer = answer_question(picture.encoded, request)
    assert "riverbend" in answer.lower() and "58" in answer, answer[:300]


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_describe_image_with_own_key(letter, provider, quill_data_dir, monkeypatch):
    from quill.core.ai.own_key import describe_image_with_own_key

    keyed(provider, monkeypatch)
    answer = describe_image_with_own_key(
        letter, "What kind of document is this?", provider=provider
    )
    assert any(word in answer.lower() for word in ("bill", "invoice")), answer[:300]


@pytest.mark.parametrize("provider", ["claude", "openai", "gemini"])
def test_check_redacted_card_says_nothing_about_who_it_belongs_to(
    frame, tmp_path, provider, monkeypatch
):
    from quill.core.ai.reviewed_page_inspection import prepare_ocr_page

    keyed(provider, monkeypatch)
    card = Image.new("RGB", (856, 540), (230, 236, 245))
    draw = ImageDraw.Draw(card)
    draw.text((40, 40), "FICTIONAL BANK", fill="navy", font=font(48))
    draw.rectangle((40, 250, 800, 320), fill="black")  # the number, masked
    draw.rectangle((40, 380, 500, 440), fill="black")  # the name, masked
    handler, route = route_for(frame, provider)
    assert route is not None
    pixels = prepare_ocr_page(card, non_sensitive=True).encoded
    answer = handler.check_card(pixels, handler.described(route))
    assert answer.strip(), "empty answer"
    assert "4471" not in answer


def test_revise_this_copy_with_ai_returns_a_separate_candidate(letter, quill_data_dir, monkeypatch):
    from quill.apps.scan_revise import prepare_page_picture
    from quill.core.ai.reviewed_picture_revision import (
        RevisionApproval,
        revise_picture,
        revision_route,
    )

    keyed("openai", monkeypatch)
    route = revision_route("openai", safe_mode=False, ai_enabled=True)
    assert route is not None
    picture = prepare_page_picture(letter, 0)
    before = letter.read_bytes()
    approval = RevisionApproval(route, picture.version, "Make the paper background pure white.")
    candidate = revise_picture(
        lambda: (picture, True),
        lambda: revision_route("openai", safe_mode=False, ai_enabled=True),
        approval,
        lambda: False,
    )
    assert candidate.encoded and candidate.version != picture.version
    assert letter.read_bytes() == before  # the page itself is untouched
    with Image.open(io.BytesIO(candidate.encoded)) as made:
        assert made.size[0] > 100
    assert hashlib.sha256(candidate.encoded).hexdigest()


def test_picture_generation_with_a_transparent_background(quill_data_dir, monkeypatch):
    """QUILL's picture maker on the default OpenAI model (not a Scan command, but
    the same default model as Revise this copy, which OpenAI once retired)."""
    from quill.core.ai.image_generation import ImageRequest, generate_image

    keyed("openai", monkeypatch)
    request = ImageRequest(
        "openai",
        os.environ["OPENAI_API_KEY"],
        "A plain blue circle",
        size="square",
        background="transparent",
    )
    made = generate_image(request)
    with Image.open(io.BytesIO(made)) as picture:
        assert picture.mode in ("RGBA", "LA", "P") and picture.size[0] >= 256
