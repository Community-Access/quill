"""Where :mod:`quill.core.ai_chat` may send an API key (#2466, #3033)."""

from __future__ import annotations

import urllib.parse
from collections.abc import Mapping

from quill.core.assistant_ai import _is_local_host

__all__ = ["check_keyed_endpoint"]


def check_keyed_endpoint(url: str, headers: Mapping[str, str]) -> None:
    """Refuse to send an API key over plain http to anything but this machine or the LAN.

    A custom ``base_url`` of ``http://host`` used to carry ``Bearer <key>`` in
    clear; this is the same rule ``assistant_ai`` enforces. Raises
    ``AIChatCredentialError`` before any network is touched.
    """
    if not any(name.lower() == "authorization" for name in headers):
        return
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme == "https" or (scheme == "http" and _is_local_host(parsed.hostname or "")):
        return
    from quill.core.ai_chat import AIChatCredentialError

    raise AIChatCredentialError(
        "Your API key is only sent over a secure (https) address. "
        "Use an https address for this AI service."
    )
