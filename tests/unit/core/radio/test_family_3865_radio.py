"""Radio and podcast-stats fixes from family #3865 (#3454, #3548)."""

from __future__ import annotations

import io
from types import SimpleNamespace

import pytest

from quill.core.podcasts import year_in_review as yir
from quill.core.radio import locus_sonus as ls
from quill.core.radio import radio_paradise as rp


class _Reply(io.BytesIO):
    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


def _serve(monkeypatch, module, body: str) -> None:
    monkeypatch.setattr(
        module.urllib.request, "urlopen", lambda *a, **kw: _Reply(body.encode("utf-8"))
    )


@pytest.mark.parametrize("body", ["<html>Sign in to continue</html>", "{}", "[]"])
def test_radio_paradise_refuses_a_reply_that_is_not_a_channel_list(monkeypatch, body) -> None:
    _serve(monkeypatch, rp, body)
    with pytest.raises(rp.RadioParadiseError):
        rp._fetch("https://example.test/list")


def test_radio_paradise_accepts_a_channel_list(monkeypatch) -> None:
    _serve(monkeypatch, rp, '[{"slug": "main", "title": "Main Mix"}]')
    assert "main" in rp._fetch("https://example.test/list")


def test_radio_paradise_with_no_answer_and_no_cache_is_unreachable(monkeypatch) -> None:
    monkeypatch.setattr(rp.directory_cache, "resolve", lambda *a, **kw: ("", None))
    with pytest.raises(rp.RadioParadiseError) as info:
        rp.fetch_stations_with_age()
    assert info.value.service_unreachable is True


@pytest.mark.parametrize("body", ["<html>portal</html>", '{"error": 1}'])
def test_locus_sonus_refuses_a_reply_that_is_not_a_list(monkeypatch, body) -> None:
    _serve(monkeypatch, ls, body)
    with pytest.raises(ls.LocusSonusError):
        ls._fetch("https://example.test/list")


def test_locus_sonus_accepts_an_honestly_empty_list(monkeypatch) -> None:
    _serve(monkeypatch, ls, "[]")
    assert ls._fetch("https://example.test/list") == "[]"


def test_a_past_years_review_keeps_its_days_listened_line() -> None:
    """#3548: it was measured against today's year and the line vanished."""
    sessions = [
        SimpleNamespace(date="2025-03-01T10:00:00+00:00", seconds=3600.0, speed=1.0, show_id="a"),
        SimpleNamespace(date="2025-03-02T10:00:00+00:00", seconds=3600.0, speed=1.0, show_id="a"),
    ]
    text = yir.year_in_review(sessions, 2025, today=yir.date(2026, 1, 10))
    assert "You listened on 2 days in 2025." in text
