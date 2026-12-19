"""Offline checks of the weekly model and price workflow entry point."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from scripts import model_prices as drift

FIXTURES = Path(__file__).parent / "fixtures" / "model_prices"


def fetch(url):
    name = next(key for key, source in drift.SOURCES.items() if url == source)
    return (FIXTURES / f"{name}.html").read_text(encoding="utf-8")


def test_weekly_check_reports_changes_without_claiming_full_coverage():
    report = drift.check(fetch)
    assert any("gpt-6-luna" in item and "picture" in item for item in report["changes"])
    assert any("gpt-6-luna" in item and "tier" in item for item in report["changes"])
    assert any("gpt-6.2-astra" in item for item in report["unchecked"])
    assert any("claude-haiku-4-5" in item for item in report["changes"])
    assert any("gemini-3-flash-preview" in item for item in report["changes"])
    assert any("eleven_flash_v2_5" in item for item in report["changes"])
    assert drift.decision(report, True) == "update"


def test_fetch_failure_and_unknown_layout_fail_without_closing():
    def missing(url):
        if "openai" in url:
            raise TimeoutError
        return "<html><body>Unavailable</body></html>"

    out = io.StringIO()
    assert drift.main(missing, out) == 1
    report = json.loads(out.getvalue())
    assert all(any(key in row for row in report["unchecked"]) for key in drift.SOURCES)
    assert drift.decision(report, True) == "update"
    assert drift.decision(report, False) == "create"


@pytest.mark.parametrize("bad", ["$1 or $2", "from $0.4", "", "not offered"])
def test_ambiguous_rate_cannot_become_a_clean_result(bad):
    page = fetch(drift.SOURCES["openai"]).replace("$0.11", bad)
    assert "gpt-6-luna" not in drift.rates("openai", page)


def test_drift_is_one_issue_and_only_complete_clean_input_can_close():
    clean = {"changes": [], "unchecked": [], "checked": 1}
    assert drift.decision(clean, True) == "close"
    assert drift.decision(clean, False) == "none"
    assert drift.decision(dict(clean, checked=0), True) != "close"
    changed = dict(clean, changes=["one", "two"])
    assert drift.decision(changed, True) == "update"
    assert drift.decision(changed, False) == "create"


def test_known_model_without_a_price_is_unchecked():
    report = drift.check(lambda url: fetch(url).replace("$0.11", "not listed"))
    assert any("gpt-6-luna" in item for item in report["unchecked"])


def test_incomplete_source_cannot_close_even_when_remaining_rows_match(monkeypatch):
    shipped = drift.shipped()
    monkeypatch.setattr(drift, "shipped", lambda: {"claude": {"claude-haiku-4-5": (1.0, 6.0)}})
    matched = drift.check(fetch)
    assert drift.decision(matched, True) == "close"
    monkeypatch.setattr(drift, "shipped", lambda: {"claude": shipped["claude"]})
    partial = drift.check(fetch)
    assert drift.decision(partial, True) == "update"
    assert partial["unchecked"]


def test_conflicting_and_nonstandard_rows_are_never_selected():
    page = fetch(drift.SOURCES["openai"])
    assert "gpt-6-luna" not in drift.rates("openai", page + page.replace("$0.11", "$0.20"))
    assert not drift.rates("openai", page.replace("Prices", "Batch prices"))
    assert not drift.rates("openai", page.replace("1M tokens", "1K tokens"))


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
    assert len(report["steps"]) == 1
    script = report["steps"][0]["with"]["script"]
    assert "${{" not in script
    assert "process.env.RESULT" in script
    assert "github-actions[bot]" in script
