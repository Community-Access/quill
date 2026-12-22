"""Streaming keeps its password off command lines and its show text plain (#4715 E1-8).

Core only: no process, no socket. The Icecast login is an HTTP request the
platform layer sends on its own socket; FFmpeg is never given the password.
"""

from __future__ import annotations

import base64

import pytest

from quill.core.streaming import (
    StreamingError,
    StreamSettings,
    icecast_request,
    is_web_address,
    preflight,
    shoutcast_handshake,
    show_text,
    stream_command,
    validate,
)

PASSWORD = "mount-pass-7781-zz"


def _settings(**changes: object) -> StreamSettings:
    return StreamSettings(host="radio.example", port=8000, mount="/live", **changes)  # type: ignore[arg-type]


@pytest.mark.parametrize("kind", ["icecast", "shoutcast"])
def test_no_command_for_either_server_carries_a_password_or_credentials(kind: str) -> None:
    command = stream_command("ffmpeg", _settings(kind=kind), archive_path="C:/show.flac")
    assert "pipe:1" in command
    joined = " ".join(command)
    assert "-password" not in command and "@" not in joined and "icecast://" not in joined
    assert not any(part.startswith("-ice_") for part in command)


def test_the_icecast_login_is_a_put_with_the_credentials_in_its_header() -> None:
    request = icecast_request(_settings(title="Morning show", public=True), PASSWORD).decode()
    head, blank, _rest = request.partition("\r\n\r\n")
    assert blank and head.startswith("PUT /live HTTP/1.1\r\n")
    token = base64.b64encode(f"source:{PASSWORD}".encode()).decode()
    assert f"Authorization: Basic {token}" in head
    assert "Ice-Name: Morning show" in head and "Ice-Public: 1" in head
    assert "Content-Type: audio/mpeg" in head


def test_show_text_is_one_plain_line_each_and_bounded() -> None:
    text = show_text(
        _settings(
            title="Show\r\nIce-Public: 1",
            description="a\x00b\x1fc" + "x" * 400,
            genre="Talk\n",
            website="https://example.org/\r\nX: y",
        )
    )
    assert text["name"] == "Show Ice-Public: 1"
    joined = "".join(text.values())
    assert "\r" not in joined and "\n" not in joined and "\x00" not in joined
    assert len(text["description"]) == 255
    assert text["genre"] == "Talk"
    assert text["website"] == ""  # a malformed address is never passed on


def test_a_header_injecting_name_cannot_add_a_header_to_either_login() -> None:
    settings = _settings(title="Show\r\nAuthorization: Basic eA==", kind="icecast")
    head = icecast_request(settings, PASSWORD).decode().split("\r\n\r\n")[0]
    assert sum(line.startswith("Authorization:") for line in head.split("\r\n")) == 1
    _login, headers = shoutcast_handshake(
        _settings(title="Show\r\nicy-pub:1", kind="shoutcast"), PASSWORD
    )
    # six headers and the blank line, no more
    assert headers.decode().count("\r\n") == 7


@pytest.mark.parametrize(
    "address",
    ["https://example.org", "http://example.org/path?x=1", "https://example.org:8443/"],
)
def test_web_addresses_that_are_fine(address: str) -> None:
    assert is_web_address(address)
    validate(_settings(website=address))  # no error


@pytest.mark.parametrize(
    "address",
    [
        "javascript:alert(1)",
        "file:///C:/secrets.txt",
        "ftp://example.org",
        "example.org",
        "https://",
        "https://exa mple.org",
        "https://example.org/\r\nX: y",
        "https://example.org/" + "a" * 600,
    ],
)
def test_a_website_that_is_not_http_or_https_is_refused_with_a_reason(address: str) -> None:
    assert not is_web_address(address)
    with pytest.raises(StreamingError, match="web address"):
        validate(_settings(website=address))


def test_text_that_is_too_long_is_refused_and_a_line_break_is_not_an_error() -> None:
    with pytest.raises(StreamingError, match="show name"):
        validate(_settings(title="x" * 101))
    with pytest.raises(StreamingError, match="description"):
        validate(_settings(description="x" * 256))
    with pytest.raises(StreamingError, match="genre"):
        validate(_settings(genre="x" * 101))
    validate(_settings(title="Two\nlines", description="a\tb", genre="Talk"))  # sent as one line


def test_the_check_before_going_live_stops_on_a_bad_website() -> None:
    findings = preflight(_settings(website="javascript:alert(1)"), password="p")
    assert any(f.severity == "Stop" and "web address" in f.text for f in findings)


@pytest.mark.parametrize("host", ["radio.example\r\nX: y", "radio example", "a/b", ""])
def test_a_server_address_with_a_break_or_space_is_refused(host: str) -> None:
    with pytest.raises(StreamingError, match="server's address"):
        validate(StreamSettings(host=host))


@pytest.mark.parametrize("user", ["", "so:urce", "sou\nrce"])
def test_a_source_user_name_that_would_corrupt_the_login_is_refused(user: str) -> None:
    with pytest.raises(StreamingError, match="user name"):
        validate(_settings(user=user))
