"""Every page of a GitHub list, stoppable, with the count said once at the end (GX11).

GitHub sends a list a page at a time (at most 100 rows) and names the next
page in the ``Link`` header, as a cursor (``after=``) for the organization
alert lists and as a page number elsewhere. :func:`read_every_page` follows
that link until there is none, so a count over the list is a count over all
of it, never over its first hundred.

* **Stoppable.** :class:`Paging` carries a ``should_cancel`` the caller's
  Cancel button sets; it is asked before every page, and a stop raises
  :class:`PagingStopped` with how far it got. A part of a count is never
  handed back as if it were the whole.
* **Quiet until the end.** ``progress`` is for a visual gauge only. The
  number of rows and pages is in :class:`Paging` afterwards, for the one
  sentence the caller says when it is done.
* **Only the account's own host.** A ``next`` link is followed only on the
  REST root of the host the token belongs to (``https://api.github.com``, or
  ``https://HOST/api/v3`` for a GitHub Enterprise Server), so the token never
  goes elsewhere and an Enterprise list is not cut off after its first page.
* **Never endless, never silently short.** A ``next`` link to a page already
  read, or a read past :data:`MAX_PAGES`, ends the read with
  :attr:`Paging.partial` saying why, and a ``next`` link that cannot be
  followed (another host, plain HTTP) does the same: the caller says the count
  is partial instead of passing it off as the whole list.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from quill.core.error_codes import CodedError
from quill.core.github.hosts import DOTCOM, rest_root

__all__ = ["MAX_PAGES", "Paging", "PagingStopped", "next_page", "read_every_page"]

#: The most pages one read follows (100 rows each: 100,000 rows).
MAX_PAGES = 1000
_NEXT = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?')


def _never() -> bool:
    return False


def _ignore(_rows: int) -> None:
    return None


@dataclass
class Paging:
    """How a long read is stopped and how far it got."""

    should_cancel: Callable[[], bool] = field(default=_never)
    progress: Callable[[int], None] = field(default=_ignore)  # rows so far; a gauge, not speech
    pages: int = 0
    rows: int = 0
    #: Empty when every page was read; otherwise one sentence saying why the read stopped short.
    partial: str = ""


class PagingStopped(CodedError):
    """The person stopped a long read; ``rows`` and ``pages`` say how far it got."""

    code = "QUILL-GITHUB-PAGING-STOPPED"

    def __init__(self, rows: int, pages: int) -> None:
        super().__init__(f"Stopped after {rows} {'row' if rows == 1 else 'rows'}.")
        self.rows = rows
        self.pages = pages


def _next_link(link: str) -> str | None:
    for part in (link or "").split(","):
        found = _NEXT.search(part)
        if found is not None:
            return found.group(1)
    return None


def _follow(url: str, host: str) -> tuple[str, dict[str, str]] | None:
    """*url* as ``(path, query)`` under *host*'s REST root, or None when it is not."""
    root = urlsplit(rest_root(host))
    try:
        target = urlsplit(url)
        port = target.port
    except ValueError:
        return None
    if (
        target.scheme != "https"
        or (target.hostname or "") != root.hostname
        or port not in (None, 443)
        or target.username is not None
        or target.password is not None
        or target.fragment
    ):
        return None
    prefix = root.path  # "" on GitHub.com, "/api/v3" on an Enterprise Server
    path = target.path
    if prefix:
        if not path.startswith(prefix + "/"):
            return None
        path = path[len(prefix) :]
    if not path.startswith("/") or "//" in path or "\\" in path or "/../" in path + "/":
        return None
    return path, dict(parse_qsl(target.query))


def next_page(link: str, host: str = DOTCOM) -> tuple[str, dict[str, str]] | None:
    """The ``rel="next"`` page as ``(path, query)``, or None when there is none.

    Only a link under *host*'s REST root is followed (``https://api.github.com``
    by default; ``https://HOST/api/v3`` for an Enterprise Server), and the path
    comes back relative to that root, as the transport wants it.
    """
    url = _next_link(link)
    return None if url is None else _follow(url, host)


def _api_host(api: Any) -> str:
    """The host *api* sends to: its ``host`` if it says, else GitHub.com."""
    host = getattr(api, "host", None)
    return host if isinstance(host, str) and host else DOTCOM


def _header(response: Any, name: str) -> str:
    getter = getattr(response, "header", None)
    if callable(getter):
        return str(getter(name) or "")
    return ""


def read_every_page(
    api: Any, path: str, query: Mapping[str, str], paging: Paging | None = None
) -> list[Any]:
    """Every row of the list at *path*, following GitHub's ``next`` links.

    GitHub's refusal (``GitHubRestError``) is raised as it came; a stop
    raises :class:`PagingStopped`. A read that had to end early (a ``next``
    link QUILL will not follow, a page already read, or :data:`MAX_PAGES`)
    returns what it has and sets :attr:`Paging.partial`.
    """
    state = paging if paging is not None else Paging()
    host = _api_host(api)
    rows: list[Any] = []
    where, asked = path, dict(query)
    seen: set[tuple[str, tuple[tuple[str, str], ...]]] = set()
    read_here = 0
    while True:
        if state.should_cancel():
            raise PagingStopped(state.rows, state.pages)
        response = api.rest("GET", where, query=asked)
        data = getattr(response, "data", None)
        page = data if isinstance(data, list) else []
        rows.extend(page)
        state.pages += 1
        state.rows += len(page)
        state.progress(state.rows)
        seen.add((where, tuple(sorted(asked.items()))))
        read_here += 1
        if not page:
            return rows
        url = _next_link(_header(response, "Link"))
        if url is None:
            return rows
        following = _follow(url, host)
        if following is None:
            state.partial = (
                "GitHub pointed the next page somewhere QUILL does not send your "
                "account, so this is only part of the list."
            )
            return rows
        if (following[0], tuple(sorted(following[1].items()))) in seen:
            state.partial = (
                "GitHub sent a page QUILL had already read, so the read stopped "
                "there and this may be only part of the list."
            )
            return rows
        if read_here >= MAX_PAGES:
            state.partial = (
                f"The list is longer than {MAX_PAGES} pages, so QUILL stopped "
                "there and this is only part of it."
            )
            return rows
        where, asked = following
