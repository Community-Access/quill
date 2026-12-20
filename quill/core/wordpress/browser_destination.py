"""What the WordPress and Forms commands may hand to the default browser (#4695 C204).

Every host's ``open_in_browser`` is reached with addresses that came from a
site: a post's ``link``, a plugin event's ``url``, a comment's address. On
Windows ``webbrowser.open`` falls back to ``os.startfile`` for anything it
cannot treat as a web address, so ``file://server/share/x.exe``, a custom
protocol handler or a ``javascript:`` address would be launched. Only three
kinds of destination are opened:

* a plain web address (``http``/``https``, with a host, no user name or
  password, no control characters) -- :func:`quill.core.url_guard.web_url`;
* a ``mailto:`` address (Help and Learning's "write to us" rows);
* a ``file:`` address of an ``.html`` page that is one of QUILL's own bundled
  guide pages: an existing file directly inside one of the *guide_folders*
  the host names. A share (``file://server/...``) is never one.

Anything else is refused, and the host says so (:data:`REFUSED`).

Wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.parse import unquote, urlsplit

from quill.core.safe_url import is_safe_external_url
from quill.core.url_guard import web_url

__all__ = ["REFUSED", "browser_destination", "open_destination"]

#: What a person hears and reads when an address is refused.
REFUSED = (
    "QUILL did not open that address in your browser. Only web pages, email addresses and "
    "QUILL's own guide open from here."
)

_PAGE_SUFFIXES = frozenset({".html", ".htm"})


def _guide_page(text: str, guide_folders: Iterable[Path]) -> bool:
    try:
        parts = urlsplit(text)
    except ValueError:
        return False
    if parts.netloc not in ("", "localhost") or parts.query or parts.fragment:
        return False
    raw = unquote(parts.path)
    if any(ch in raw for ch in "\x00\r\n\t"):
        return False
    # file:///C:/x -> "/C:/x"; a UNC share would have had a netloc.
    if len(raw) > 3 and raw[0] == "/" and raw[2] == ":":
        raw = raw[1:]
    if raw.startswith(("//", "\\\\")):
        return False
    page = Path(raw)
    if not page.is_absolute() or page.suffix.lower() not in _PAGE_SUFFIXES:
        return False
    try:
        resolved = page.resolve(strict=True)
    except (OSError, RuntimeError):
        return False
    if not resolved.is_file():
        return False
    for folder in guide_folders:
        try:
            if resolved.parent == folder.resolve(strict=True):
                return True
        except (OSError, RuntimeError):
            continue
    return False


def browser_destination(url: object, *, guide_folders: Iterable[Path] = ()) -> str:
    """*url*, stripped, when it may be opened in the browser; else ``""``."""
    if not isinstance(url, str):
        return ""
    text = url.strip()
    if not text:
        return ""
    if web_url(text):
        return text
    scheme = text.split(":", 1)[0].lower() if ":" in text else ""
    if scheme == "mailto" and is_safe_external_url(text):
        return text
    if scheme == "file" and _guide_page(text, guide_folders):
        return text
    return ""


def open_destination(
    url: str,
    announce: Callable[[str], object],
    *,
    opener: Callable[[str], object] | None = None,
    guide_folders: Iterable[Path] = (),
) -> bool:
    """Open *url* when :func:`browser_destination` allows it; otherwise say so.

    The refusal is announced because nothing else would tell the person; an
    address that opens is left to the browser, which the screen reader follows.
    """
    allowed = browser_destination(url, guide_folders=guide_folders)
    if not allowed:
        announce(REFUSED)
        return False
    if opener is None:
        import webbrowser

        opener = webbrowser.open
    opener(allowed)
    return True
