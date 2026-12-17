"""Copy Details for a failed download: the facts a support email needs.

podcastfix.md item 10. A listener wrote that Cast was "failing even though
I've downloaded it", and nobody could tell which failure he meant, what Cast
had said, or which server was involved. Every failed download in QUILL Cast
therefore offers **Copy Details**, which puts one short plain-text block on
the clipboard:

* the plain sentence Cast said (without the internal code in front of it);
* the podcast and the episode, by title;
* the **host name** only -- never the full address, which for a private feed
  can carry a token, and never a user name or password;
* when it happened, Cast's version and build, and the kind of error.

Nothing is sent anywhere; the listener pastes it where they choose. The block
is built here, wx-free, so a test can prove that a private feed's credentials
and query tokens never reach it. Every line still goes through the shared
redaction helpers (:mod:`quill.stability.redaction`) as a second fence: an
error sentence that quotes a whole address is cut down to its host before
those run.
"""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass
from datetime import UTC, datetime

__all__ = [
    "COPIED",
    "FailureFacts",
    "details_text",
    "error_kind",
    "host_of",
    "plain_sentence",
]

#: What Copy Details says once the clipboard holds the block.
COPIED = "Details copied"

#: The download queue's codes (download_queue.py), and what each kind means.
_KIND_BY_CODE: dict[str, str] = {
    "QUILL-PODCASTS-DOWNLOAD-DISK": "disk",
    "QUILL-PODCASTS-DOWNLOAD-REFUSED": "refused",
    "QUILL-PODCASTS-DOWNLOAD-FAILED": "network",
}

_KIND_WORDS: dict[str, str] = {
    "network": "network (the connection failed; trying again may work)",
    "refused": "refused (the server said no, or the address is not allowed)",
    "disk": "disk (this computer could not save the file)",
}

_CODE_PREFIX = re.compile(r"^\s*\[(QUILL-[A-Z0-9-]+)\]\s*")
_URL = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s\"'<>]+")


def host_of(url: str) -> str:
    """The host name of *url*, lower case, with no user name, password, port
    or path; ``""`` when there is none."""
    try:
        host = urllib.parse.urlsplit(str(url or "").strip()).hostname or ""
    except ValueError:
        return ""
    return host.lower()


def _hosts_only(text: str) -> str:
    """*text* with every address in it cut down to its host name."""

    def _host(match: re.Match[str]) -> str:
        return host_of(match.group(0)) or "[address]"

    return _URL.sub(_host, text)


def plain_sentence(message: str) -> str:
    """The sentence Cast said, without the ``[QUILL-...]`` code in front."""
    return _CODE_PREFIX.sub("", str(message or "")).strip()


def error_kind(message: str, kind: str = "") -> str:
    """The error kind: *kind* when the queue recorded one, else read from the
    code at the front of *message*, else ``network``."""
    if kind:
        return kind
    match = _CODE_PREFIX.match(str(message or ""))
    if match is not None:
        return _KIND_BY_CODE.get(match.group(1), "network")
    return "network"


def _when_text(when: str) -> str:
    try:
        moment = datetime.fromisoformat(str(when or "").strip())
    except ValueError:
        return "not recorded"
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    local = moment.astimezone()
    return f"{local.strftime('%d %b %Y, %H:%M:%S')} (UTC {moment.astimezone(UTC):%H:%M:%S})"


@dataclass(frozen=True, slots=True)
class FailureFacts:
    """Everything one failed download's details are made of."""

    #: What Cast said, as stored (a leading ``[QUILL-...]`` code is fine).
    message: str
    podcast: str = ""
    episode: str = ""
    #: The episode's address. Only its host name is ever copied.
    url: str = ""
    #: ISO-8601 time of the failure ("" when it is not known).
    when: str = ""
    #: The queue's own kind ("network", "disk", "refused"), when known.
    kind: str = ""
    #: Cast's version with its build, ``2.0.0+1``.
    version: str = ""


def details_text(facts: FailureFacts) -> str:
    """The block Copy Details puts on the clipboard, redacted."""
    from quill.stability.redaction import (
        redact_known_secrets,
        redact_text_for_bundle,
        redact_url_query_secrets,
        redact_url_userinfo,
        redact_user_name,
    )

    kind = error_kind(facts.message, facts.kind)
    code = _CODE_PREFIX.match(str(facts.message or ""))
    kind_line = _KIND_WORDS.get(kind, kind)
    if code is not None:
        kind_line = f"{kind_line}, code {code.group(1)}"
    sentence = plain_sentence(facts.message) or "The download failed."
    lines = [
        "QUILL Cast: a download that failed",
        f"What Cast said: {sentence}",
        f"Podcast: {facts.podcast or 'not known'}",
        f"Episode: {facts.episode or 'not known'}",
        f"Host: {host_of(facts.url) or 'not known'}",
        f"When: {_when_text(facts.when)}",
        f"Error kind: {kind_line}",
        f"QUILL Cast version: {facts.version or 'not known'}",
    ]
    text = "\n".join(_hosts_only(line) for line in lines)
    # A second fence, in case a sentence or a title carries something
    # secret-shaped that is not an address.
    text = redact_url_userinfo(redact_url_query_secrets(text))
    text = redact_known_secrets(text)
    return redact_user_name(redact_text_for_bundle(text))
