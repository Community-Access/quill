"""Copy Details for a failed download (podcastfix.md item 10): the text itself.

The block goes into an email a listener writes to support, so the test that
matters most is the one about what it must never contain: a private feed's
user name, password or query token.
"""

from __future__ import annotations

from quill.core.podcasts.failure_details import (
    COPIED,
    FailureFacts,
    details_text,
    error_kind,
    host_of,
    plain_sentence,
)

_PRIVATE = "https://member:hunter2secret@Media.Example.com:8443/ep/42.mp3?token=abcdef123456&x=1"


def _facts(**overrides: str) -> FailureFacts:
    base = {
        "message": (
            "[QUILL-PODCASTS-DOWNLOAD-REFUSED] This episode is no longer on the "
            "publisher's server (HTTP 404)."
        ),
        "podcast": "iACast",
        "episode": "Episode 210",
        "url": _PRIVATE,
        "when": "2026-12-14T19:03:05+00:00",
        "kind": "refused",
        "version": "2.0.0+1",
    }
    base.update(overrides)
    return FailureFacts(**base)


def test_the_block_names_every_fact_a_support_email_needs() -> None:
    text = details_text(_facts())
    assert text.splitlines()[0] == "QUILL Cast: a download that failed"
    assert "What Cast said: This episode is no longer on the publisher's server (HTTP 404)." in text
    assert "Podcast: iACast" in text
    assert "Episode: Episode 210" in text
    assert "Host: media.example.com" in text
    assert "When: " in text and "UTC 19:03:05" in text
    assert "Error kind: refused" in text
    assert "QUILL-PODCASTS-DOWNLOAD-REFUSED" in text  # the code, once, on the kind line
    assert "QUILL Cast version: 2.0.0+1" in text


def test_a_private_feeds_credentials_and_tokens_never_appear() -> None:
    text = details_text(_facts())
    for secret in ("member", "hunter2secret", "abcdef123456", "token=", "/ep/42.mp3", "8443"):
        assert secret not in text, secret


def test_an_address_quoted_inside_the_sentence_is_cut_to_its_host() -> None:
    sentence = (
        "[QUILL-PODCASTS-DOWNLOAD-FAILED] The download connection dropped: "
        "could not reach https://user:pw1234567@cdn.example.net/a.mp3?sig=zzzzzz9999 now"
    )
    text = details_text(_facts(message=sentence, kind=""))
    assert "cdn.example.net" in text
    for secret in ("user:", "pw1234567", "zzzzzz9999", "/a.mp3"):
        assert secret not in text, secret
    assert "Error kind: network" in text


def test_the_kind_comes_from_the_code_when_the_queue_did_not_record_one() -> None:
    assert error_kind("[QUILL-PODCASTS-DOWNLOAD-DISK] Disk full.") == "disk"
    assert error_kind("[QUILL-PODCASTS-DOWNLOAD-REFUSED] No.") == "refused"
    assert error_kind("The download stopped unexpectedly: boom") == "network"
    assert error_kind("[QUILL-PODCASTS-DOWNLOAD-DISK] x", "refused") == "refused"


def test_helpers() -> None:
    assert plain_sentence("[QUILL-X-Y] Hello.") == "Hello."
    assert plain_sentence("Hello.") == "Hello."
    assert host_of(_PRIVATE) == "media.example.com"
    assert host_of("not an address") == ""
    assert COPIED == "Details copied"


def test_missing_facts_say_not_known_rather_than_vanish() -> None:
    text = details_text(FailureFacts(message=""))
    assert "What Cast said: The download failed." in text
    assert "Podcast: not known" in text
    assert "Host: not known" in text
    assert "When: not recorded" in text
    assert "QUILL Cast version: not known" in text
