"""Where LibreTranslate sends document text, and whether that needs asking.

C220, C221 and C222 (#4695): the LibreTranslate address used to be copied
verbatim from a shared ``.quilljob``, an explicitly chosen project profile, or
one discovered automatically in a folder's ``.quill/speech-project.json`` --
and text was then posted to whatever it named, ``file:`` and ``javascript:``
included, over plain HTTP to any host, with nobody asked. A file somebody
sent you could quietly make QUILL send your book to their server.

Two rules, both enforced here so every caller gets the same answer:

- **Transport** (:func:`check_libretranslate_url`): ``https`` to any host, or
  ``http`` only to this computer (``localhost``, ``127.0.0.0/8``, ``::1``).
  No other scheme, no user name or password in the address, no query or
  fragment, no control characters. A refused address never reaches the
  network. :func:`quill.core.ai.translation.translate_text` applies it before
  every request, which is the root of the fix: no loader can route around it.
- **Consent** (:func:`needs_consent`): an address on this computer never
  leaves it, so it needs no question. Any other address is a decision the
  person makes, with the host named, before the run starts -- however the
  address arrived. The UI half is ``quill/ui/translation_destination.py``.

Pure and wx-free.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit, urlunsplit

from quill.core.error_codes import CodedError

__all__ = [
    "DEFAULT_LIBRETRANSLATE_URL",
    "LibreTranslateDestinationError",
    "check_libretranslate_url",
    "destination_host",
    "is_on_this_computer",
    "needs_consent",
    "safe_or_default",
]

#: The address every speech request starts with: a LibreTranslate on this computer.
DEFAULT_LIBRETRANSLATE_URL = "http://localhost:5000"

_LOOPBACK_NAMES = frozenset({"localhost", "localhost."})


class LibreTranslateDestinationError(CodedError):
    """A LibreTranslate address QUILL will not send document text to."""

    code = "QUILL-AI-TRANSLATE-DESTINATION"


def check_libretranslate_url(url: str) -> str:
    """Return *url* normalised, or raise :class:`LibreTranslateDestinationError`.

    The normalised form has a lower-case scheme and host and no trailing
    slash, so two spellings of one server compare equal.
    """
    raw = str(url or "").strip()
    if not raw:
        raise LibreTranslateDestinationError("No LibreTranslate address is set.")
    if not raw.isascii() or any(ord(c) < 0x21 or ord(c) == 0x7F for c in raw):
        raise LibreTranslateDestinationError(
            "That LibreTranslate address has characters an address cannot contain."
        )
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError as exc:
        raise LibreTranslateDestinationError("That LibreTranslate address is not valid.") from exc
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if scheme not in {"http", "https"}:
        raise LibreTranslateDestinationError(
            "LibreTranslate addresses must start with https:// "
            "(or http:// for a server on this computer)."
        )
    if not host:
        raise LibreTranslateDestinationError("That LibreTranslate address has no server name.")
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise LibreTranslateDestinationError(
            "A LibreTranslate address may not carry a user name or password."
        )
    if parts.query or parts.fragment:
        raise LibreTranslateDestinationError(
            "A LibreTranslate address may not carry a query or fragment."
        )
    if scheme == "http" and not _is_loopback_host(host):
        raise LibreTranslateDestinationError(
            f"QUILL sends text to {host} only over https://. Plain http:// is "
            "allowed only for a LibreTranslate server on this computer."
        )
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    return urlunsplit((scheme, netloc, parts.path.rstrip("/"), "", ""))


def destination_host(url: str) -> str:
    """The host text would be sent to (lower case), or "" for an invalid address."""
    try:
        return urlsplit(check_libretranslate_url(url)).hostname or ""
    except LibreTranslateDestinationError:
        return ""


def is_on_this_computer(url: str) -> bool:
    """True when *url* is valid and names this computer."""
    host = destination_host(url)
    return bool(host) and _is_loopback_host(host)


def needs_consent(url: str) -> bool:
    """True unless *url* is a valid address on this computer.

    An invalid address also "needs consent" -- callers check transport first
    and refuse it outright, so this never turns a refusal into a question.
    """
    return not is_on_this_computer(url)


def safe_or_default(url: object) -> str:
    """*url* normalised when it passes the transport rule, else the default.

    For loaders of files somebody else may have written (project profiles):
    a hostile address is dropped rather than carried into a request.
    """
    try:
        return check_libretranslate_url(str(url or ""))
    except LibreTranslateDestinationError:
        return DEFAULT_LIBRETRANSLATE_URL


def _is_loopback_host(host: str) -> bool:
    name = host.strip("[]").lower()
    if name in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False
