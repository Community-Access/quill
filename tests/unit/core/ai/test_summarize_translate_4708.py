"""Long summaries cover everything; LibreTranslate never switches language (#4708).

Row 11: a long document's chunk summaries are reduced again, never cut to one
window. Row 12: a language LibreTranslate is asked for is the one chosen, or
the request is refused before anything is sent. In-memory fakes only.
"""

from __future__ import annotations

import io
import json
import re

import pytest

from quill.core.ai import assistant as assistant_mod
from quill.core.ai import translation
from quill.core.ai.assistant import Assistant
from quill.core.assistant_ai import AssistantConnectionSettings


class _Backend:
    """Summarizes by keeping a marker per section, so coverage can be read back."""

    is_local = False

    def __init__(self, reply) -> None:  # noqa: ANN001
        self.reply = reply
        self.prompts: list[str] = []

    def is_available(self):  # noqa: ANN201
        return True, None

    def respond(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.reply(prompt)

    def respond_stream(self, prompt: str, on_delta) -> str:  # noqa: ANN001
        return self.respond(prompt)


def _covered(prompt: str) -> str:
    """Summarize as the range of section numbers the prompt covers, e.g. ``§003-§017``."""
    numbers = [int(n) for n in re.findall(r"§(\d{3})", prompt)]
    return f"§{min(numbers):03d}-§{max(numbers):03d}" if numbers else "nothing"


def test_every_part_of_a_long_document_reaches_the_summary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(assistant_mod, "_CHUNK_CHARS", 400)
    document = "\n\n".join(f"§{i:03d} " + "words " * 60 for i in range(60))
    backend = _Backend(_covered)
    helper = Assistant(backend)

    helper.transform("summarize", document)

    # The last request summarizes the reduced section summaries; together they
    # must still cover every section, not the first window's worth.
    covered: set[int] = set()
    for low, high in re.findall(r"§(\d{3})-§(\d{3})", backend.prompts[-1]):
        covered.update(range(int(low), int(high) + 1))
    assert covered == set(range(60))
    assert helper.last_context_note == ""


def test_a_reduction_that_cannot_shrink_says_what_it_left_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(assistant_mod, "_CHUNK_CHARS", 400)
    document = "\n\n".join("para " * 70 for _ in range(10))
    helper = Assistant(_Backend(lambda _prompt: "y" * 500))

    helper.transform("summarize", document)

    note = helper.last_context_note
    assert note.startswith("The summary used the first 400 of ")
    assert "characters of section summaries" in note


def test_the_note_resets_for_a_short_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(assistant_mod, "_CHUNK_CHARS", 400)
    helper = Assistant(_Backend(lambda _prompt: "y" * 500))
    helper.transform("summarize", "\n\n".join("para " * 70 for _ in range(10)))
    assert helper.last_context_note

    helper.transform("summarize", "short")
    assert helper.last_context_note == ""


class _Reply(io.BytesIO):
    def __enter__(self):  # noqa: ANN204
        return self

    def __exit__(self, *exc: object) -> None:
        return None


def _fake_server(sent: list[dict]):  # noqa: ANN202
    def urlopen(req, **_kw):  # noqa: ANN001, ANN202
        body = json.loads(req.data)
        sent.append({"url": req.full_url, **body})
        if req.full_url.endswith("/detect"):
            return _Reply(json.dumps([{"language": "en"}]).encode())
        return _Reply(json.dumps({"translatedText": "translated"}).encode())

    return urlopen


@pytest.mark.parametrize(
    ("chosen", "code"),
    [
        ("fr", "fr"),
        ("French", "fr"),
        ("french", "fr"),
        ("pt-BR", "pt-BR"),
        ("Portuguese (Brazil)", "pt-BR"),
        ("zh-TW", "zh-TW"),
    ],
)
def test_libretranslate_is_asked_for_the_chosen_language(
    monkeypatch: pytest.MonkeyPatch, chosen: str, code: str
) -> None:
    sent: list[dict] = []
    monkeypatch.setattr(translation, "urlopen", _fake_server(sent))

    translation.translate_text(
        "Hello", chosen, AssistantConnectionSettings(), provider="libretranslate"
    )

    assert sent[-1]["url"].endswith("/translate")
    assert sent[-1]["target"] == code


@pytest.mark.parametrize("chosen", ["Klingon", "xx", "", "en-XX"])
def test_an_unknown_language_is_refused_before_anything_is_sent(
    monkeypatch: pytest.MonkeyPatch, chosen: str
) -> None:
    sent: list[dict] = []
    monkeypatch.setattr(translation, "urlopen", _fake_server(sent))

    with pytest.raises(translation.TranslationError, match="cannot translate into"):
        translation.translate_text(
            "private words", chosen, AssistantConnectionSettings(), provider="libretranslate"
        )
    assert sent == []
