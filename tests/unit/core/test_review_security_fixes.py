"""Regression tests for the security fixes from the shared-components review (#2233)."""

from __future__ import annotations

import urllib.request
from pathlib import Path

import pytest

from quill.core.publishing import _is_local_host
from quill.core.safe_redirect import keep_credentials_here
from quill.core.watch_actions import free_target


@pytest.mark.parametrize(
    "host",
    [
        "10.evil.com",
        "127.0.0.1.evil.net",
        "192.168.example.org",
        "172.16.evil.io",
        "localhost.evil",
    ],
)
def test_public_names_that_look_private_are_not_local(host: str) -> None:
    assert not _is_local_host(host)


@pytest.mark.parametrize(
    "host",
    ["localhost", "app.localhost", "127.0.0.1", "10.1.2.3", "192.168.1.5", "172.20.0.9", "::1"],
)
def test_real_local_addresses_are_local(host: str) -> None:
    assert _is_local_host(host)


def test_credentials_are_not_replayed_on_a_redirect() -> None:
    request = urllib.request.Request(
        "https://site.example/wp-json/",
        headers={"Authorization": "Basic c2VjcmV0", "Accept": "application/json"},
    )
    keep_credentials_here(request)
    # Still sent to the host it was built for ...
    assert request.get_header("Authorization") == "Basic c2VjcmV0"
    assert request.unredirected_hdrs
    # ... but not copied into a redirected request.
    handler = urllib.request.HTTPRedirectHandler()
    redirected = handler.redirect_request(
        request, None, 302, "Found", {}, "http://evil.example/steal"
    )
    assert redirected is not None
    assert redirected.get_header("Authorization") is None
    assert redirected.get_header("Accept") == "application/json"


def test_free_target_never_names_an_existing_file(tmp_path: Path) -> None:
    (tmp_path / "scan.pdf").write_bytes(b"first")
    assert free_target(tmp_path / "other.pdf") == tmp_path / "other.pdf"
    second = free_target(tmp_path / "scan.pdf")
    assert second == tmp_path / "scan (2).pdf"
    second.write_bytes(b"second")
    assert free_target(tmp_path / "scan.pdf") == tmp_path / "scan (3).pdf"


@pytest.mark.parametrize(
    "key", ["..\\..\\Startup\\x", "../x", "C:evil", "a:stream", "", "..", "x" + chr(0) + "y"]
)
def test_sound_scheme_refuses_path_like_event_keys(key: str) -> None:
    from quill.core.sound_scheme import _is_plain_event_name

    assert not _is_plain_event_name(key)


def test_sound_scheme_accepts_ordinary_event_keys() -> None:
    from quill.core.sound_scheme import _is_plain_event_name

    assert _is_plain_event_name("Start")
    assert _is_plain_event_name("find-not-found")


@pytest.mark.parametrize(
    "host", ["10.evil.com", "127.evil.com", "192.168.evil.com", "172.20.evil.com"]
)
def test_assistant_ai_does_not_treat_lookalike_names_as_local(host: str) -> None:
    from quill.core.assistant_ai import _is_local_host as assistant_is_local

    assert not assistant_is_local(host)


@pytest.mark.parametrize(
    "host", ["localhost", "127.0.0.1", "10.1.2.3", "192.168.1.5", "172.20.0.9", "::1", "[::1]"]
)
def test_assistant_ai_still_treats_real_local_addresses_as_local(host: str) -> None:
    from quill.core.assistant_ai import _is_local_host as assistant_is_local

    assert assistant_is_local(host)


def test_ai_clients_send_their_keys_through_the_redirect_safe_urlopen() -> None:
    """Every AI client that carries a key uses safe_redirect (#2337, #2466)."""
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[3] / "quill" / "core"
    for rel in (
        "windows_dictation/openai_transcribe.py",
        "speech/cloud_transcribers.py",
        "ai/image_generation.py",
        "ai/gemini_tts.py",
        "ai/own_key_gemini.py",
        "assistant_ai.py",
    ):
        text = (root / rel).read_text(encoding="utf-8")
        assert "quill.core.safe_redirect" in text, rel
        assert "urllib.request.urlopen(" not in text, rel
    for rel in ("windows_dictation/openai_transcribe.py", "speech/cloud_transcribers.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert text.index("keep_credentials_here(") < text.index("with urlopen("), rel
    gateway = (root / "ai/gateway_client.py").read_text(encoding="utf-8")
    assert "keep_credentials_here(request)" in gateway
    assert "keep_credentials_here(request)" in (root / "ai/chatgpt_http.py").read_text(
        encoding="utf-8"
    )
