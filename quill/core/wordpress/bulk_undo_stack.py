"""Every bulk edit's undo, kept per site, newest last (#4698 row 37).

The Bulk Edit undo file held one record per site, so a second bulk edit on the
same site replaced the first one's record and the first could never be undone
-- with nothing said. Each site now keeps a list; Undo Bulk Edit takes the
newest, and says how many earlier ones remain. A file from before this change
(one record per site) reads as a list of one.

wx-free, strict-typed: these work on the decoded JSON document.
"""

from __future__ import annotations

from typing import Any

__all__ = ["MAX_KEPT", "depth", "newest", "push", "settle_newest"]

#: How many bulk edits a site keeps; the oldest goes first past this.
MAX_KEPT = 20


def _stack(records: dict[str, Any], site_id: str) -> list[dict[str, Any]]:
    value = records.get(site_id)
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def newest(records: object, site_id: str) -> dict[str, Any] | None:
    """The most recent bulk edit on *site_id* still to undo, or None."""
    stack = _stack(records, site_id) if isinstance(records, dict) else []
    return stack[-1] if stack else None


def depth(records: object, site_id: str) -> int:
    """How many bulk edits on *site_id* can still be undone."""
    return len(_stack(records, site_id)) if isinstance(records, dict) else 0


def push(records: object, site_id: str, record: dict[str, Any]) -> dict[str, Any]:
    """*records* with *record* kept as the newest for *site_id*."""
    out = dict(records) if isinstance(records, dict) else {}
    out[site_id] = (_stack(out, site_id) + [record])[-MAX_KEPT:]
    return out


def settle_newest(records: object, site_id: str, left: dict[str, Any] | None) -> dict[str, Any]:
    """*records* after undoing the newest: *left* replaces it (what could not be
    put back), or it is removed when everything was."""
    out = dict(records) if isinstance(records, dict) else {}
    stack = _stack(out, site_id)[:-1]
    if left is not None:
        stack.append(left)
    if stack:
        out[site_id] = stack
    else:
        out.pop(site_id, None)
    return out
