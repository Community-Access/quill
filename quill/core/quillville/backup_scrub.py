"""What a family backup never carries: secret names, secret values, DPAPI blobs.

Split out of :mod:`quill.core.quillville.backup` (GATE-11). A backup is meant
to travel, so nothing Windows protected for one computer, and nothing whose
name or key says it is a secret, ever goes in it; only account *names* do
(:mod:`quill.core.quillville.backup_extras`).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

__all__ = ["SECRETS_NOTE", "is_secret_name", "scrub_secrets", "sign_in_sentence"]

SECRETS_NOTE = (
    "Passwords, keys and sign-ins are not included. Windows protects them for "
    "this computer only, so they have to be entered again on another one."
)

#: A file whose name says any of these never goes in a backup.
_SECRET_NAME_PARTS = ("secret", "credential", "token", "password", "keys.enc", "passkey")
_EXCLUDED_SUFFIXES = (".enc", ".dpapi", ".log", ".lock", ".tmp")
_EXCLUDED_NAME_PARTS = ("cache", "history-log")
#: Settings keys whose value is a secret however it is spelled.
_SECRET_KEY_RE = re.compile(r"(^|_)(password|secret|token|api_key|apikey)$", re.IGNORECASE)
#: The base64 and hex spellings of the header every DPAPI blob starts with.
_DPAPI_PREFIXES = ("AQAAANCMnd8BFdERjHoAwE", "01000000d08c9ddf")


def is_secret_name(filename: str) -> bool:
    """Whether *filename* is one a backup never carries (secrets, caches, logs)."""
    low = filename.lower()
    return (
        any(part in low for part in _SECRET_NAME_PARTS)
        or low.endswith(_EXCLUDED_SUFFIXES)
        or any(part in low for part in _EXCLUDED_NAME_PARTS)
    )


def _looks_like_dpapi(value: str) -> bool:
    text = value.strip()
    if text.lower().startswith("dpapi:"):
        return True
    return any(
        text.startswith(prefix) or text.lower().startswith(prefix) for prefix in _DPAPI_PREFIXES
    )


def scrub_secrets(data: Any) -> tuple[Any, int]:
    """*data* with every DPAPI blob and secret-named value taken out, and how many."""
    removed = 0

    def walk(node: Any) -> Any:
        nonlocal removed
        if isinstance(node, dict):
            kept: dict[str, Any] = {}
            for key, value in node.items():
                if (
                    isinstance(value, str)
                    and value
                    and (_looks_like_dpapi(value) or _SECRET_KEY_RE.search(str(key)))
                ):
                    removed += 1
                    continue
                kept[str(key)] = walk(value)
            return kept
        if isinstance(node, list):
            out = []
            for item in node:
                if isinstance(item, str) and _looks_like_dpapi(item):
                    removed += 1
                    continue
                out.append(walk(item))
            return out
        return node

    return walk(data), removed


def sign_in_sentence(names: Sequence[str]) -> str:
    """ "Sign in again to: ..." -- or the plain secrets note when nobody was signed in."""
    if not names:
        return SECRETS_NOTE
    from quill.core.quillville.restore_at_launch import join_names

    return (
        "Passwords, keys and sign-ins are not included, because Windows protects them "
        f"for this computer only. On the new computer, sign in again to: {join_names(names)}."
    )
