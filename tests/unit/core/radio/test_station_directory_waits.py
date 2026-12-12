"""Offline Radio directory tests. The clock, transport and system resolver are fakes."""

import threading
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

from quill.core.radio import radio_browser as rb
from quill.core.radio.directory_search import search_variants
from quill.core.radio.models import RadioStation


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setattr(rb, "_cached_mirrors", None)
    for key, initial in (("_discovery", None), ("_retry_until", 0.0)):
        monkeypatch.setattr(rb, key, initial, raising=False)


@pytest.mark.parametrize("slow", ["address", "name"])
def test_search_can_proceed_while_optional_discovery_is_blocked(monkeypatch, slow):
    calls = []
    release = threading.Event()
    blocked = threading.Event()
    monkeypatch.setattr(rb, "_DISCOVERY_WAIT", 0.03, raising=False)

    def hold(part):
        if slow == part:
            blocked.set()
            release.wait(2)

    def addresses(*args):
        calls.append("lookup")
        hold("address")
        return [(0, 0, 0, "", ("192.0.2.1", 80))]

    def name(*args):
        hold("name")
        return ("fixture.example", [], [])

    monkeypatch.setattr(rb.socket, "getaddrinfo", addresses)
    monkeypatch.setattr(rb.socket, "gethostbyaddr", name)
    try:
        assert rb._resolve_mirrors() == [rb._ALL_HOSTS]
        assert blocked.wait(1)
        assert rb._resolve_mirrors() == [rb._ALL_HOSTS]
        assert calls == ["lookup"]
    finally:
        pending = rb._discovery
        release.set()
        if pending:
            assert pending.wait(2)
    assert rb._resolve_mirrors() == ["fixture.example"]


def test_all_failed_mirrors_allow_rediscovery(monkeypatch):
    monkeypatch.setattr(rb, "_cached_mirrors", ["one.example", "two.example"])

    def offline(*args, **kwargs):
        raise TimeoutError("offline")

    monkeypatch.setattr(rb.urllib.request, "urlopen", offline)
    with pytest.raises(rb.RadioBrowserError):
        rb.search_stations("Music")
    assert rb._cached_mirrors is None


@pytest.mark.parametrize("code", [429, 503])
def test_wait_request_applies_across_searches_without_sleeping(monkeypatch, code):
    monkeypatch.setattr(rb, "_cached_mirrors", ["one.example", "two.example"])
    now = [100.0]
    monkeypatch.setattr(rb, "time", SimpleNamespace(monotonic=lambda: now[0]), raising=False)
    calls = []

    def limited(request, **kwargs):
        calls.append(request.host)
        raise HTTPError(request.full_url, code, "Busy", {"Retry-After": "8"}, None)

    monkeypatch.setattr(rb.urllib.request, "urlopen", limited)
    for instant in (100.0, 107.0, 108.0):
        now[0] = instant
        with pytest.raises(rb.RadioBrowserError, match="try again"):
            rb.search_stations("Music")
    assert calls == ["one.example", "one.example"]


@pytest.mark.parametrize(
    ("query", "alternate"),
    [
        ("1009 the mix", "100.9 the mix"),
        ("100.9 the mix", "1009 the mix"),
        ("mix 1009", "mix 100.9"),
    ],
)
def test_directory_keeps_the_frequency_in_place_with_a_two_query_budget(query, alternate):
    def search(text):
        return [RadioStation(name=text, stream_url="https://example.org/music")]

    assert [s.name for s in search_variants(search, query, cap=2)] == [query, alternate]


def test_discovery_failure_is_temporary(monkeypatch):
    def offline(*args):
        raise OSError("offline")

    monkeypatch.setattr(rb.socket, "getaddrinfo", offline)
    assert rb._resolve_mirrors() == [rb._ALL_HOSTS]
    monkeypatch.setattr(rb, "_discover_mirrors", lambda: ["one.example"])
    assert rb._resolve_mirrors() == ["one.example"]


def test_rate_limit_without_headers_stops_failover_and_then_recovers(monkeypatch):
    import io

    monkeypatch.setattr(rb, "_cached_mirrors", ["one.example", "two.example"])
    now = [100.0]
    monkeypatch.setattr(rb, "time", SimpleNamespace(monotonic=lambda: now[0]))
    calls = []

    def limited(request, **kwargs):
        calls.append(request.host)
        if len(calls) == 1:
            raise HTTPError(request.full_url, 429, "Busy", {}, None)
        return io.BytesIO(b"[]")

    monkeypatch.setattr(rb.urllib.request, "urlopen", limited)
    for _ in range(2):
        with pytest.raises(rb.RadioBrowserError, match="try again"):
            rb.search_stations("Music")
    now[0] += 6
    assert rb.search_stations("Music") == []
    assert calls == ["one.example", "one.example"]
