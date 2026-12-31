"""Reading a whole GitHub list for the by-name surveys, or refusing to guess.

A by-name survey compares what each repository has. A list read one page at a
time stops at GitHub's 100, so the 101st label, branch or tag was reported as
"missing" from a repository that has it (#4689 row 19). :func:`read_all`
follows the pages; past :data:`MAX_PAGES` it raises :class:`ListTooLongError`
so the survey lists that repository as could not be read, never as missing.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from quill.core.error_codes import CodedError

__all__ = ["MAX_PAGES", "PER_PAGE", "ListTooLongError", "read_all"]

PER_PAGE = 100
MAX_PAGES = 10


class ListTooLongError(CodedError):
    """More entries than a survey reads; comparing a part would invent "missing"."""

    code = "QUILL-GITHUB-ACROSS-LIST-TOO-LONG"


def _entries(data: Any, key: str) -> list[Any]:
    if key and isinstance(data, Mapping):
        data = data.get(key)
    return list(data) if isinstance(data, list) else []


def read_all(
    api: Any, path: str, query: Mapping[str, str] | None = None, *, key: str = ""
) -> list[Any]:
    """Every entry of *path*, page by page; *key* names the list inside an object answer."""
    found: list[Any] = []
    for page in range(1, MAX_PAGES + 1):
        ask = {**dict(query or {}), "per_page": str(PER_PAGE), "page": str(page)}
        batch = _entries(api.rest("GET", path, query=ask).data, key)
        found.extend(batch)
        if len(batch) < PER_PAGE:
            return found
    raise ListTooLongError(
        f"more than {MAX_PAGES * PER_PAGE} entries, too many to compare completely"
    )
