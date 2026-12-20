"""C220-C222 (#4695): where LibreTranslate may send document text."""

from __future__ import annotations

import pytest

from quill.core.ai import translation
from quill.core.ai.libretranslate_destination import (
    DEFAULT_LIBRETRANSLATE_URL,
    LibreTranslateDestinationError,
    check_libretranslate_url,
    needs_consent,
    safe_or_default,
)
from quill.core.assistant_ai import AssistantConnectionSettings

HOSTILE = [
    "file:///C:/Users/me/secrets.txt",
    "javascript:alert(1)",
    "data:text/plain,hello",
    "ftp://lt.example.org",
    "smb://server/share",
    "http://evil.example.com:5000",  # plain http off this computer
    "http://localhost.evil.example.com",  # looks local, is not
    "http://192.168.1.10:5000",  # LAN over plain http: cleartext on the wire
    "https://user:pass@lt.example.org",
    "https://lt.example.org/?redirect=evil",
    "https://lt.example.org/#frag",
    "\uff48ttps://lt.example.org",  # full-width h: a non-Latin scheme
    "h\u0442tps://lt.example.org",  # Cyrillic te
    "https://lt.exa\u0000mple.org",
    "https://lt.example.org:99999",
    "https://",
    "",
    "   ",
]


@pytest.mark.parametrize("url", HOSTILE)
def test_hostile_addresses_are_refused(url: str) -> None:
    with pytest.raises(LibreTranslateDestinationError):
        check_libretranslate_url(url)


@pytest.mark.parametrize(
    ("url", "normal"),
    [
        ("http://localhost:5000", "http://localhost:5000"),
        ("HTTP://LocalHost:5000/", "http://localhost:5000"),  # case-folded scheme and host
        ("http://127.0.0.1:5000", "http://127.0.0.1:5000"),
        ("http://[::1]:5000", "http://[::1]:5000"),
        ("https://lt.example.org/", "https://lt.example.org"),
        ("HTTPS://LT.Example.ORG/api", "https://lt.example.org/api"),
    ],
)
def test_allowed_addresses_are_normalised(url: str, normal: str) -> None:
    assert check_libretranslate_url(url) == normal


def test_only_this_computer_goes_unasked() -> None:
    assert not needs_consent(DEFAULT_LIBRETRANSLATE_URL)
    assert not needs_consent("http://127.0.0.2:5000")
    assert needs_consent("https://lt.example.org")
    assert needs_consent("https://localhost.evil.example.com")
    assert needs_consent("file:///x")  # invalid: never silently allowed


def test_safe_or_default_drops_a_hostile_address() -> None:
    assert safe_or_default("javascript:alert(1)") == DEFAULT_LIBRETRANSLATE_URL
    assert safe_or_default(None) == DEFAULT_LIBRETRANSLATE_URL
    assert safe_or_default("https://lt.example.org/") == "https://lt.example.org"


@pytest.mark.parametrize("url", ["file:///C:/x", "http://evil.example.com", "javascript:x"])
def test_translate_text_never_opens_a_refused_address(monkeypatch, url: str) -> None:
    """The root of the fix: no loader can route around the transport rule."""
    opened: list[str] = []
    monkeypatch.setattr(translation, "urlopen", lambda req, **_kw: opened.append(req.full_url))
    with pytest.raises(translation.TranslationError):
        translation.translate_text(
            "private words",
            "fr",
            AssistantConnectionSettings(),
            provider="libretranslate",
            libretranslate_url=url,
        )
    assert opened == []
