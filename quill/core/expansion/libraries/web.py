"""A library at a web address: the one network call in Inkwell's libraries (IW-LIB-4).

The rules, each enforced here or by the caller and each tested:

* **https only.** A plain ``http`` address is refused when it is typed, and a
  redirect may never leave https (:func:`quill.core.safe_redirect.no_downgrade_urlopen`).
* **Nothing before consent.** The address is only ever fetched after the
  person answered "Inkwell will check this address once a day" with yes; the
  service refuses to subscribe without that answer, so no code path reaches
  :func:`fetch_bytes` first.
* **At most once a day**, and when asked (:func:`due`).
* **Nothing about the person is sent.** One plain GET: no query string is
  added, no cookies, and a generic User-Agent with no version or system.
* **Bounded.** A reply larger than a library can be is refused.
* **Signed when it says so.** A library listed on the QUILL community page is
  checked against the same Ed25519 keys and code as the update feeds
  (:func:`quill.core.updater.feed.verify_feed_bytes`); an unsigned community
  library is refused rather than used.

The call has its entry in ``quill/tools/network_egress_entries.py``.

wx-free and strict-typed. Every caller can pass its own ``get`` (tests always do).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from quill.core.expansion.libraries.content import MAX_LIBRARY_BYTES
from quill.core.expansion.libraries.manifest import LibraryRefusedError

__all__ = [
    "CHECK_EVERY",
    "USER_AGENT",
    "Getter",
    "consent_sentence",
    "due",
    "fetch_bytes",
    "fetch_signed",
    "validate_address",
]

#: A web library is checked at most this often, unless asked.
CHECK_EVERY = timedelta(days=1)
USER_AGENT = "QuillInkwell-Library/1"

#: ``get(url) -> bytes``: the one shape every fetch takes, so tests pass their own.
Getter = Callable[[str], bytes]


def validate_address(url: str) -> str:
    """*url*, trimmed, when it is an https address with a host; refused otherwise."""
    text = str(url or "").strip()
    parts = urlsplit(text)
    if parts.scheme.lower() != "https":
        raise LibraryRefusedError(
            "A library's web address must start with https, so nothing on the way can change it."
        )
    if not parts.hostname:
        raise LibraryRefusedError("That web address has no site name in it.")
    if parts.username or parts.password:
        raise LibraryRefusedError("A library's web address may not carry a password.")
    return text


def consent_sentence(url: str) -> str:
    """What is asked before the first request: the PRD's sentence, with the site."""
    host = urlsplit(url).hostname or url
    return (
        f"Quill Inkwell will check this address once a day, and whenever you ask, "
        f"for a newer version of the library: {url}\n\n"
        f"Each check is one request to {host}. Nothing about you or what you type "
        "is sent. Subscribe?"
    )


def due(last_checked: str, now: datetime | None = None) -> bool:
    """Whether a scheduled check may run: never checked, or not in the last day."""
    if not last_checked:
        return True
    try:
        then = datetime.fromisoformat(last_checked)
    except ValueError:
        return True
    if then.tzinfo is None:
        then = then.replace(tzinfo=UTC)
    moment = now or datetime.now(UTC)
    # A clock that went backwards is not a reason to check again and again.
    return moment - then >= CHECK_EVERY or then > moment + CHECK_EVERY


def fetch_bytes(url: str, timeout: float = 20.0) -> bytes:
    """One plain HTTPS GET of a library, bounded; ``LibraryRefusedError`` says why not."""
    import urllib.error
    from urllib.request import Request

    from quill.core.net_read import ReplyTooLarge, read_capped
    from quill.core.safe_redirect import no_downgrade_urlopen

    address = validate_address(url)
    request = Request(address, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with no_downgrade_urlopen(request, timeout=timeout) as response:
            return read_capped(response, MAX_LIBRARY_BYTES)
    except ReplyTooLarge as error:
        raise LibraryRefusedError("That library is larger than a library can be.") from error
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise LibraryRefusedError("There is no library at that address.") from error
        raise LibraryRefusedError(
            f"The site answered {error.code}, so it was not checked."
        ) from error
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise LibraryRefusedError(
            "The address could not be reached. Inkwell will try again tomorrow."
        ) from error


def fetch_signed(url: str, get: Getter = fetch_bytes) -> bytes:
    """A community library and its ``.sig``, verified with the update feeds' keys."""
    from quill.core.updater.feed import verify_feed_bytes

    data = get(url)
    signature = get(url + ".sig")
    if not verify_feed_bytes(data, signature.decode("ascii", "replace")):
        raise LibraryRefusedError(
            "That library was not signed by QUILL, so it was not used. It may have "
            "been changed on the way."
        )
    return data
