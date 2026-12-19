"""Addresses on the connected site itself, and files read from it (#4695).

A WordPress site hands QUILL addresses in its own records -- a post's
``link``, a media item's ``source_url``, a captions track's ``src`` -- and any
of them can name somewhere else entirely: another host, plain HTTP, a
``file:`` share, ``javascript:``. Two rules, kept in one place so Check This
Page, Visual Review, the Library downloads, Copy to Site and Take a Snapshot
cannot drift apart:

* **A page QUILL visits** in its hidden browser (:func:`page_address_problem`)
  is on the connected site's own host, over HTTPS (or the local Practice
  Site). C224, C225.
* **A file QUILL reads** from the site (:func:`read_site_file`,
  :func:`save_site_file`) has the same origin as the site -- scheme, host and
  port -- before the request *and* after any redirect, and is never larger
  than the cap the caller names. A file saved to disk is written to a
  temporary name and moved into place only when complete, so a failed or
  refused download leaves whatever was there before. C223, C227.

The "same host" test treats ``www.example.com`` and ``example.com`` as one
site, because WordPress's home address and the address a person connects with
often differ by exactly that.

Wx-free and strict-typed. Nothing here opens a connection of its own: every
read goes through the site's existing opener (``api._opener``).
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import Request

from quill.core.url_guard import web_url
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.cdp import CdpError
from quill.core.wordpress.workbench_practice import is_practice_address

__all__ = [
    "PageAddressRefused",
    "SiteFileRefused",
    "SiteFileTooLarge",
    "file_address_problem",
    "page_address_problem",
    "read_site_file",
    "require_page_address",
    "same_site_host",
    "save_site_file",
]

_CHUNK = 1024 * 1024
_DEFAULT_PORTS = {"http": 80, "https": 443}


class PageAddressRefused(CdpError):
    """A page address QUILL will not open in its hidden browser; the message says why."""

    code = "QUILL-WP-AUDIT-ADDRESS-REFUSED"


class SiteFileRefused(WordPressApiError):
    """A file QUILL will not read from the site (wrong origin, too large); the message says why."""

    code = "QUILL-WORDPRESS-FILE-REFUSED"


class SiteFileTooLarge(SiteFileRefused):
    """A file on the site larger than the cap the caller named."""

    code = "QUILL-WORDPRESS-FILE-TOO-LARGE"


def _host(value: str) -> str:
    try:
        host = (urlsplit(value).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return host


def same_site_host(url: str, site_url: str) -> bool:
    """True when *url* is on *site_url*'s host, a leading ``www.`` aside."""
    a, b = _host(url), _host(site_url)
    if not a or not b:
        return False
    return a.removeprefix("www.") == b.removeprefix("www.")


def _secure(url: str) -> bool:
    """HTTPS with a host, or the local Practice Site."""
    return bool(web_url(url, https_only=True)) or is_practice_address(url)


def page_address_problem(url: str, site_url: str, site_name: str = "") -> str:
    """Why QUILL will not visit *url* for the site at *site_url*, or "" when it will."""
    where = site_name or _host(site_url) or "the connected site"
    if not _secure(url):
        return (
            f"QUILL only checks pages on {where} at an https:// address, and this page's "
            "address is not one, so it was not opened."
        )
    mine, theirs = _origin(site_url), _origin(url)
    if mine is None or theirs is None or theirs[1:] != mine[1:]:
        return f"That page is not on {where}, so QUILL did not open it."
    return ""


def require_page_address(url: str, site_url: str, site_name: str = "") -> str:
    """*url*, stripped, or :class:`PageAddressRefused` saying why not."""
    problem = page_address_problem(url, site_url, site_name)
    if problem:
        raise PageAddressRefused(problem)
    return url.strip()


def _origin(url: str) -> tuple[str, str, int] | None:
    try:
        parts = urlsplit(url.strip())
        scheme = parts.scheme.lower()
        port = parts.port or _DEFAULT_PORTS.get(scheme, 0)
    except ValueError:
        return None
    host = (parts.hostname or "").lower().rstrip(".")
    if not scheme or not host:
        return None
    return scheme, host.removeprefix("www."), port


def file_address_problem(url: str, site_url: str, site_name: str = "") -> str:
    """Why QUILL will not read the file at *url* from *site_url*, or "" when it will."""
    where = site_name or _host(site_url) or "the connected site"
    if not _secure(url):
        return f"{url or 'That address'} is not an https:// address, so QUILL did not read it."
    mine, theirs = _origin(site_url), _origin(url)
    if mine is None or theirs != mine:
        return f"{url} is not on {where}, so QUILL did not read it."
    return ""


def _final_url(response: Any, asked: str) -> str:
    """Where the reply really came from, after any redirect."""
    found = getattr(response, "url", "") or ""
    if not found:
        geturl = getattr(response, "geturl", None)
        found = geturl() if callable(geturl) else ""
    return str(found or asked)


def _declared_length(response: Any) -> int:
    headers = getattr(response, "headers", None)
    getter = getattr(headers, "get", None)
    raw = getter("Content-Length") if callable(getter) else None
    text = str(raw or "").strip()
    return int(text) if text.isdigit() else -1


def _too_large(url: str, limit: int) -> SiteFileTooLarge:
    megabytes = max(1, limit // (1024 * 1024))
    return SiteFileTooLarge(
        f"{url.rsplit('/', 1)[-1] or url} is larger than the {megabytes} MB QUILL reads from "
        "a site, so it was not read."
    )


def _site(api: WordPressApi, site_url: str) -> tuple[str, str]:
    """(the site's address, its name), *site_url* winning when given."""
    address = site_url or str(getattr(getattr(api, "address", None), "site_url", "") or "")
    return address, str(getattr(api, "site_name", "") or "")


def _open(api: WordPressApi, url: str, *, accept: str, timeout: float | None, site_url: str) -> Any:
    from quill.core.wordpress import api as wpapi

    address, name = _site(api, site_url)
    problem = file_address_problem(url, address, name)
    if problem:
        raise SiteFileRefused(problem)
    headers = {"User-Agent": "QUILL"}
    if accept:
        headers["Accept"] = accept
    request = Request(url.strip(), headers=headers, method="GET")
    wait = api.timeout if timeout is None else timeout
    return api._opener(request, timeout=wait, context=wpapi._context(url))  # noqa: SLF001


def _check_reply(api: WordPressApi, response: Any, url: str, limit: int, site_url: str) -> None:
    final = _final_url(response, url)
    if final != url.strip():
        address, name = _site(api, site_url)
        if file_address_problem(final, address, name):
            raise SiteFileRefused(
                f"{name or 'The site'} sent QUILL somewhere else for {url}, so nothing was read."
            )
    if _declared_length(response) > limit:
        raise _too_large(url, limit)


def read_site_file(
    api: WordPressApi,
    url: str,
    *,
    limit: int,
    accept: str = "",
    timeout: float | None = None,
    site_url: str = "",
) -> bytes:
    """The bytes of the file at *url* on the connected site, never more than *limit*.

    Raises :class:`SiteFileRefused` for an address or redirect off the site's
    origin and for a file over *limit*; the opener's own errors are not caught.
    *site_url* names the site when it is not ``api.address.site_url``.
    """
    with _open(api, url, accept=accept, timeout=timeout, site_url=site_url) as response:
        _check_reply(api, response, url, limit, site_url)
        data = response.read(limit + 1)
    if len(data) > limit:
        raise _too_large(url, limit)
    return bytes(data)


def save_site_file(
    api: WordPressApi,
    url: str,
    target: Path,
    *,
    limit: int,
    timeout: float | None = None,
    site_url: str = "",
) -> Path:
    """Stream the file at *url* on the connected site to *target*, never more than *limit*.

    Written to a temporary name beside *target* and moved into place only when
    whole, so a refused, oversized or broken download leaves *target* as it
    was. Refusals raise :class:`SiteFileRefused`; the opener's and the disk's
    own errors are not caught.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    written = 0
    try:
        with _open(api, url, accept="", timeout=timeout, site_url=site_url) as response:
            _check_reply(api, response, url, limit, site_url)
            with partial.open("wb") as out:
                while True:
                    chunk = response.read(min(_CHUNK, limit + 1 - written))
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > limit:
                        raise _too_large(url, limit)
                    out.write(chunk)
            expected = _declared_length(response)
            if written < expected:
                raise SiteFileRefused(
                    f"{target.name} arrived incomplete ({written} of {expected} bytes), "
                    "so try downloading it again."
                )
        os.replace(partial, target)
    except BaseException:
        with contextlib.suppress(OSError):
            partial.unlink()
        raise
    return target
