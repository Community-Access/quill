"""Find Streams marks subscriber-only links apart from playable public streams (#2350).

A DI.FM page lists its paid mounts (``premN.di.fm``) beside the free ones, and
a station's paid mount often sits under ``/premium``. Those play only with a
subscriber's own key, so Find Streams lists them last as "Subscriber only",
says why, and never opens them -- nothing tries to get past the sign-in. A
401 or 403 from any other link is explained as a sign-in or subscription,
still "not checked", never as dead.

Fixtures only: every page and probe is answered in memory.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import quill.core.radio.link_finder as lf
from quill.core.radio import live_check
from quill.core.radio.address_kind import is_subscriber_only_url
from quill.core.radio.find_streams_text import row_status, summary_sentence
from quill.core.radio.live_check import HttpReply, verdict_from_reply
from quill.core.radio.page_links import PageStreamCandidate

_MP3 = (Path(__file__).parent / "fixtures" / "live_check" / "mp3_prefix.bin").read_bytes()

_PUBLIC = "https://pub1.example.org/ambient"
_DI_PREMIUM = "https://prem2.di.fm/ambient_hi"
_PATH_PREMIUM = "https://stream.example.org/premium/jazz"
_PAGE = (
    "<html><head><title>Example Radio</title></head><body>"
    f'<audio src="{_PUBLIC}"></audio>'
    f'<audio src="{_DI_PREMIUM}"></audio>'
    f'<audio src="{_PATH_PREMIUM}"></audio>'
    "</body></html>"
)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (_DI_PREMIUM, True),
        ("http://prem1.di.fm:80/trance?key", True),
        ("https://PREM.DI.FM/x", True),
        (_PATH_PREMIUM, True),
        ("https://stream.example.org/Premium", True),
        (_PUBLIC, False),
        ("https://pub2.di.fm/ambient", False),
        ("https://prem2.di.fm.example.net/x", False),
        ("https://stream.example.org/premiumjazz", False),
        ("https://example.org/listen?tier=premium", False),
        ("not a url", False),
    ],
)
def test_subscriber_only_is_judged_from_the_address(url: str, expected: bool) -> None:
    assert is_subscriber_only_url(url) is expected


def test_a_scan_lists_subscriber_only_links_last_and_never_opens_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(lf, "_fetch_html", lambda url: _PAGE)
    probed: list[str] = []

    def probe(url: str, timeout: float) -> HttpReply:
        probed.append(url)
        return HttpReply(200, {"Content-Type": "audio/mpeg", "icy-name": "Ambient"}, _MP3)

    monkeypatch.setattr(lf, "_probe", probe)
    result = lf.scan_page_for_streams("https://radio.example.org/", check_live=True)

    assert probed == [_PUBLIC]  # no request ever reaches a paid mount
    assert [c.url for c in result.candidates] == [_PUBLIC, _DI_PREMIUM, _PATH_PREMIUM]
    assert [c.check for c in result.candidates] == [
        live_check.LIVE,
        live_check.SUBSCRIBER_ONLY,
        live_check.SUBSCRIBER_ONLY,
    ]
    assert not any(c.live for c in result.candidates[1:])
    assert result.left_out == 0  # listed and explained, not silently dropped
    assert row_status(result.candidates[1]) == (
        "Subscriber only: ambient_hi on prem2.di.fm, "
        "it needs a paid subscription, so QUILL did not try to play or check it"
    )
    assert summary_sentence(result.candidates, checked=True) == (
        "Found 1 live stream and 2 links for subscribers only, which QUILL did not try."
    )


def _subscriber_row(url: str) -> PageStreamCandidate:
    row = PageStreamCandidate(url, "directory")
    row.check, row.check_note = live_check.SUBSCRIBER_ONLY, live_check.SUBSCRIBER_NOTE
    return row


def test_a_subscriber_only_link_takes_none_of_the_check_limit() -> None:
    probed: list[str] = []

    def get(url: str, timeout: float) -> HttpReply:
        probed.append(url)
        return HttpReply(200, {"Content-Type": "audio/mpeg"}, _MP3)

    verdicts = live_check.check_urls([_DI_PREMIUM, _PATH_PREMIUM, _PUBLIC], get, limit=1)
    assert probed == [_PUBLIC]
    assert verdicts[_PUBLIC].state == live_check.LIVE
    assert verdicts[_DI_PREMIUM] == live_check.Verdict(
        live_check.SUBSCRIBER_ONLY, note=live_check.SUBSCRIBER_NOTE
    )


def test_directory_rows_get_the_same_marking(monkeypatch: pytest.MonkeyPatch) -> None:
    """Find Stations' fallback checks directory rows through the same path."""
    probed: list[str] = []

    def probe(url: str, timeout: float) -> HttpReply:
        probed.append(url)
        return HttpReply(200, {"Content-Type": "audio/mpeg"}, _MP3)

    monkeypatch.setattr(lf, "_probe", probe)
    rows = [
        PageStreamCandidate(_DI_PREMIUM, "directory"),
        PageStreamCandidate(_PUBLIC, "directory"),
    ]
    kept, left_out, not_public = lf._apply_live_check(rows)
    assert probed == [_PUBLIC]
    assert [c.url for c in kept] == [_PUBLIC, _DI_PREMIUM]
    assert kept[1].check == live_check.SUBSCRIBER_ONLY
    assert (left_out, not_public) == (0, 0)


def test_an_unchecked_list_still_counts_subscriber_only_links() -> None:
    rows = [PageStreamCandidate(_PUBLIC, "audio tag"), _subscriber_row(_DI_PREMIUM)]
    assert summary_sentence(rows, checked=False) == (
        "Found 2 stream links, 1 of them for subscribers only, which QUILL did not try."
    )


def test_only_subscriber_only_links_is_said_plainly() -> None:
    assert summary_sentence([_subscriber_row(_DI_PREMIUM)], checked=True) == (
        "Found 1 link for subscribers only, which QUILL did not try."
    )


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_check_is_explained_as_a_sign_in_not_a_dead_link(status: int) -> None:
    verdict = verdict_from_reply(HttpReply(status, {}, b""), "https://x.example.org/live")[0]
    assert verdict.state == live_check.UNCHECKED
    assert verdict.note == f"{live_check.SIGN_IN_NOTE} ({status})"
    assert "sign-in or subscription" in verdict.note


def test_the_details_field_says_subscriber_only() -> None:
    from quill.ui.radio.find_streams_list import details_text

    assert (
        "Status: Subscriber only: it needs a paid subscription, "
        "so QUILL did not try to play or check it"
    ) in details_text(_subscriber_row(_DI_PREMIUM))
