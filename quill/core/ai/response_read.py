"""Reading an AI provider's answer: bounded, and every failure caught (#2642).

Split from :mod:`quill.core.assistant_ai` to keep that module within its size
budget (GATE-11). Three rules the provider clients share:

* A reply body is read with a ceiling (:data:`MAX_RESPONSE_BYTES`). A server
  that keeps sending is a bad response, not a reason to hold the whole thing
  in memory; past the ceiling the read raises ``json.JSONDecodeError`` so it
  takes the same friendly "invalid response" path as any other garbage.
* :data:`NETWORK_ERRORS` is what a dropped connection actually raises:
  ``ConnectionResetError``, ``ssl.SSLError`` (both ``OSError``) and
  ``http.client.RemoteDisconnected`` / ``IncompleteRead`` (``HTTPException``).
  They used to escape the retry ladder and reach the person as a traceback.
* :func:`detail_from_http_error` reads the provider's own error sentence out
  of a 4xx/5xx body, best effort and also bounded.

wx-free, strict-typed.
"""

from __future__ import annotations

import http.client
import json
from typing import Any

__all__ = [
    "MAX_RESPONSE_BYTES",
    "NETWORK_ERRORS",
    "detail_from_http_error",
    "dict_items",
    "field",
    "read_json",
]

#: The most of one reply QUILL reads. A model list or one chat answer is far
#: smaller; 16 MB leaves room for a long answer with images described inline.
MAX_RESPONSE_BYTES = 16 * 1024 * 1024

#: Error bodies are a sentence or two.
_MAX_ERROR_BODY_BYTES = 64 * 1024

NETWORK_ERRORS: tuple[type[BaseException], ...] = (OSError, http.client.HTTPException)


def read_json(response: Any, max_bytes: int = MAX_RESPONSE_BYTES) -> object:
    """The JSON in *response*'s body, read no further than *max_bytes*."""
    raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise json.JSONDecodeError("The answer was larger than QUILL reads.", "", 0)
    return json.loads(raw.decode("utf-8", errors="replace"))


def field(value: object, key: str) -> object:
    """``value[key]`` when *value* is a JSON object, else ``None`` (#3033)."""
    return value.get(key) if isinstance(value, dict) else None


def dict_items(value: object, key: str) -> list[dict[str, Any]]:
    """The JSON objects in the list at ``value[key]``; anything else is left out (#3033)."""
    entries = field(value, key)
    return [m for m in entries if isinstance(m, dict)] if isinstance(entries, list) else []


def detail_from_http_error(exc: Any) -> str | None:
    """Extract a human-facing error detail from an HTTPError response body.

    Ollama returns ``{"error": "model ... does not support images"}``; OpenAI and
    OpenAI-compatible servers return ``{"error": {"message": "..."}}``. Anything
    we cannot parse is left as ``None`` so the caller falls back to the status
    code alone. Best-effort: a read/parse failure never raises.
    """
    try:
        raw = exc.read(_MAX_ERROR_BODY_BYTES)
    except Exception:  # noqa: BLE001 - best-effort body extraction
        return None
    if not raw:
        return None
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(parsed, dict):
        return None
    error = parsed.get("error")
    if isinstance(error, str) and error.strip():
        return error.strip()
    if isinstance(error, dict):
        message = error.get("message")
        if isinstance(message, str) and message.strip():
            return message.strip()
    message = parsed.get("message")
    if isinstance(message, str) and message.strip():
        return message.strip()
    return None
