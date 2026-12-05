"""QUILL Scan's AI menu, privacy facts and page/comparison prompts."""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps.scan_ai import AI_ROWS
from quill.core.ai.ai_menu_layout import arrange
from quill.core.ai.app_ai_settings import settings_file
from quill.core.ai.app_ask_context import WHOLE_TEXT, filter_facts, scan_context
from quill.core.ai.app_requests import scan_ocr_comparison_prompt, scan_picture_question
from quill.core.ai.connection_caps import PICTURES, TEXT
from quill.core.ai.connection_words import COMMAND_NEEDS
from quill.core.ai.family_prompt_catalogue import quick_prompts_for
from quill.io.scanning.models import RAPIDOCR_V6_ID


def test_scan_ai_menu_has_approved_family_shape() -> None:
    features, choose, accounts = arrange(AI_ROWS)
    assert [row[1] for row in features] == [
        "&Ask...",
        "Ask About &This Page...",
        "Com&pare OCR Results with AI...",
    ]
    assert [row[2] for row in choose] == ["cmd_ai_which", "cmd_ai_choose"]
    assert [row[2] for row in accounts] == [
        "cmd_ai_own_key",
        "cmd_ai_chatgpt",
        "cmd_ai_sign_in",
        "cmd_ai_usage",
        "cmd_ai_web_searches",
        "cmd_ai_privacy",
    ]
    assert COMMAND_NEEDS["cmd_scan_ai_page"] == PICTURES
    assert COMMAND_NEEDS["cmd_scan_ai_compare"] == TEXT
    assert settings_file("scan") == "scan-ai.json"


def test_scan_context_holds_full_page_text_until_consent() -> None:
    facts = scan_context(
        "Dear Santa, a bicycle please.",
        page_number=2,
        page_count=8,
        model_name="RapidOCR v6 Small",
        edited=True,
    )
    private = filter_facts(facts)
    assert private.get("Current page") == "2 of 8"
    assert private.get("Recognized text") == ""
    assert private.held_back == ("Recognized text",)
    shared = filter_facts(facts, consented=(WHOLE_TEXT,))
    assert "Dear Santa" in shared.get("Recognized text")


def test_picture_and_comparison_prompts_are_cautious_and_text_only() -> None:
    picture = scan_picture_question("Who signed the letter?", "Santa\nMrs. Claus")
    assert "Who signed the letter?" in picture
    assert "do not fill in missing text" in picture
    assert "Never draw a chart" in picture
    comparison = scan_ocr_comparison_prompt([
        ("Windows OCR", "Invoice 104"),
        ("RapidOCR", "Invoice 10A"),
    ])
    assert "meaningful disagreements" in comparison
    assert "Do not claim that any model is correct" in comparison
    assert "Invoice 10A" in comparison


def test_scan_has_useful_local_quick_questions() -> None:
    rows = quick_prompts_for("scan")
    labels = {item.label for item in rows}
    assert {
        "What is this scanned page about?",
        "List the names and dates",
        "Turn this page into an outline",
        "What can I do here?",
    } <= labels


def test_scan_ai_host_exposes_current_page_without_a_path() -> None:
    from quill.apps.scan_ai import ScanAiMixin

    host = object.__new__(ScanAiMixin)
    page = SimpleNamespace(corrected="A local page", last_model=RAPIDOCR_V6_ID, edited=False)
    host.current = page
    host.pages = [page]
    host.ocr = SimpleNamespace(engine="windows-ocr")
    facts = host._app_ask_facts("", "")
    assert facts.get("Current page") == "1 of 1"
    assert facts.get("OCR model") == "RapidOCR v6 Small"
    assert all("\\\\" not in item.value for item in facts.facts)
