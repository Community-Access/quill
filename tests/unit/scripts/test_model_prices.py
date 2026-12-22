"""Offline checks of the weekly model and price workflow entry point.

The fixtures are trimmed copies of each provider's live Markdown pricing page
as it stood on 2026-12-22 (issue #5098), so the readers are tested against
the real layout rather than an invented one.
"""

from __future__ import annotations

import io
import json
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

from scripts import model_prices as drift

FIXTURES = Path(__file__).parent / "fixtures" / "model_prices"

# What the fixtures publish, as the shipped tables would carry it.
MATCHING = {
    "openai": {"gpt-6-luna": (0.1, 0.5), "gpt-5.5": (5.0, 30.0), "gpt-5.4-mini": (0.75, 4.5)},
    "gemini": {
        "gemini-3.1-pro-preview": (2.0, 12.0),
        "gemini-3-flash-preview": (0.5, 3.0),
        "gemini-3.8-flash-tts": (1.0, 18.0),
    },
    "claude": {
        "claude-opus-5-5": (4.0, 20.0),
        "claude-sonnet-5": (2.0, 10.0),
        "claude-haiku-5-5": (0.1, 0.5),
        "claude-haiku-4-5": (1.0, 5.0),
    },
    "elevenlabs": {"eleven_multilingual_v2": (0.08,), "eleven_flash_v2_5": (0.04,)},
}


def page(provider):
    return (FIXTURES / f"{provider}.md").read_text(encoding="utf-8")


def fetch(url):
    return page(next(key for key, source in drift.READ_FROM.items() if url == source))


def failing(**broken):
    """A reader where each named provider raises its given exception."""

    def read(url):
        provider = next(key for key, source in drift.READ_FROM.items() if url == source)
        if provider in broken:
            raise broken[provider]
        return page(provider)

    return read


def http_error(code, why):
    return HTTPError("https://example.invalid", code, why, Message(), None)


@pytest.fixture
def tables(monkeypatch):
    shipped = {k: dict(v) for k, v in MATCHING.items()}
    monkeypatch.setattr(drift, "shipped", lambda: shipped)
    return shipped


def run(read, monkeypatch, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    out, log = io.StringIO(), io.StringIO()
    code = drift.main(read, out, log)
    return code, out.getvalue(), summary.read_text(encoding="utf-8")


# ------------------------------------------------------------ each reader


def test_openai_reads_only_the_standard_short_context_rates():
    prices = drift.READERS["openai"](page("openai")).prices
    assert prices["gpt-6-luna"] == (0.1, 0.5)  # not the Fast table's $0.20 / $1.00
    assert prices["gpt-5.5"] == (5.0, 30.0)  # the "(<272K context length)" note is dropped
    assert prices["gpt-5.4-mini"] == (0.75, 4.5)  # not the Batch table's half price
    assert prices["gpt-6.3-astra"] == (8.0, 40.0)


def test_claude_reads_model_pricing_and_skips_retired_and_long_prompt_rows():
    reading = drift.READERS["claude"](page("claude"))
    assert reading.prices["claude-opus-5-5"] == (4.0, 20.0)
    assert reading.prices["claude-sonnet-5"] == (2.0, 10.0)  # footnote mark dropped
    assert reading.prices["claude-haiku-5-5"] == (0.1, 0.5)  # the "up to 100,000" row
    assert reading.prices["claude-haiku-4-5"] == (1.0, 5.0)  # not the cloud table's $9
    assert reading.prices["claude-mythos-5-2"] == (8.0, 40.0)
    assert reading.retired == {"claude-opus-4-1"}
    assert "claude-opus-4-1" not in reading.prices


def test_gemini_reads_the_standard_paid_text_rate_of_each_model_section():
    reading = drift.READERS["gemini"](page("gemini"))
    # "$2.00, prompts <= 200k tokens / $4.00, prompts > 200k tokens"
    assert reading.prices["gemini-3.1-pro-preview"] == (2.0, 12.0)
    assert reading.prices["gemini-3.1-pro-preview-customtools"] == (2.0, 12.0)
    # "$0.50 (text / image / video) / $1.00 (audio)"
    assert reading.prices["gemini-3-flash-preview"] == (0.5, 3.0)
    # "$0.50 through December 31, 2026 / $1.00 starting January 1, 2027"
    assert reading.prices["gemini-3.8-flash-tts"] == (1.0, 18.0)
    assert not any(name.startswith("lyria") for name in reading.listed())


def test_elevenlabs_reads_the_text_to_speech_cards_by_their_page_names():
    reading = drift.READERS["elevenlabs"](page("elevenlabs"))
    assert reading.prices == {"eleven_multilingual_v2": (0.08,), "eleven_flash_v2_5": (0.04,)}
    assert reading.extra == ["v4"]


@pytest.mark.parametrize("bad", ["$1 or $2", "from $0.4", "", "not offered"])
def test_ambiguous_rate_is_unclear_never_a_price(bad):
    text = page("openai").replace("| $0.10 | $0.50 |", f"| {bad} | $0.50 |", 1)
    reading = drift.READERS["openai"](text)
    assert "gpt-6-luna" not in reading.prices
    assert "gpt-6-luna" in reading.unclear


def test_ambiguous_gemini_cell_is_unclear():
    text = page("gemini").replace("$1.00 (audio)", "$0.70 (text, long prompts)", 1)
    reading = drift.READERS["gemini"](text)
    assert "gemini-3-flash-preview" not in reading.prices
    assert "ambiguous" in reading.unclear["gemini-3-flash-preview"]


def test_a_model_listed_twice_with_different_prices_is_unclear():
    row = "| gpt-4o | $2.50 | $10.00 | $1.25 |"
    text = page("openai").replace(row, f"{row}\n| gpt-4o | $9.00 | $9.00 | $1.25 |", 1)
    reading = drift.READERS["openai"](text)
    assert reading.unclear["gpt-4o"] == "listed twice with different prices"


@pytest.mark.parametrize(
    ("provider", "change", "message"),
    [
        ("openai", ("### Standard pricing data", "### Prices"), "Standard pricing data"),
        ("openai", ("Prices per 1M tokens.", "Prices per 1K tokens."), "per 1M tokens"),
        ("claude", ("## Model pricing", "## Prices"), "Model pricing"),
        ("claude", ("| Output tokens |", "| Output |"), "Output tokens"),
        ("gemini", ("`gemini-", "`model-"), "gemini model id"),
        ("elevenlabs", ("Price per 1K characters", "Price per character"), "1K characters"),
    ],
)
def test_layout_change_fails_loudly_with_what_is_missing(provider, change, message):
    with pytest.raises(drift.Unreadable, match=message):
        drift.READERS[provider](page(provider).replace(*change))


# ------------------------------------------------------------ comparing


def test_matching_pages_are_a_clean_complete_check(tables, monkeypatch, tmp_path):
    code, out, summary = run(fetch, monkeypatch, tmp_path)
    report = json.loads(out)
    assert code == 0
    assert report["clean"] is True
    assert report["checked"] == sum(len(v) for v in MATCHING.values())
    assert report["changes"] == [] and report["unchecked"] == []
    assert drift.decision(report, True) == "close"
    assert "Every shipped row matches" in summary


def test_drift_is_reported_and_new_models_are_only_notes(tables):
    tables["elevenlabs"]["eleven_flash_v2_5"] = (0.3,)
    tables["openai"]["gpt-5-nano"] = (0.05, 0.4)
    tables["claude"]["claude-opus-4-1"] = (15.0, 75.0)
    report = drift.check(fetch)
    assert report["changes"] == [
        "openai gpt-5-nano is no longer on the price page. "
        "Check whether it was renamed or retired.",
        "claude claude-opus-4-1 is marked retired on the price page.",
        "elevenlabs eleven_flash_v2_5 speech rates (0.3,) vs published (0.04,).",
    ]
    assert any("gpt-6.3-astra" in note for note in report["notes"])
    assert any("v4" in note and "elevenlabs" in note for note in report["notes"])
    assert drift.decision(report, False) == "create"


def test_notes_say_what_changed_for_each_provider_in_plain_sentences(tables):
    tables["elevenlabs"]["eleven_flash_v2_5"] = (0.3,)
    tables["openai"]["gpt-5-nano"] = (0.05, 0.4)
    tables["openai"]["gpt-6-luna"] = (0.11, 0.5)
    tables["claude"]["claude-opus-4-1"] = (15.0, 75.0)
    notes = drift.check(fetch)["provider_notes"]
    by = {line.split(":", 1)[0]: line for line in notes}
    assert list(by) == ["OpenAI", "Google Gemini", "Claude", "ElevenLabs"]
    assert (
        "gpt-6-luna went from $0.11 input and $0.50 output per million tokens "
        "to $0.10 input and $0.50 output per million tokens."
    ) in by["OpenAI"]
    assert "No longer listed: gpt-5-nano." in by["OpenAI"]
    assert "gpt-6.3-astra" in by["OpenAI"]  # a model added on the provider's page
    assert "Marked retired: claude-opus-4-1." in by["Claude"]
    assert (
        "eleven_flash_v2_5 went from $0.30 per 1,000 characters to $0.04 per 1,000 characters."
    ) in by["ElevenLabs"]
    # Sentences, not Python tuples, so a screen reader reads them as words.
    assert not any("(" in line and ",)" in line for line in notes)


def test_a_provider_with_nothing_new_says_so_and_one_unread_says_why():
    assert drift.plain_note("claude") == "Claude: no changes."
    assert drift.plain_note("gemini", unread="HTTP 403 Forbidden") == (
        "Google Gemini: could not be read this week (HTTP 403 Forbidden), "
        "so nothing is known about it."
    )
    assert drift.plain_note("openai", gone=["a", "b", "c"]) == (
        "OpenAI: No longer listed: a, b and c."
    )
    assert [drift.dollars(v) for v in (0.08, 10.0, 0.125, 1.5)] == [
        "$0.08",
        "$10.00",
        "$0.125",
        "$1.50",
    ]


def test_the_issue_body_carries_the_notes_section():
    path = Path(__file__).resolve().parents[3] / ".github/workflows/model-prices.yml"
    text = path.read_text(encoding="utf-8")
    assert '"## Notes"' in text
    assert "report.provider_notes" in text


def test_unreadable_provider_is_named_with_its_reason_and_the_rest_compare(
    tables, monkeypatch, tmp_path
):
    tables["openai"]["gpt-6-luna"] = (0.11, 0.5)
    read = failing(
        claude=http_error(403, "Forbidden"),
        gemini=drift.Unreadable("redirected to another site (example.com), not followed"),
        elevenlabs=TimeoutError(),
    )
    code, out, summary = run(read, monkeypatch, tmp_path)
    report = json.loads(out)
    assert code == 1  # the run fails visibly
    assert report["read"] == ["openai"]
    assert report["unchecked"] == [
        "gemini could not be read: redirected to another site (example.com), not followed.",
        "claude could not be read: HTTP 403 Forbidden.",
        "elevenlabs could not be read: no answer within 25 seconds.",
    ]
    assert report["changes"] == [
        "openai gpt-6-luna picture rates (0.11, 0.5) vs published (0.1, 0.5)."
    ]
    assert "claude could not be read: HTTP 403 Forbidden." in summary


def test_unreadable_without_drift_writes_no_issue_and_fails(tables, monkeypatch, tmp_path):
    code, out, summary = run(failing(claude=http_error(403, "Forbidden")), monkeypatch, tmp_path)
    assert code == 1
    assert out == ""  # an empty report: the workflow's issue job is skipped
    assert "claude could not be read: HTTP 403 Forbidden." in summary
    assert "No issue is written" in summary


def test_nothing_readable_fails_with_a_summary_and_no_issue(tables, monkeypatch, tmp_path):
    read = failing(**{p: URLError("name not resolved") for p in drift.READ_FROM})
    code, out, summary = run(read, monkeypatch, tmp_path)
    assert code == 1
    assert out == ""
    assert "Read 0 of 4 providers" in summary
    assert "No provider could be read" in summary
    for provider in drift.READ_FROM:
        assert f"{provider} could not be read: network error (name not resolved)." in summary


def test_a_page_missing_most_shipped_models_is_unreadable_not_drift(tables):
    tables["openai"].update({f"gpt-9-{n}": (1.0, 2.0) for n in range(6)})
    report = drift.check(fetch)
    assert report["changes"] == []
    assert report["unchecked"] == [
        "openai could not be read: only 3 of the 9 shipped models were found, "
        "so the page layout has probably changed."
    ]


def test_a_shipped_row_with_an_unclear_price_is_unchecked(tables):
    report = drift.check(lambda url: fetch(url).replace("| $0.10 | $0.50 |", "| - | $0.50 |", 1))
    unclear = "openai gpt-6-luna not compared: its price cell could not be read."
    assert unclear in report["unchecked"]
    assert drift.decision(report, True) == "none"


def test_drift_is_one_issue_and_only_complete_clean_input_can_close():
    clean = {"changes": [], "unchecked": [], "checked": 1}
    assert drift.decision(clean, True) == "close"
    assert drift.decision(clean, False) == "none"
    assert drift.decision(dict(clean, checked=0), True) == "none"
    assert drift.decision(dict(clean, unchecked=["x"]), True) == "none"
    changed = dict(clean, changes=["one", "two"])
    assert drift.decision(changed, True) == "update"
    assert drift.decision(changed, False) == "create"


def test_real_shipped_tables_still_load():
    shipped = drift.shipped()
    assert set(shipped) == set(drift.READ_FROM) == set(drift.SOURCES) == set(drift.READERS)
    assert all(shipped.values())


# ------------------------------------------------------------ fetching


class Response:
    def __init__(self, body, kind):
        self.body, self.headers = body, {"Content-Type": kind}

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_fetch_asks_for_markdown_with_a_generic_client_name(monkeypatch):
    seen = []

    class Opener:
        def open(self, request, timeout):
            seen.append(request)
            return Response(b"# Pricing", "text/markdown; charset=utf-8")

    monkeypatch.setattr(drift, "build_opener", lambda *handlers: Opener())
    assert drift.fetch(drift.READ_FROM["elevenlabs"]) == "# Pricing"
    headers = {k.lower(): v for k, v in seen[0].header_items()}
    assert headers["accept"] == "text/markdown"
    assert headers["user-agent"] == drift.USER_AGENT
    assert "@" not in drift.USER_AGENT


def test_fetch_refuses_a_page_that_is_not_markdown(monkeypatch):
    class Opener:
        def open(self, request, timeout):
            return Response(b"<html></html>", "text/html; charset=utf-8")

    monkeypatch.setattr(drift, "build_opener", lambda *handlers: Opener())
    with pytest.raises(drift.Unreadable, match="served text/html; charset=utf-8, not Markdown"):
        drift.fetch(drift.READ_FROM["openai"])
    with pytest.raises(ValueError, match="unknown source"):
        drift.fetch("https://example.com/pricing.md")


def test_redirect_to_another_site_is_refused_and_named():
    request = Request(drift.READ_FROM["gemini"])
    with pytest.raises(drift.Unreadable, match=r"another site \(example\.com\)"):
        drift.SameSite().redirect_request(request, None, 301, "Moved", {}, "https://example.com/x")


def test_schedule_keeps_provider_input_out_of_the_write_job_code():
    import yaml

    path = Path(__file__).resolve().parents[3] / ".github/workflows/model-prices.yml"
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    trigger = workflow.get("on", workflow.get(True))
    assert list(trigger) == ["schedule"]
    assert len(trigger["schedule"]) == 1
    assert workflow["permissions"] == {}
    compare, report = (workflow["jobs"][key] for key in ("compare", "report"))
    assert compare["permissions"] == {"contents": "read"}
    assert report["permissions"] == {"issues": "write"}
    assert report["needs"] == "compare"
    # An empty report (nothing to say) must skip the issue writer entirely.
    assert "needs.compare.outputs.report != ''" in report["if"]
    assert len(report["steps"]) == 1
    script = report["steps"][0]["with"]["script"]
    assert "${{" not in script
    assert "process.env.RESULT" in script
    assert "github-actions[bot]" in script
