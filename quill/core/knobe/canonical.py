"""The KNOBE v1 canonical form, body normalization and safe rendering (#4155).

Split from ``verify`` to keep each module inside the size budget. The canonical
hash rule (spec section 5) is frozen for v1: NFC-normalize every key and string
value, sort keys recursively by code point, no whitespace, arrays in order,
literal UTF-8, SHA-256. Adapted from the upstream reference verifier ``lens.py``
(Copyright (c) 2026 David Kyle, University of California, Davis; Apache-2.0).
wx-free, strict-typed.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any, Final

__all__ = [
    "MAX_DIAGNOSTIC_CHARS",
    "canonical_json",
    "clip",
    "normalize_body",
    "payload_hash_of",
    "safe_text",
]

#: The longest diagnostic or field value rendered in one piece.
MAX_DIAGNOSTIC_CHARS: Final = 300


def normalize_body(text: str) -> str:
    """The body as it is hashed: never the body as it is shown or saved.

    Strip the whole body; CRLF and lone CR to LF; strip only space and tab from
    each line end; no Unicode normalization.
    """
    text = text.strip()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip(" \t") for line in text.split("\n"))


def _nfc(value: Any) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, dict):
        return {
            unicodedata.normalize("NFC", k) if isinstance(k, str) else k: _nfc(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_nfc(v) for v in value]
    return value


def canonical_json(value: Any) -> str:
    """Spec section 5 canonical form: NFC, keys sorted recursively by code point,
    no whitespace, arrays in order, literal UTF-8."""
    return json.dumps(
        _nfc(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def payload_hash_of(payload: dict[str, Any]) -> str:
    """SHA-256 of the canonical payload without its top-level ``payload_hash``.

    Only the top-level field is left out: a parent entry's ``payload_hash`` is
    covered by the seal (upstream issue #23).
    """
    body = {k: v for k, v in payload.items() if k != "payload_hash"}
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def safe_text(value: object, limit: int | None = MAX_DIAGNOSTIC_CHARS) -> str:
    """Render a payload-derived value so it cannot spoof what surrounds it.

    Control characters, bidi overrides and isolates, line and paragraph
    separators and unpaired surrogates are written as visible escapes; a
    screen reader then speaks the escape instead of silently reordering or
    swallowing text. Long values are cut at *limit*.
    """
    text = value if isinstance(value, str) else repr(value)
    out: list[str] = []
    for ch in text:
        o = ord(ch)
        if o < 0x20 or o == 0x7F or 0x80 <= o <= 0x9F:
            out.append(f"\\x{o:02x}")
        elif (
            0x202A <= o <= 0x202E
            or 0x2066 <= o <= 0x2069
            or o in (0x2028, 0x2029)
            or 0xD800 <= o <= 0xDFFF
        ):
            out.append(f"\\u{o:04x}")
        else:
            out.append(ch)
    rendered = "".join(out)
    if limit is not None and len(rendered) > limit:
        rendered = rendered[:limit] + "..."
    return rendered


def clip(text: str) -> str:
    return safe_text(text, MAX_DIAGNOSTIC_CHARS)
