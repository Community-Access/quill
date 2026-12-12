"""Redaction gaps closed in 2026-12 (review #2365 and #2497, family #3848).

Three things a report or ``quill.log`` used to carry whole: a short secret in
a URL query value, the home folder's name written outside a path when that
name has a space, and -- not a leak but a crash -- a bundle built while
another thread remembered a secret.
"""

from __future__ import annotations

import logging
import sys
import threading

import pytest

from quill.stability import redaction
from quill.stability.logging_config import RedactingFormatter
from quill.stability.redaction import (
    redact_command_arg,
    redact_source_tokens,
    redact_text_for_bundle,
    redact_url_query_secrets,
)


@pytest.mark.parametrize(
    ("text", "gone"),
    [
        ("GET https://example.test/feed?key=abc123 failed", "abc123"),
        ("callback https://example.test/cb?state=1&code=xyz789 ok", "xyz789"),
        ("https://example.test/blob?sv=2024&sig=Zm9vYmFy", "Zm9vYmFy"),
        ("https://example.test/blob?sas=shortvalue#top", "shortvalue"),
        ("https://example.test/a?apikey=k1k2k3", "k1k2k3"),
    ],
)
def test_a_short_query_secret_is_cut_everywhere(text: str, gone: str) -> None:
    for redacted in (
        redact_url_query_secrets(text),
        redact_command_arg(text),
        redact_text_for_bundle(text),
        redact_source_tokens(text),
    ):
        assert gone not in redacted


def test_the_query_field_name_and_the_rest_of_the_url_stay() -> None:
    redacted = redact_url_query_secrets("https://example.test/a?page=2&code=xyz789&sort=new#top")
    assert redacted == "https://example.test/a?page=2&code=[REDACTED]&sort=new#top"


@pytest.mark.parametrize(
    "text",
    [
        "the error code=5 came back",  # not a query value: no ? or & before it
        "https://example.test/a?page=2&sort=new",
        "press the key = Enter",
    ],
)
def test_ordinary_text_is_left_alone(text: str) -> None:
    assert redact_url_query_secrets(text) == text


def test_the_log_file_line_loses_a_query_secret() -> None:
    record = logging.LogRecord(
        "quill.test",
        logging.WARNING,
        __file__,
        1,
        "fetch failed: %s",
        ("https://example.test/feed?code=xyz789",),
        None,
    )
    line = RedactingFormatter("%(message)s").format(record)
    assert "xyz789" not in line
    assert "example.test/feed" in line


def test_a_spaced_home_folder_name_is_cut_outside_a_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(redaction.os.path, "expanduser", lambda _p: r"C:\Users\Pat Example")
    monkeypatch.setenv("USERNAME", "pexam")
    redacted = redact_text_for_bundle(
        "Profile of Pat Example loaded from D:\\OneDrive - Pat Example\\notes.txt\n"
    )
    assert "Pat Example" not in redacted
    assert "Example" not in redacted
    assert "<user>" in redacted


def test_a_one_word_home_folder_name_is_not_treated_as_a_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(redaction.os.path, "expanduser", lambda _p: r"C:\Users\admin")
    monkeypatch.setenv("USERNAME", "someone-else")
    assert redaction.home_folder_name() == ""
    assert "admin rights" in redact_text_for_bundle("needs admin rights\n")


def test_remembering_a_secret_mid_bundle_does_not_break_the_bundle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Before the fix: ``RuntimeError: Set changed size during iteration``."""
    monkeypatch.setattr(
        redaction, "_KNOWN_SECRETS", {f"known-value-number-{n}" for n in range(500)}
    )
    old_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    stop = threading.Event()

    def remember_forever() -> None:
        count = 0
        while not stop.is_set():
            redaction.remember_secret(f"remembered-later-{count % 50}")
            if count % 50 == 49:
                for n in range(50):
                    redaction._KNOWN_SECRETS.discard(f"remembered-later-{n}")
            count += 1

    adder = threading.Thread(target=remember_forever, daemon=True)
    adder.start()
    try:
        for _ in range(300):
            assert redact_text_for_bundle("an ordinary line") == "an ordinary line"
    finally:
        stop.set()
        adder.join(timeout=5)
        sys.setswitchinterval(old_interval)
