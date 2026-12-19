"""Has a shop row changed on the site since it was listed? (#4698 row 40).

Edit Product, Edit Coupon, Change Order Status and Change Setting built their
request from the row as it was listed and sent it blind, so a price, status or
value somebody changed on the site meanwhile was silently overwritten. Before
the request, the item is read again; a field this change touches that no
longer matches what was listed stops the change with its own sentence, which
is never confused with the site refusing it.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

__all__ = ["stale_fields", "stale_sentence"]


def _same(value: Any) -> Any:
    """A value in a form that compares the way the shop means it."""
    if isinstance(value, list):
        ids = [v.get("id") if isinstance(v, dict) else v for v in value]
        return sorted(str(i) for i in ids)
    if value is None:
        return ""
    return str(value)


def stale_fields(listed: Mapping[str, Any], fresh: Any, keys: Iterable[str]) -> list[str]:
    """The *keys* whose value on the site now differs from what was listed."""
    if not isinstance(fresh, Mapping):
        return []
    return [
        key
        for key in keys
        if key in listed and key in fresh and _same(fresh[key]) != _same(listed[key])
    ]


def stale_sentence(doing: str, fields: list[str]) -> str:
    """What is said when *doing* was stopped because the site moved on."""
    names = ", ".join(f.replace("_", " ") for f in fields)
    return (
        f"Not {doing}: its {names} changed on the site since it was listed, so nothing was "
        "sent. Refresh to see it as it is now, then try again."
    )
