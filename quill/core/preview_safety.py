"""What a rendered preview may link to, load and run (#4695 C208, C212).

The editor's browser preview, the in-app side preview and the AI message viewer
all render through :mod:`quill.core.browser_preview`. A document or an AI reply
is text somebody else may have written, so the rendered page must not become a
way to run script or reach places the reader did not choose:

* **Markdown links** keep their text but become links only for ``http``,
  ``https`` and ``mailto`` addresses, a ``#fragment`` or a relative path.
  ``javascript:``, ``vbscript:``, ``data:``, ``file:`` and a protocol-relative
  ``//host`` (which on a ``file:`` page is a Windows network share) are said as
  plain text instead.
* **Markdown images** load only from a relative path, ``http``/``https`` or a
  ``data:image`` picture (not SVG, which can carry script). Inside
  :func:`offline_images` -- the AI message viewer -- remote pictures are not
  loaded at all: a reply cannot make the viewer contact a server on its own.
  A refused picture is replaced by its alternative text.
* **An opened HTML document** has script, frames, plug-ins, ``<base>`` and
  refresh tags removed, ``on*`` handlers dropped wherever they hide in a tag,
  and script-like addresses (``javascript:``, ``vbscript:``, ``data:`` other than
  a picture) neutralised even when spelled with entities or whitespace. That
  scrub is a second line: :func:`csp_meta` is the first, for a page opened in a
  browser, allowing only QUILL's own nonce-stamped scripts.

wx-free and strict-typed.
"""

from __future__ import annotations

import html
import re
import secrets
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

__all__ = [
    "csp_meta",
    "image_html",
    "link_html",
    "new_nonce",
    "offline_images",
    "safe_image_src",
    "safe_link_href",
    "sanitize_html",
]

_LINK_SCHEMES = frozenset({"http", "https", "mailto"})
_IMAGE_SCHEMES = frozenset({"http", "https"})
_DATA_IMAGE = re.compile(r"data:image/(?:png|gif|jpe?g|webp|bmp);", re.IGNORECASE)
_SCHEME = re.compile(r"([a-z][a-z0-9+.\-]*):", re.IGNORECASE)
#: Characters a browser ignores inside a scheme (``java\tscript:``) or before it.
_IGNORED = re.compile(r"[\x00-\x20\x7f]+")

_REMOTE_IMAGES: ContextVar[bool] = ContextVar("quill_preview_remote_images", default=True)


@contextmanager
def offline_images() -> Iterator[None]:
    """Render with remote pictures refused (the AI message viewer)."""
    token = _REMOTE_IMAGES.set(False)
    try:
        yield
    finally:
        _REMOTE_IMAGES.reset(token)


def _scheme_and_rest(address: str) -> tuple[str, str]:
    """The lower-cased scheme of *address* ('' for a relative one) and the address as read."""
    plain = _IGNORED.sub("", html.unescape(address))
    found = _SCHEME.match(plain)
    return (found.group(1).lower() if found else ""), plain


def _relative_ok(plain: str) -> bool:
    # "//host/x" and "\\host\x" reach another machine; "C:..." was caught as a scheme.
    return not (plain.startswith("//") or plain.startswith("\\") or plain.startswith("/\\"))


def safe_link_href(address: str) -> str | None:
    """*address* when a preview may link to it, else None."""
    scheme, plain = _scheme_and_rest(address)
    if scheme:
        return address if scheme in _LINK_SCHEMES else None
    return address if _relative_ok(plain) else None


def safe_image_src(address: str) -> str | None:
    """*address* when a preview may load it as a picture, else None."""
    scheme, plain = _scheme_and_rest(address)
    if not scheme:
        return address if _relative_ok(plain) else None
    if scheme == "data":
        return address if _DATA_IMAGE.match(plain) else None
    if scheme in _IMAGE_SCHEMES:
        return address if _REMOTE_IMAGES.get() else None
    return None


def image_html(src: str, alt: str, stash: Callable[[str], str]) -> str:
    """``<img>`` for a Markdown picture, or its alternative text when it may not load."""
    if safe_image_src(src) is None:
        return stash(alt)
    return f'<img src="{stash(src)}" alt="{stash(alt)}">'


def link_html(href: str, text: str, stash: Callable[[str], str]) -> str:
    """``<a>`` for a Markdown link, or just its text when it may not be followed."""
    if safe_link_href(href) is None:
        return text
    return f'<a href="{stash(href)}">{text}</a>'


# --- opened HTML documents ---------------------------------------------------

_DROP_BLOCKS = re.compile(
    r"<(script|iframe|frameset|object|applet|noscript|template)\b[^>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_DROP_TAGS = re.compile(
    r"</?(?:script|iframe|frame|frameset|object|embed|applet|base|noscript|template)\b[^>]*>",
    re.IGNORECASE,
)
_REFRESH_META = re.compile(r"<meta\b[^>]*http-equiv[^>]*>", re.IGNORECASE)
_TAG = re.compile(r"<[a-zA-Z][^\s/>]*(?:\"[^\"]*\"|'[^']*'|[^'\">])*>")
_ATTR = re.compile(
    r"""(?<=[\s/"'])(?P<name>[^\s/>"'=]+)(?:\s*=\s*(?P<value>"[^"]*"|'[^']*'|[^\s>]+))?"""
)
_URL_ATTRS = frozenset({
    "href",
    "src",
    "action",
    "formaction",
    "xlink:href",
    "data",
    "poster",
    "background",
    "lowsrc",
    "dynsrc",
    "cite",
    "codebase",
})


def _unsafe_url(value: str) -> bool:
    scheme, plain = _scheme_and_rest(value.strip("\"'"))
    if scheme in ("javascript", "vbscript", "livescript", "mocha"):
        return True
    return scheme == "data" and not _DATA_IMAGE.match(plain)


def _scrub_attr(match: re.Match[str]) -> str:
    name = match.group("name").lower()
    value = match.group("value")
    if name.startswith("on") or name in ("srcdoc", "formaction"):
        return ""
    if value is not None and name in _URL_ATTRS and _unsafe_url(value):
        return f'{match.group("name")}="#"'
    return match.group(0)


def _scrub_tag(match: re.Match[str]) -> str:
    tag = match.group(0)
    name_end = re.match(r"<[^\s/>]+", tag)
    head = name_end.group(0) if name_end else "<"
    return head + _ATTR.sub(_scrub_attr, tag[len(head) :])


def sanitize_html(text: str) -> str:
    """*text* without script, frames, plug-ins, ``<base>``, refresh, handlers or script URLs."""
    text = _DROP_BLOCKS.sub("", text)
    text = _DROP_TAGS.sub("", text)
    text = _REFRESH_META.sub("", text)
    return _TAG.sub(_scrub_tag, text)


# --- the page's own policy -----------------------------------------------------


def new_nonce() -> str:
    """A fresh value stamped on QUILL's own scripts for one rendered page."""
    return secrets.token_urlsafe(16)


def csp_meta(nonce: str) -> str:
    """A Content-Security-Policy that runs only scripts carrying *nonce*."""
    policy = (
        "default-src 'none'; "
        f"script-src 'nonce-{nonce}'; "
        "style-src 'unsafe-inline' file: https:; "
        "img-src file: data: http: https:; "
        "media-src file: data: http: https:; "
        "font-src file: data: https:; "
        "object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'"
    )
    return f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
