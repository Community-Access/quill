"""The shared Audiobookshelf client against a local fake server on 127.0.0.1.

Nothing here reaches the internet: the fake is bound to loopback, and the
public-looking names (``abs.example.org``) are resolved to it for the test.
"""

from __future__ import annotations

import json
import logging
import socket
from pathlib import Path

import pytest

from quill.core.audiobookshelf import address as abs_address
from quill.core.audiobookshelf import client as abs_client
from quill.core.audiobookshelf import connect as abs_connect
from quill.core.audiobookshelf import errors, wording
from quill.core.audiobookshelf.address import parse_address
from quill.core.audiobookshelf.client import Credentials, ServerClient, signed_url
from quill.core.audiobookshelf.connect import probe
from tests.unit.core.audiobookshelf_fake import (
    BOOK_MULTI,
    BOOK_SINGLE,
    LIB_BOOKS,
    PASSWORD,
    PODCAST,
    TOKEN,
    USER,
    FakeAbs,
    make_certificate,
    resolve_to_loopback,
)


def _lan(fake: FakeAbs, prefix: str = "") -> abs_address.ServerAddress:
    found = parse_address(f"http://127.0.0.1:{fake.port}{prefix}")
    assert found is not None
    return found


def _client(fake: FakeAbs, **kwargs: object) -> ServerClient:
    return ServerClient(_lan(fake), credentials=Credentials(TOKEN), **kwargs)  # type: ignore[arg-type]


# -- addresses --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("typed", "base"),
    [
        ("abs.example.org", "https://abs.example.org"),
        ("https://example.org/audiobookshelf/", "https://example.org/audiobookshelf"),
        ("https://example.org/audiobookshelf/login", "https://example.org/audiobookshelf"),
        ("192.168.1.20:13378", "https://192.168.1.20:13378"),
        ("http://192.168.1.20:13378", "http://192.168.1.20:13378"),
        ("HTTPS://ABS.Example.ORG:443", "https://abs.example.org"),
        ("http://[fd00::5]:13378", "http://[fd00::5]:13378"),
    ],
)
def test_addresses_default_to_https_and_keep_the_proxy_path(typed: str, base: str) -> None:
    found = parse_address(typed)
    assert found is not None and found.base_url == base


@pytest.mark.parametrize(
    "typed", ["", "ftp://abs.example.org", "https://jeff:pw@abs.example.org", "https://"]
)
def test_not_an_address(typed: str) -> None:
    assert parse_address(typed) is None


@pytest.mark.parametrize(
    "host",
    [
        "127.0.0.1",
        "localhost",
        "192.168.1.20",
        "10.0.0.4",
        "172.16.3.3",
        "100.101.102.103",  # Tailscale / CGNAT
        "[fd00::5]",  # IPv6 unique local
        "[fe80::1]",
        "nas",
        "nas.local",
        "abs.lan",
        "abs.home.arpa",
        "my-server.tail1234.ts.net",
    ],
)
def test_own_network_hosts_get_the_warning_not_the_refusal(host: str) -> None:
    found = parse_address(f"http://{host}")
    assert found is not None
    assert found.needs_plain_http_warning and not found.plain_http_refused


@pytest.mark.parametrize("host", ["abs.example.org", "8.8.8.8", "100.128.0.1", "[2606:4700::1]"])
def test_plain_http_to_a_public_address_is_refused(host: str) -> None:
    found = parse_address(f"http://{host}")
    assert found is not None and found.plain_http_refused
    https = parse_address(f"https://{host}")
    assert https is not None and not https.plain_http_refused
    assert not https.needs_plain_http_warning


def test_plain_http_to_public_makes_no_request(
    abs_server: FakeAbs, monkeypatch: pytest.MonkeyPatch
) -> None:
    resolve_to_loopback(monkeypatch, "abs.example.org")
    target = parse_address(f"http://abs.example.org:{abs_server.port}")
    assert target is not None
    with pytest.raises(errors.AbsPlainHttpRefusedError):
        probe(target, username=USER, password=PASSWORD)
    assert abs_server.requests == []
    failure = wording.connect_failure(errors.AbsPlainHttpRefusedError(""), target, used_token=False)
    assert "Tailscale" in failure.written and failure.focus == wording.FOCUS_ADDRESS
    assert "unencrypted" in failure.spoken


def test_split_horizon_dns_counts_as_private_only_when_every_address_is(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda host, port, **_k: [(socket.AF_INET, 1, 6, "", ("192.168.1.20", port))],
    )
    assert abs_connect.resolves_privately("abs.example.org", 80)
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda host, port, **_k: [
            (socket.AF_INET, 1, 6, "", ("192.168.1.20", port)),
            (socket.AF_INET, 1, 6, "", ("93.184.216.34", port)),
        ],
    )
    assert not abs_connect.resolves_privately("abs.example.org", 80)


# -- connecting -------------------------------------------------------------------


def test_login_exchanges_the_password_for_a_token(abs_server: FakeAbs) -> None:
    result = probe(_lan(abs_server), username=USER, password=PASSWORD)
    assert result.credentials.token == TOKEN
    assert result.info.user_name == USER and result.info.version == "2.17.2"
    assert [lib.name for lib in result.libraries] == ["Audiobooks", "Podcasts"]
    line = wording.connected(
        "Home", result.info.user_name, [x.name for x in result.libraries], upgraded=False
    )
    assert line == "Connected to Home as jeff. 2 libraries: Audiobooks, Podcasts."
    login = next(r for r in abs_server.requests if r.path == "/login")
    assert "authorization" not in login.headers


def test_a_pasted_token_is_checked_with_authorize(abs_server: FakeAbs) -> None:
    result = probe(_lan(abs_server), token=TOKEN)
    assert result.info.user_name == USER
    assert all(r.path != "/login" for r in abs_server.requests)
    authorize = next(r for r in abs_server.requests if r.path == "/api/authorize")
    assert authorize.headers["authorization"] == f"Bearer {TOKEN}"


def test_wrong_password_and_wrong_token_say_different_things(abs_server: FakeAbs) -> None:
    target = _lan(abs_server)
    with pytest.raises(errors.AbsUnauthorizedError) as bad_password:
        probe(target, username=USER, password="nope")
    with pytest.raises(errors.AbsUnauthorizedError) as bad_token:
        probe(target, token="not-the-token")
    pw = wording.connect_failure(bad_password.value, target, used_token=False)
    tk = wording.connect_failure(bad_token.value, target, used_token=True)
    assert pw.spoken == "The username or password was not accepted."
    assert pw.focus == wording.FOCUS_PASSWORD
    assert tk.spoken.startswith("The API token was not accepted.")
    assert tk.focus == wording.FOCUS_TOKEN


def test_a_server_too_old_is_named(abs_server: FakeAbs) -> None:
    abs_server.version = "1.6.70"
    with pytest.raises(errors.AbsTooOldError) as caught:
        probe(_lan(abs_server), username=USER, password=PASSWORD)
    said = wording.connect_failure(caught.value, _lan(abs_server), used_token=False).spoken
    assert said == "This server runs Audiobookshelf 1.6.70. Quill needs 2.0 or later."


def test_something_that_is_not_audiobookshelf(abs_server: FakeAbs) -> None:
    abs_server.not_abs = True
    with pytest.raises(errors.AbsNotServerError):
        probe(_lan(abs_server), username=USER, password=PASSWORD)


@pytest.mark.parametrize(
    ("status", "error", "words"),
    [
        (403, errors.AbsForbiddenError, "turned this account away (403)"),
        (502, errors.AbsProxyError, "proxy could not reach Audiobookshelf (502)"),
        (504, errors.AbsProxyError, "proxy could not reach Audiobookshelf (504)"),
        (500, errors.AbsServerError, "answered with an error (500)"),
    ],
)
def test_proxy_and_permission_failures_each_have_a_sentence(
    abs_server: FakeAbs, status: int, error: type[Exception], words: str
) -> None:
    abs_server.fail_status = status
    with pytest.raises(error) as caught:
        probe(_lan(abs_server), username=USER, password=PASSWORD)
    assert words in wording.connect_failure(caught.value, _lan(abs_server), used_token=False).spoken


def test_nothing_answering_is_the_wrong_address() -> None:
    with socket.socket() as spare:
        spare.bind(("127.0.0.1", 0))
        port = spare.getsockname()[1]
    target = parse_address(f"http://127.0.0.1:{port}")
    assert target is not None
    with pytest.raises(errors.AbsUnreachableError) as caught:
        probe(target, username=USER, password=PASSWORD)
    said = wording.connect_failure(caught.value, target, used_token=False)
    assert said.spoken.startswith(f"Nothing answered at 127.0.0.1 port {port}.")
    assert said.focus == wording.FOCUS_ADDRESS


def test_a_slow_server_times_out_rather_than_hanging(abs_server: FakeAbs) -> None:
    abs_server.delay = 1.5
    client = ServerClient(_lan(abs_server), credentials=Credentials(TOKEN), timeout=0.3)
    with pytest.raises(errors.AbsUnreachableError) as caught:
        client.libraries()
    assert (
        "did not answer in time"
        in wording.connect_failure(caught.value, _lan(abs_server), used_token=True).spoken
    )
    assert abs_client.CONNECT_TIMEOUT_SECONDS > abs_client.API_TIMEOUT_SECONDS > 0


def test_a_reverse_proxy_subpath_is_kept_on_every_call(abs_server: FakeAbs) -> None:
    abs_server.prefix = "/audiobookshelf"
    target = _lan(abs_server, "/audiobookshelf")
    result = probe(target, username=USER, password=PASSWORD)
    assert len(result.libraries) == 2
    assert all(r.path.startswith("/audiobookshelf/") for r in abs_server.requests)
    client = ServerClient(target, credentials=result.credentials)
    session = client.start_session(BOOK_MULTI)
    url = client.stream_url(session.tracks[0].content_url)
    # The server's own content URL already carried the prefix: not doubled.
    assert url.count("/audiobookshelf/") == 1
    assert url.startswith(f"http://127.0.0.1:{abs_server.port}/audiobookshelf/api/items/")


def test_modern_tokens_refresh_silently(abs_server: FakeAbs) -> None:
    abs_server.modern_tokens = True
    result = probe(_lan(abs_server), username=USER, password=PASSWORD)
    assert result.credentials.refresh_token
    renewed: list[Credentials] = []
    client = ServerClient(
        _lan(abs_server),
        credentials=Credentials("expired-access-token-xyz", result.credentials.refresh_token),
        on_credentials=renewed.append,
    )
    assert len(client.libraries()) == 2
    assert renewed and renewed[0].token == TOKEN
    refresh = next(r for r in abs_server.requests if r.path == "/auth/refresh")
    assert refresh.headers["x-refresh-token"] == result.credentials.refresh_token


# -- redirects --------------------------------------------------------------------


def test_http_upgraded_to_https_on_the_same_host_is_followed_and_said(
    abs_server: FakeAbs, abs_tls_server: tuple[FakeAbs, str]
) -> None:
    tls, pem = abs_tls_server
    abs_server.redirect_ping_to = f"https://127.0.0.1:{tls.port}/ping"
    target = parse_address(f"http://127.0.0.1:{abs_server.port}")
    assert target is not None
    result = probe(target, username=USER, password=PASSWORD, pinned_pem=pem)
    assert result.upgraded_to_https
    assert result.address.base_url == f"https://127.0.0.1:{tls.port}"
    assert any(r.path == "/login" for r in tls.requests)  # the password went over TLS
    assert all(r.path != "/login" for r in abs_server.requests)
    assert "over HTTPS (the server redirected there)" in wording.connected(
        "Home", USER, ["A"], upgraded=True
    )


def test_a_redirect_to_another_host_is_refused() -> None:
    handler = abs_client._SameHostRedirect()

    class _Req:
        full_url = "https://abs.example.org/ping"

    with pytest.raises(errors.AbsRedirectRefusedError) as caught:
        handler.redirect_request(_Req(), None, 302, "Found", {}, "https://evil.example.net/ping")
    assert caught.value.target == "evil.example.net"
    with pytest.raises(errors.AbsRedirectRefusedError):
        handler.redirect_request(_Req(), None, 302, "Found", {}, "http://abs.example.org/ping")


# -- certificates -----------------------------------------------------------------


def test_an_unknown_certificate_is_untrusted_until_pinned(
    abs_tls_server: tuple[FakeAbs, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    tls, pem = abs_tls_server
    resolve_to_loopback(monkeypatch, "abs.example.org")
    target = parse_address(f"https://abs.example.org:{tls.port}")
    assert target is not None
    with pytest.raises(errors.AbsCertificateUntrustedError):
        probe(target, username=USER, password=PASSWORD)
    assert tls.requests == []  # the password never left before the certificate was trusted
    shown = abs_connect.fetch_certificate(target)
    from quill.core.net import certificate_fingerprint

    assert shown.fingerprint == certificate_fingerprint(pem)
    assert len(shown.fingerprint.split(":")) == 32
    assert shown.subject == "abs.example.org" and shown.self_signed and not shown.expired
    assert len(shown.fingerprint_tail.split(" ")) == 4
    result = probe(target, username=USER, password=PASSWORD, pinned_pem=shown.pem)
    assert result.credentials.token == TOKEN


def test_a_changed_certificate_is_refused(
    abs_tls_server: tuple[FakeAbs, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    tls, _pem = abs_tls_server
    resolve_to_loopback(monkeypatch, "abs.example.org")
    other, _key = make_certificate("abs.example.org")
    target = parse_address(f"https://abs.example.org:{tls.port}")
    assert target is not None
    with pytest.raises(errors.AbsCertificateChangedError) as caught:
        probe(target, username=USER, password=PASSWORD, pinned_pem=other)
    said = wording.connect_failure(caught.value, target, used_token=False, server_name="Home")
    assert said.spoken.startswith("Home's certificate has changed since you trusted it.")
    assert tls.requests == []


def test_safe_mode_makes_no_call(abs_server: FakeAbs) -> None:
    with pytest.raises(errors.AbsSafeModeError):
        probe(_lan(abs_server), username=USER, password=PASSWORD, safe_mode=True)
    with pytest.raises(errors.AbsSafeModeError):
        abs_connect.fetch_certificate(_lan(abs_server), safe_mode=True)
    client = _client(abs_server, safe_mode=True)
    for call in (client.libraries, lambda: client.items(LIB_BOOKS), client.progress_map):
        with pytest.raises(errors.AbsSafeModeError):
            call()
    assert abs_server.requests == []


# -- browsing ---------------------------------------------------------------------


def test_items_sort_page_and_carry_progress(abs_server: FakeAbs) -> None:
    abs_server.progress[(BOOK_SINGLE, "")] = {
        "currentTime": 53400.0,
        "duration": 127200.0,
        "progress": 0.42,
        "isFinished": False,
        "lastUpdate": 1,
    }
    client = _client(abs_server)
    page = client.items(LIB_BOOKS, limit=1)
    assert page.total == 2 and page.has_more and page.items[0].title == "Middlemarch"
    assert wording.book_label(page.items[0]) == (
        "Middlemarch, by George Eliot, 20 hours 30 minutes left, read by Juliet Stevenson"
    )
    by_author = client.items(LIB_BOOKS, sort="media.metadata.authorName")
    assert [i.title for i in by_author.items] == ["Middlemarch", "The Odyssey"]
    odyssey = by_author.items[1]
    assert wording.book_label(odyssey) == (
        "The Odyssey, by Homer and Emily Wilson, 15 minutes, read by Claire Danes"
    )
    sort_request = [r for r in abs_server.requests if "authorName" in r.path]
    assert sort_request and "minified=1" in sort_request[0].path


def test_search_uses_the_servers_endpoint(abs_server: FakeAbs) -> None:
    found = _client(abs_server).search(LIB_BOOKS, "odys")
    assert [i.id for i in found] == [BOOK_MULTI]
    assert any("/search?q=odys" in r.path for r in abs_server.requests)


def test_a_book_has_chapters_and_a_resume_row(abs_server: FakeAbs) -> None:
    abs_server.progress[(BOOK_SINGLE, "")] = {
        "currentTime": 5000.0,
        "duration": 127200.0,
        "progress": 0.04,
        "isFinished": False,
    }
    item = _client(abs_server).item(BOOK_SINGLE)
    assert item is not None and len(item.chapters) == 3
    assert wording.chapter_label(0, item.chapters[0]) == "Chapter 1, Prelude, 6 minutes"
    assert wording.chapter_label(1, item.chapters[1]) == "Chapter 2, 1 hour 1 minute"
    assert item.progress is not None
    assert wording.resume_label(item.progress.current_time, item.chapters) == (
        "Resume at 1 hour 23 minutes, chapter 3, Finale"
    )
    assert wording.resume_label(0, item.chapters) == "Play from the beginning"


def test_finished_books_say_so_and_unstarted_ones_say_nothing(abs_server: FakeAbs) -> None:
    abs_server.progress[(BOOK_SINGLE, "")] = {"isFinished": True, "currentTime": 127200.0}
    page = _client(abs_server).items(LIB_BOOKS)
    labels = [wording.book_label(i) for i in page.items]
    assert labels[0] == "Middlemarch, by George Eliot, finished, read by Juliet Stevenson"
    assert "not started" not in labels[1]


def test_podcast_episodes(abs_server: FakeAbs) -> None:
    show = _client(abs_server).item(PODCAST)
    assert show is not None and show.is_podcast
    assert wording.episode_label(show.episodes[0]) == "Episode One, 3 March 2026, 42 minutes"


def test_continue_listening(abs_server: FakeAbs) -> None:
    abs_server.progress[(BOOK_MULTI, "")] = {"currentTime": 10.0, "duration": 900.0}
    found = _client(abs_server).in_progress(LIB_BOOKS)
    assert [i.id for i in found] == [BOOK_MULTI]


# -- playing ----------------------------------------------------------------------


def test_a_play_session_has_tracks_chapters_and_the_saved_place(abs_server: FakeAbs) -> None:
    abs_server.progress[(BOOK_MULTI, "")] = {"currentTime": 450.0, "duration": 900.0}
    session = _client(abs_server).start_session(BOOK_MULTI)
    assert session.current_time == 450.0 and len(session.tracks) == 2
    track = session.track_at(450.0)
    assert track is not None and track.start_offset == 400.0
    play = next(r for r in abs_server.requests if r.path.endswith("/play"))
    assert play.body["forceDirectPlay"] is True
    assert play.body["deviceInfo"]["clientName"] == "QUILL"


def test_the_stream_url_carries_the_token_only_in_the_query() -> None:
    target = parse_address("https://example.org/audiobookshelf")
    assert target is not None
    url = signed_url(target, "/api/items/li 1/file/9", "tok")
    assert url == "https://example.org/audiobookshelf/api/items/li%201/file/9?token=tok"
    assert signed_url(target, "/api/items/x/file/9", "") == (
        "https://example.org/audiobookshelf/api/items/x/file/9"
    )


# -- the token never lands anywhere ---------------------------------------------


def test_the_token_is_never_in_settings_repr_or_logs(
    abs_server: FakeAbs,
    tmp_path: Path,
    audiobookshelf_secret_store: dict[str, str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    from quill.core.audiobookshelf.servers import (
        SavedServer,
        ServerStore,
        load_credentials,
        save_credentials,
    )
    from quill.stability.redaction import redact_known_secrets, redact_source_tokens

    caplog.set_level(logging.DEBUG)
    result = probe(_lan(abs_server), username=USER, password=PASSWORD)
    server = SavedServer.new("Home", result.address, user_name=USER)
    store = ServerStore(tmp_path)
    store.put(server)
    assert save_credentials(server.id, result.credentials)
    text = (tmp_path / "audiobookshelf" / "servers.json").read_text(encoding="utf-8")
    assert TOKEN not in text and PASSWORD not in text
    assert json.loads(text)["servers"][0]["name"] == "Home"
    assert audiobookshelf_secret_store[f"quill:audiobookshelf:{server.id}:token"] == TOKEN
    loaded = load_credentials(server.id)
    assert loaded is not None and loaded.token == TOKEN
    assert TOKEN not in repr(loaded) and TOKEN not in repr(ServerClient(result.address, loaded))
    assert TOKEN not in caplog.text and PASSWORD not in caplog.text
    session = ServerClient(result.address, loaded).start_session(BOOK_SINGLE)
    url = ServerClient(result.address, loaded).stream_url(session.tracks[0].content_url)
    line = f"mpv loading {url}"
    assert TOKEN not in redact_known_secrets(line)
    assert TOKEN not in redact_source_tokens(line)
    store.remove(server.id)
    assert load_credentials(server.id) is None
    assert not audiobookshelf_secret_store
