"""Which provider failures are about the API key, by QUILL's own sentence.

:func:`quill.core.assistant_ai.generate_assistant_response` reports a failure as
one sentence from a fixed taxonomy, chosen from the HTTP status (401, 403) or a
pre-flight check (no key, a key that cannot be unlocked). Those sentences are
the code: a failure is a key failure when it *is* one of them, never because
some word -- "auth", "key", "401" -- happens to appear in other text, which
filed an "author" or a "keyboard" error as a bad key (#2938).
"""

from __future__ import annotations

import re

from quill.core.assistant_ai import (
    ASSISTANT_KEY_UNLOCK_FAILED_MESSAGE,
    _message_for_category,
)

__all__ = ["is_key_failure"]

_KEY_SENTENCES = frozenset({
    _message_for_category("auth_invalid", endpoint=""),
    _message_for_category("forbidden", endpoint=""),
    ASSISTANT_KEY_UNLOCK_FAILED_MESSAGE,
})

#: ``_api_key_required_message``: the one sentence that names its provider.
_KEY_REQUIRED = re.compile(r"An API key is required for [^.]+\. Enter your key and try again\.")


def is_key_failure(error: str | None) -> bool:
    """True when *error* is QUILL's own sentence for a missing, bad or refused key."""
    said = (error or "").strip()
    return said in _KEY_SENTENCES or _KEY_REQUIRED.fullmatch(said) is not None
