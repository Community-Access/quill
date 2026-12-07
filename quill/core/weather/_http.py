"""Shared HTTPS-GET helper for the Weather providers -- one reviewed egress
chokepoint (see ``quill/tools/network_egress_audit.py``). HTTPS-only, verified
TLS, identifying User-Agent (NWS requires one), bounded timeout, a capped read.
wx-free.

HTTPS-only holds for every hop, not just the first (#2767): a redirect to any
other scheme is refused, because urllib's default handler follows a redirect
to plain ``http://`` without a word.
"""

from __future__ import annotations

import http.client
import json
import ssl
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from quill.core import http_client
from quill.core.net import verified_ssl_context
from quill.core.net_read import read_capped

# NWS asks every client to identify itself; a contact URL is the documented
# convention, and http_client.user_agent carries the project site. Reused for
# Zippopotam too (harmless, and honest).
_TIMEOUT_SECONDS = 15.0
_REQUEST_TIMEOUT: ContextVar[float] = ContextVar("weather_http_timeout", default=_TIMEOUT_SECONDS)


@contextmanager
def request_timeout(seconds: float) -> Iterator[None]:
    """Temporarily bound Weather GETs in the current worker thread.

    Search uses a shorter deadline than full reports: a stalled geocoder must
    hand control back to the UI quickly enough to try its postal fallback.  A
    context variable keeps that choice local to the worker, so a timeout chosen
    by one search can never change a report or a different thread's requests.
    """
    token = _REQUEST_TIMEOUT.set(max(0.1, float(seconds)))
    try:
        yield
    finally:
        _REQUEST_TIMEOUT.reset(token)


class _HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Follow redirects only to ``https://``; anything else is refused."""

    def redirect_request(  # type: ignore[override]
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> Any:
        if not newurl.lower().startswith("https://"):
            raise urllib.error.URLError("The weather service redirected away from HTTPS.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(request: urllib.request.Request) -> Any:
    """Open *request* with verified TLS and HTTPS-only redirects."""
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=verified_ssl_context()), _HttpsOnlyRedirects()
    )
    return opener.open(request, timeout=_REQUEST_TIMEOUT.get())


def http_json(url: str, *, accept: str = "application/json") -> Any:
    """One HTTPS GET, decoded as JSON. Raises ``OSError``-family errors on
    failure and ``ValueError`` on malformed JSON -- callers wrap these in their
    own :class:`CodedError`. Refuses non-HTTPS URLs outright."""
    if not url.startswith("https://"):
        raise ValueError("Only https:// URLs can be fetched.")
    request = urllib.request.Request(
        url, headers={"User-Agent": http_client.user_agent(), "Accept": accept}
    )
    with _open(request) as resp:
        payload = read_capped(resp).decode("utf-8", errors="replace")
    return json.loads(payload)


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """One HTTPS reply: the status, the raw body and the headers (lower-cased
    names), for the feeds that are XML or plain text, or that care about
    ``Expires``."""

    status: int
    body: bytes
    headers: dict[str, str]

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


def http_get(url: str, *, accept: str = "*/*") -> HttpResponse:
    """One HTTPS GET with the raw reply. Same rules as :func:`http_json`: HTTPS
    only, verified TLS, the project's identifying User-Agent, a bounded timeout.
    Raises the ``HTTP_ERRORS`` family on failure (an HTTP error status raises
    ``urllib.error.HTTPError`` with the status in ``.code``)."""
    if not url.startswith("https://"):
        raise ValueError("Only https:// URLs can be fetched.")
    request = urllib.request.Request(
        url, headers={"User-Agent": http_client.user_agent(), "Accept": accept}
    )
    with _open(request) as resp:
        body = read_capped(resp)
        headers = {k.lower(): v for k, v in resp.headers.items()}
        return HttpResponse(int(resp.status), body, headers)


#: The exception classes http_json can raise, for callers' ``except`` clauses.
#: ``HTTPException`` covers a reply cut short (``IncompleteRead``), which is
#: not an ``OSError`` and used to escape every caller's handler.
HTTP_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    ssl.SSLError,
    OSError,
    ValueError,
    http.client.HTTPException,
)
