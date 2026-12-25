"""Tests for the accessible OAuth device-flow sign-in engine (AI-19)."""

from __future__ import annotations

import pytest

from quill.core.ai import device_login as dl


def _config() -> dl.DeviceFlowConfig:
    return dl.DeviceFlowConfig(
        client_id="quill-app",
        device_authorization_url="https://example.com/device",
        token_url="https://example.com/token",
        scope="ai.generate",
    )


def _grant() -> dl.DeviceCodeGrant:
    return dl.DeviceCodeGrant(
        device_code="DEV-123",
        user_code="WDJB-MJHT",
        verification_uri="https://example.com/activate",
        interval=5.0,
        expires_in=900.0,
    )


def test_request_device_code_parses_response():
    def poster(url, form):
        assert url == "https://example.com/device"
        assert form == {"client_id": "quill-app", "scope": "ai.generate"}
        return {
            "device_code": "DEV-123",
            "user_code": "WDJB-MJHT",
            "verification_uri": "https://example.com/activate",
            "interval": 5,
            "expires_in": 600,
        }

    grant = dl.request_device_code(_config(), poster=poster)
    assert grant.user_code == "WDJB-MJHT"
    assert grant.interval == 5.0
    assert grant.expires_in == 600.0


def test_poll_once_classifies_states():
    config = _config()
    grant = _grant()

    assert (
        dl.poll_once(config, grant, poster=lambda u, f: {"error": "authorization_pending"}).status
        == dl.STATUS_PENDING
    )
    assert (
        dl.poll_once(config, grant, poster=lambda u, f: {"error": "slow_down"}).status
        == dl.STATUS_SLOW_DOWN
    )
    assert (
        dl.poll_once(config, grant, poster=lambda u, f: {"error": "access_denied"}).status
        == dl.STATUS_DENIED
    )
    assert (
        dl.poll_once(config, grant, poster=lambda u, f: {"error": "expired_token"}).status
        == dl.STATUS_EXPIRED
    )
    authorized = dl.poll_once(config, grant, poster=lambda u, f: {"access_token": "tok"})
    assert authorized.status == dl.STATUS_AUTHORIZED
    assert authorized.tokens == {"access_token": "tok"}


def test_run_device_login_succeeds_after_pending():
    replies = [
        {"error": "authorization_pending"},
        {"error": "authorization_pending"},
        {"access_token": "tok", "token_type": "bearer"},
    ]

    def poster(url, form):
        return replies.pop(0)

    slept: list[float] = []
    result = dl.run_device_login(
        _config(),
        _grant(),
        poster=poster,
        clock=lambda: 0.0,
        sleeper=slept.append,
    )
    assert result.status == dl.STATUS_AUTHORIZED
    assert result.tokens["access_token"] == "tok"
    assert slept == [5.0, 5.0]


def test_run_device_login_backs_off_on_slow_down():
    replies = [
        {"error": "slow_down"},
        {"access_token": "tok"},
    ]

    def poster(url, form):
        return replies.pop(0)

    slept: list[float] = []
    result = dl.run_device_login(
        _config(),
        _grant(),
        poster=poster,
        clock=lambda: 0.0,
        sleeper=slept.append,
    )
    assert result.status == dl.STATUS_AUTHORIZED
    assert slept == [10.0]  # interval grew from 5 to 10


def test_run_device_login_expires_at_deadline():
    clock_value = {"t": 0.0}

    def clock():
        clock_value["t"] += 100.0
        return clock_value["t"]

    def poster(url, form):
        return {"error": "authorization_pending"}

    grant = dl.DeviceCodeGrant(
        device_code="DEV-123",
        user_code="WDJB-MJHT",
        verification_uri="https://example.com/activate",
        interval=5.0,
        expires_in=120.0,
    )
    result = dl.run_device_login(
        _config(), grant, poster=poster, clock=clock, sleeper=lambda s: None
    )
    assert result.status == dl.STATUS_EXPIRED


def test_run_device_login_stops_on_denied():
    def poster(url, form):
        return {"error": "access_denied"}

    result = dl.run_device_login(
        _config(), _grant(), poster=poster, clock=lambda: 0.0, sleeper=lambda s: None
    )
    assert result.status == dl.STATUS_DENIED


def test_announcements_are_spoken():
    grant = _grant()
    spoken = dl.announce_device_code(grant)
    assert "https://example.com/activate" in spoken
    assert "WDJB-MJHT" in spoken
    assert "15 minutes" in spoken

    assert "connected" in dl.describe_login_result(dl.PollResult(dl.STATUS_AUTHORIZED, tokens={}))
    denied = dl.describe_login_result(
        dl.PollResult(dl.STATUS_DENIED, error="You declined the sign-in request.")
    )
    assert "declined" in denied


# --------------------------------------------------------------------------- #
# #4714 row 1: one failed poll does not throw away a code that is still good
# --------------------------------------------------------------------------- #


def _scripted(replies):
    """A poster that raises the exceptions in *replies* and returns the rest."""
    asked: list[int] = []

    def poster(url, form):
        asked.append(1)
        reply = replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return reply

    return poster, asked


def _run(poster, slept=None, grant=None):
    return dl.run_device_login(
        _config(),
        grant or _grant(),
        poster=poster,
        clock=lambda: 0.0,
        sleeper=(slept if slept is not None else []).append,
    )


def test_a_dropped_poll_keeps_the_pending_sign_in_and_it_still_succeeds():
    from urllib.error import URLError

    poster, asked = _scripted([
        {"error": "authorization_pending"},
        URLError("connection reset"),
        TimeoutError("timed out"),
        {"access_token": "tok"},
    ])
    slept: list[float] = []

    result = _run(poster, slept)

    assert result.status == dl.STATUS_AUTHORIZED
    assert result.tokens == {"access_token": "tok"}
    assert len(asked) == 4
    assert slept == [5.0, 5.0, 5.0]  # each failure waited one ordinary interval


def test_a_server_hiccup_in_the_reply_is_asked_again():
    poster, _asked = _scripted([
        {"error": "server_error"},
        {},
        {"error": "temporarily_unavailable"},
        {"access_token": "t"},
    ])

    assert _run(poster).status == dl.STATUS_AUTHORIZED


def test_failures_in_a_row_past_the_limit_give_up_with_the_last_one():
    errors = [ConnectionResetError(f"reset {n}") for n in range(dl.TRANSIENT_POLL_LIMIT + 1)]
    poster, asked = _scripted(list(errors))

    with pytest.raises(ConnectionResetError) as caught:
        _run(poster)

    assert caught.value is errors[-1]
    assert len(asked) == dl.TRANSIENT_POLL_LIMIT + 1  # bounded: it does not poll for ever


def test_an_answer_between_failures_starts_the_count_again():
    replies = []
    for _round in range(3):
        replies += [OSError("down")] * dl.TRANSIENT_POLL_LIMIT
        replies.append({"error": "authorization_pending"})
    replies.append({"access_token": "tok"})
    poster, _asked = _scripted(replies)

    assert _run(poster).status == dl.STATUS_AUTHORIZED


def test_repeated_server_errors_end_as_the_error_they_are():
    poster, asked = _scripted([{"error": "server_error"}] * (dl.TRANSIENT_POLL_LIMIT + 1))

    result = _run(poster)

    assert result.status == dl.STATUS_ERROR
    assert result.error == "server_error"
    assert len(asked) == dl.TRANSIENT_POLL_LIMIT + 1


def test_a_refusal_or_a_real_error_is_never_retried():
    for reply in ({"error": "access_denied"}, {"error": "invalid_client"}):
        poster, asked = _scripted([reply, {"access_token": "must not be reached"}])
        assert _run(poster).status in (dl.STATUS_DENIED, dl.STATUS_ERROR)
        assert len(asked) == 1


def test_an_error_that_is_not_the_network_is_raised_at_once():
    import ssl

    for error in (ValueError("bad"), ssl.SSLCertVerificationError("not trusted")):
        poster, asked = _scripted([error, {"access_token": "must not be reached"}])
        with pytest.raises(type(error)):
            _run(poster)
        assert len(asked) == 1


def test_a_cancel_from_the_sleeper_still_stops_a_retrying_sign_in():
    class Cancelled(Exception):
        pass

    def sleeper(_seconds):
        raise Cancelled

    poster, asked = _scripted([OSError("down"), {"access_token": "tok"}])
    with pytest.raises(Cancelled):
        dl.run_device_login(_config(), _grant(), poster=poster, clock=lambda: 0.0, sleeper=sleeper)
    assert len(asked) == 1


def test_failures_never_outlive_the_code():
    now = {"t": 0.0}

    def clock():
        now["t"] += 100.0
        return now["t"]

    replies = [OSError("down"), {"error": "authorization_pending"}] * 50
    poster, _asked = _scripted(replies)
    grant = dl.DeviceCodeGrant(
        device_code="D", user_code="U", verification_uri="https://e/x", expires_in=300.0
    )

    result = dl.run_device_login(
        _config(), grant, poster=poster, clock=clock, sleeper=lambda _s: None
    )

    assert result.status == dl.STATUS_EXPIRED


def test_the_hosted_service_being_briefly_unreachable_is_transient():
    from quill.core.ai.gateway_errors import (
        GatewayAuthError,
        GatewayCertificateError,
        GatewayServiceError,
        GatewayUnreachableError,
    )

    assert dl.is_transient_poll_error(GatewayUnreachableError("x"))
    assert dl.is_transient_poll_error(GatewayServiceError("x"))
    assert not dl.is_transient_poll_error(GatewayCertificateError("x"))
    assert not dl.is_transient_poll_error(GatewayAuthError("x"))
