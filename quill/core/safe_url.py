"""Open an address from untrusted data without handing it to the shell.

``webbrowser.open`` on Windows falls back to ``os.startfile`` for anything it
cannot parse as a web address, so a feed-supplied ``file://host/share/x.exe``,
``C:\\Windows\\System32\\cmd.exe`` or a custom protocol handler would be
launched. One gate, shared by every site that opens a URL that came from a
podcast feed, a station directory or similar third-party data.
"""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlsplit

SAFE_SCHEMES: frozenset[str] = frozenset({"http", "https", "mailto"})

#: What a listener hears and reads when an address is refused.
REFUSED_MESSAGE = "That address is not a web address, so it was not opened."


def is_safe_external_url(url: str) -> bool:
    """True only for an http, https or mailto address (after parsing)."""
    if not isinstance(url, str):
        return False
    text = url.strip()
    if not text or any(ch in text for ch in "\r\n\t\x00"):
        return False
    try:
        parts = urlsplit(text)
    except ValueError:
        return False
    scheme = parts.scheme.lower()
    if scheme not in SAFE_SCHEMES:
        return False
    return not (scheme in ("http", "https") and not parts.netloc)


def open_external_url(url: str, *, opener: Callable[[str], object] | None = None) -> bool:
    """Open *url* in the default browser if it is a safe address.

    Returns False, without calling the opener, for anything else.
    """
    if not is_safe_external_url(url):
        return False
    if opener is None:
        import webbrowser

        opener = webbrowser.open
    return bool(opener(url.strip()))


def open_with_notice(url: str, announce: Callable[[str], object]) -> bool:
    """:func:`open_external_url`, saying so when the address is refused.

    The refusal is the one thing the screen reader cannot already tell the
    listener, so it is announced; success is left to the caller to announce.
    """
    if url and not is_safe_external_url(url):
        announce(REFUSED_MESSAGE)
        return False
    return bool(url) and open_external_url(url)
