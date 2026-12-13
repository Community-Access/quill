"""Decode the JSON results a Quillin provider handler writes to its result key.

The out-of-process worker discards a handler's return value, so structured
results travel as JSON strings in storage; these read them back tolerantly.
Moved out of ``app_host`` to keep it within its GATE-11 budget.
"""

from __future__ import annotations

from typing import Any


def decode_names(raw: str) -> list[str]:
    """Decode a handler's JSON-array-of-strings result, tolerantly."""

    import json

    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(data, list):
        return []
    return [str(item) for item in data if isinstance(item, str) and item.strip()]


def decode_rows(raw: str) -> list[dict[str, str]]:
    """Decode a handler's JSON-array result into a list of string-keyed dict rows.

    A handler returning structured data (station rows, alert rows) JSON-encodes a
    list of objects into its result-key storage string; this decodes it back,
    tolerantly (a malformed or non-list payload yields no rows).
    """

    import json

    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    rows: list[dict[str, str]] = []
    for item in parsed:
        if isinstance(item, dict):
            rows.append({str(k): str(v) for k, v in item.items()})
    return rows


def decode_object(raw: str) -> dict[str, Any] | None:
    """Decode a handler's JSON-object result, or None for an absent/bad payload."""

    import json

    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None
