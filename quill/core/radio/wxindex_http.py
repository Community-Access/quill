"""The single reviewed egress site for WeatherIndex. wx-free, strict-typed."""

from __future__ import annotations

import http.client
import json
import ssl
import urllib.error
import urllib.request
from collections.abc import Callable

from quill.core import http_client
from quill.core.download import DownloadError, read_bounded
from quill.core.error_codes import CodedError

_BASE = "https://api.wxindex.org"
_TIMEOUT_SECONDS = 15.0
#: The whole directory is a few hundred kilobytes; a reply past this is not one.
_MAX_RESPONSE_BYTES = 16 * 1024 * 1024

Fetcher = Callable[[str], str]


class WxIndexError(CodedError):
    """A WeatherIndex request failed, was refused, or returned bad data."""

    code = "QUILL-RADIO-WXINDEX-REQUEST"


class WxIndexCacheError(WxIndexError):
    """The directory was fetched but this computer's copy could not be saved."""

    code = "QUILL-RADIO-WXINDEX-CACHE"


def refuse_in_safe_mode(safe_mode: bool) -> None:
    if safe_mode:
        raise WxIndexError(
            "NOAA Weather Radio is disabled in Safe Mode. "
            "Restart QUILL normally to browse or update it."
        )


def _default_fetch(url: str) -> str:
    # NETWORK-EGRESS: reviewed site (see quill/tools/network_egress_audit.py).
    request = urllib.request.Request(
        url, headers={"User-Agent": http_client.user_agent(), "Accept": "application/json"}
    )
    from quill.core.net import verified_ssl_context

    context = verified_ssl_context()
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS, context=context) as resp:
            body = read_bounded(resp, _MAX_RESPONSE_BYTES)
    except (
        urllib.error.URLError,
        TimeoutError,
        ssl.SSLError,
        OSError,
        http.client.HTTPException,
        DownloadError,
    ) as error:
        raise WxIndexError(f"Could not reach the NOAA Weather Radio directory: {error}") from error
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise WxIndexError(
            "The NOAA Weather Radio directory returned an unreadable reply."
        ) from error


def http_json(path: str, *, fetcher: Fetcher | None = None) -> object:
    fetch = fetcher or _default_fetch
    body = fetch(f"{_BASE}{path}")
    try:
        return json.loads(body) if body else []
    except ValueError as error:
        raise WxIndexError(
            "The NOAA Weather Radio directory returned an unreadable reply."
        ) from error
