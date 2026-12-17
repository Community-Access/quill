"""Perspective Connect sign-in: PKCE, state, resource, refresh, sign-out."""

from __future__ import annotations

import base64
import hashlib
import logging
import threading
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlsplit

import pytest

from quill.core import connect
from quill.core.auth.token_bundle import TokenBundle
from quill.core.connect import QUILL_SCAN, ConnectApp
from quill.core.connect.auth import (
    NAMESPACE,
    ConnectSession,
    LoopbackListener,
    authorization_url,
)
from quill.core.connect.errors import (
    NOT_SET_UP_MESSAGE,
    ConnectNotSetUpError,
    ConnectOfflineError,
    ConnectSignInError,
    ConnectSignInLocalError,
)
from quill.core.secrets import SecretRef, SecretsManager, SecretsWipeIncomplete

from .fakes import FakePoster, FakeWaiter, MemorySecrets

RESOURCE = "https://perspectiveconnect.com/api"
TOKEN_URL = "https://perspectiveconnect.com/api/oauth/token"


def _session(poster: FakePoster, *, now: float = 1000.0, app: ConnectApp = QUILL_SCAN):
    secrets = SecretsManager(MemorySecrets())
    return ConnectSession(app, secrets=secrets, poster=poster, now=lambda: now), secrets


def _store(secrets: SecretsManager, **fields: object) -> None:
    secrets.set(SecretRef(NAMESPACE, "tokens"), TokenBundle(**fields).to_json())  # type: ignore[arg-type]


def _sign_in(session: ConnectSession, **waiter_kwargs: object):
    opened: list[str] = []
    waiters: list[FakeWaiter] = []

    def factory(app: ConnectApp, state: str) -> FakeWaiter:
        waiter = FakeWaiter(app, state, **waiter_kwargs)  # type: ignore[arg-type]
        waiters.append(waiter)
        return waiter

    result = session.sign_in(opened.append, factory)
    return result, opened, waiters


#: The client ID Connect issued when QUILL Scan registered (2026-12-09).
ISSUED = "00df9823-1caf-4acf-8f81-eef931a0d2b5"


def test_quill_scan_is_the_shipped_client_and_redirect() -> None:
    assert connect.CLIENT_ID == ISSUED
    assert QUILL_SCAN.client_id == ISSUED
    assert QUILL_SCAN.display_name == "QUILL Scan"
    assert QUILL_SCAN.redirect_uri == "http://127.0.0.1:49218/callback"


def test_the_authorize_url_carries_resource_scope_pkce_and_state() -> None:
    poster = FakePoster({"access_token": "a1", "refresh_token": "r1", "expires_in": 3600})
    session, _ = _session(poster)
    _bundle, opened, waiters = _sign_in(session)
    parts = urlsplit(opened[0])
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == (
        "https://perspectiveconnect.com/oauth/authorize"
    )
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    assert query["response_type"] == "code"
    assert query["client_id"] == ISSUED
    assert query["redirect_uri"] == "http://127.0.0.1:49218/callback"
    assert query["resource"] == RESOURCE
    assert query["scope"] == "read write"
    assert query["code_challenge_method"] == "S256"
    assert query["state"] == waiters[0].state and len(query["state"]) >= 32
    # The challenge is the S256 of the verifier sent in the exchange.
    verifier = poster.calls[0][1]["code_verifier"]
    digest = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    assert query["code_challenge"] == digest.decode()
    assert waiters[0].closed


def test_the_code_exchange_includes_resource_and_stores_both_tokens() -> None:
    poster = FakePoster({"access_token": "a1", "refresh_token": "r1", "expires_in": 3600})
    session, _ = _session(poster)
    bundle, _opened, _ = _sign_in(session)
    url, fields = poster.calls[0]
    assert url == TOKEN_URL
    assert fields["grant_type"] == "authorization_code"
    assert fields["code"] == "the-code"
    assert fields["client_id"] == ISSUED
    assert fields["redirect_uri"] == "http://127.0.0.1:49218/callback"
    assert fields["resource"] == RESOURCE
    assert bundle is not None and bundle.access_token == "a1"
    assert session.is_signed_in()
    assert session.bundle().refresh_token == "r1"


def test_a_state_that_does_not_match_is_refused_before_exchange() -> None:
    poster = FakePoster({"access_token": "a1"})
    session, _ = _session(poster)
    with pytest.raises(ConnectSignInError):
        _sign_in(session, state_back="somebody-elses-state")
    assert poster.calls == []
    assert not session.is_signed_in()


def test_a_cancelled_sign_in_returns_nothing() -> None:
    session, _ = _session(FakePoster())
    result = session.sign_in(
        lambda _url: None, lambda app, state: FakeWaiter(app, state), cancelled=lambda: True
    )
    assert result is None


def test_a_browser_that_will_not_open_is_said_plainly() -> None:
    session, _ = _session(FakePoster())
    with pytest.raises(ConnectSignInLocalError):
        session.sign_in(lambda _url: False, lambda app, state: FakeWaiter(app, state))


def test_an_empty_client_id_says_connect_is_not_set_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUILL_CONNECT_CLIENT_ID", raising=False)
    session, _ = _session(FakePoster(), app=ConnectApp(client_id="", display_name="Other App"))
    opened: list[str] = []
    with pytest.raises(ConnectNotSetUpError) as raised:
        session.sign_in(opened.append, lambda app, state: FakeWaiter(app, state))
    assert raised.value.message == NOT_SET_UP_MESSAGE
    assert "QUILL-" not in raised.value.message
    assert opened == []


def test_a_dev_build_may_override_the_client_id(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import paths

    monkeypatch.setenv("QUILL_CONNECT_CLIENT_ID", "test-client")
    monkeypatch.setattr(paths, "_DEV_BUILD", True)
    assert QUILL_SCAN.effective_client_id() == "test-client"
    monkeypatch.setattr(paths, "_DEV_BUILD", False)
    assert QUILL_SCAN.effective_client_id() == ISSUED


def test_another_family_app_brings_its_own_client_id() -> None:
    other = ConnectApp(
        client_id="QUILL Studio", display_name="QUILL Studio", redirect_ports=(49300,)
    )
    url = authorization_url(
        "https://perspectiveconnect.com", other.client_id, other.redirect_uri, "c", "s"
    )
    query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert query["client_id"] == "QUILL Studio"
    assert query["redirect_uri"] == "http://127.0.0.1:49300/callback"


def test_a_token_is_refreshed_five_minutes_before_it_expires() -> None:
    poster = FakePoster({"access_token": "a2", "refresh_token": "r2", "expires_in": 3600})
    session, secrets = _session(poster, now=1000.0)
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=1000.0 + 600)
    assert session.access_token() == "a1"  # ten minutes left: no refresh
    assert poster.calls == []
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=1000.0 + 200)
    assert session.access_token() == "a2"  # under five minutes left
    _url, fields = poster.calls[0]
    assert fields == {
        "grant_type": "refresh_token",
        "refresh_token": "r1",
        "client_id": ISSUED,
        "resource": RESOURCE,
    }
    stored = session.bundle()
    assert (stored.access_token, stored.refresh_token) == ("a2", "r2")  # both replaced


def test_invalid_grant_wipes_the_session_and_asks_to_sign_in_again() -> None:
    poster = FakePoster({"error": "invalid_grant"})
    session, secrets = _session(poster)
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    with pytest.raises(ConnectSignInError) as raised:
        session.force_refresh()
    assert "Sign in again" in raised.value.message
    assert not session.is_signed_in()


def test_invalid_grant_after_another_app_rotated_uses_its_tokens() -> None:
    secrets = SecretsManager(MemorySecrets())

    def poster(url: str, fields: dict[str, str]) -> dict[str, object]:
        # Another family app refreshed first and stored the rotated pair.
        _store(secrets, access_token="a9", refresh_token="r9", expires_at=9000.0)
        return {"error": "invalid_grant"}

    session = ConnectSession(QUILL_SCAN, secrets=secrets, poster=poster, now=lambda: 1000.0)
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    assert session.force_refresh() == "a9"
    assert session.is_signed_in()


def test_a_refresh_with_no_network_is_offline_not_signed_out() -> None:
    def poster(url: str, fields: dict[str, str]) -> dict[str, object]:
        raise OSError("down")

    secrets = SecretsManager(MemorySecrets())
    session = ConnectSession(QUILL_SCAN, secrets=secrets, poster=poster, now=lambda: 1000.0)
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    with pytest.raises(ConnectOfflineError):
        session.force_refresh()
    assert session.is_signed_in()


def test_not_signed_in_is_a_sign_in_error() -> None:
    session, _ = _session(FakePoster())
    with pytest.raises(ConnectSignInError):
        session.access_token()


def test_sign_out_revokes_then_forgets() -> None:
    poster = FakePoster({})
    session, secrets = _session(poster)
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    session.sign_out()
    assert poster.calls == [
        (
            "https://perspectiveconnect.com/api/oauth/revoke",
            {"token": "r1", "client_id": ISSUED},
        )
    ]
    assert not session.is_signed_in()


class _StuckTokens(MemorySecrets):
    """The vault keeps the tokens entry however often it is deleted."""

    def delete(self, cred_name: str) -> bool:
        return False if cred_name == f"quill-{NAMESPACE}-tokens" else super().delete(cred_name)


def _stuck_session(poster: FakePoster) -> tuple[ConnectSession, SecretsManager]:
    secrets = SecretsManager(_StuckTokens())
    return ConnectSession(QUILL_SCAN, secrets=secrets, poster=poster, now=lambda: 1000.0), secrets


def test_a_sign_out_that_leaves_a_token_raises_instead_of_reporting_success() -> None:
    session, secrets = _stuck_session(FakePoster({}))
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    with pytest.raises(SecretsWipeIncomplete) as raised:
        session.sign_out()
    assert raised.value.remaining == ("tokens",)
    assert "r1" not in str(raised.value) and "a1" not in str(raised.value)
    assert session.is_signed_in()  # still true, so Sign out stays on offer


def test_invalid_grant_with_a_stuck_wipe_still_asks_to_sign_in_again() -> None:
    session, secrets = _stuck_session(FakePoster({"error": "invalid_grant"}))
    _store(secrets, access_token="a1", refresh_token="r1", expires_at=5000.0)
    with pytest.raises(ConnectSignInError):  # not SecretsWipeIncomplete
        session.force_refresh()


def test_an_http_service_address_is_refused() -> None:
    poster = FakePoster({"access_token": "a1"})
    session = ConnectSession(
        QUILL_SCAN,
        secrets=SecretsManager(MemorySecrets()),
        poster=poster,
        base="http://perspectiveconnect.example",
    )
    with pytest.raises(Exception) as raised:
        session.exchange("c", QUILL_SCAN.redirect_uri, "v")
    assert "HTTPS" in str(raised.value)
    assert poster.calls == []


def test_no_token_code_or_verifier_reaches_the_log(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    poster = FakePoster(
        {"access_token": "SECRET-ACCESS", "refresh_token": "SECRET-REFRESH", "expires_in": 1},
        {"access_token": "SECRET-ACCESS-2", "refresh_token": "SECRET-REFRESH-2"},
    )
    session, _ = _session(poster)
    _sign_in(session, code="SECRET-CODE")
    session.access_token()  # expires_in 1: refreshes
    session.sign_out()
    verifier = poster.calls[0][1]["code_verifier"]
    text = "\n".join(r.getMessage() for r in caplog.records)
    for secret in ("SECRET-ACCESS", "SECRET-REFRESH", "SECRET-CODE", verifier):
        assert secret not in text
    assert "signed in" in text


def test_the_loopback_listener_refuses_a_mismatched_state() -> None:
    listener = LoopbackListener(QUILL_SCAN, "good-state", port=0)
    assert listener.redirect_uri.startswith("http://127.0.0.1:")
    assert listener.redirect_uri.endswith("/callback")

    answers: list[int] = []

    def hit() -> None:
        try:
            urllib.request.urlopen(  # noqa: S310 - loopback, this test's own listener
                f"{listener.redirect_uri}?code=c&state=bad-state", timeout=5
            )
        except urllib.error.HTTPError as error:
            answers.append(error.code)

    thread = threading.Thread(target=hit)
    thread.start()
    redirect = listener.wait(10, lambda: False)
    thread.join(5)
    assert redirect is not None
    assert redirect.code == "" and redirect.error == "state_mismatch"
    assert answers == [400]


def test_a_busy_port_is_a_plain_local_error() -> None:
    first = LoopbackListener(QUILL_SCAN, "s", port=0)
    try:
        port = int(first.redirect_uri.split(":")[2].split("/")[0])
        app = ConnectApp(client_id="x", display_name="QUILL Scan", redirect_ports=(port,))
        with pytest.raises(ConnectSignInLocalError) as raised:
            LoopbackListener(app, "s")
        assert "QUILL Scan" in raised.value.message
    finally:
        first.close()


def test_a_busy_port_moves_on_to_the_next_registered_one() -> None:
    first = LoopbackListener(QUILL_SCAN, "s", port=0)
    spare = LoopbackListener(QUILL_SCAN, "s", port=0)
    busy = int(first.redirect_uri.split(":")[2].split("/")[0])
    free = int(spare.redirect_uri.split(":")[2].split("/")[0])
    spare.close()
    try:
        app = ConnectApp(client_id="x", display_name="QUILL Scan", redirect_ports=(busy, free))
        second = LoopbackListener(app, "s")
        try:
            assert second.redirect_uri == f"http://127.0.0.1:{free}/callback"
        finally:
            second.close()
    finally:
        first.close()


def test_every_port_scan_listens_on_is_one_to_register() -> None:
    uris = QUILL_SCAN.redirect_uris()
    assert uris[0] == QUILL_SCAN.redirect_uri == "http://127.0.0.1:49218/callback"
    assert len(uris) == len(set(uris)) == 5
