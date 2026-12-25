"""The single network egress site for the library layer (GATE-9).

HTTPS-only over a verified TLS context, with a bounded timeout, a size cap, and an
identifying User-Agent. HTTPS-only includes where a redirect leads: a catalogue or
a book link that answers "moved to http://..." is refused rather than followed, so
an address that was checked as encrypted cannot be read in clear (#4699 D111).
Reached only by an explicit user action (searching a catalogue or downloading a
book) and disabled in Safe Mode. Every catalogue and
download call funnels through :func:`fetch_bytes` so there is exactly one
reviewable outbound site; it is registered in
``quill.tools.network_egress_audit._REVIEWED_EGRESS``.
"""

from __future__ import annotations

import urllib.error
import urllib.request

from quill.core import http_client
from quill.core.download import DownloadError, read_bounded
from quill.core.library.model import LibraryHTTPError
from quill.core.net import verified_ssl_context
from quill.core.safe_redirect import no_downgrade_urlopen

_TIMEOUT_S = 20.0
# Books (EPUB/PDF) are larger than feeds; cap generously but bounded.
_MAX_BYTES = 80_000_000


def refuse_in_safe_mode(safe_mode: bool) -> None:
    """Block all library egress in Safe Mode (parity with feed_reader/nws)."""
    if safe_mode:
        raise LibraryHTTPError("Book libraries are disabled in Safe Mode.")


def fetch_bytes(
    url: str,
    *,
    safe_mode: bool = False,
    accept: str = "",
    body: bytes | None = None,
    content_type: str = "",
    timeout_s: float = _TIMEOUT_S,
) -> bytes:
    """Fetch ``url`` over verified HTTPS and return the (capped) response bytes.

    Pass ``body`` (with ``content_type``) to issue a POST instead of a GET — used
    by catalogue sources whose search endpoint takes a JSON request body (e.g. the
    NLS BARD public catalogue search). No key or credential is ever sent.
    """
    refuse_in_safe_mode(safe_mode)
    if not url.lower().startswith("https://"):
        raise LibraryHTTPError(f"Library URL must be https://: {url}")
    headers = {"User-Agent": http_client.user_agent()}
    if accept:
        headers["Accept"] = accept
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=body, headers=headers)
    context = verified_ssl_context()
    try:
        with no_downgrade_urlopen(request, timeout=timeout_s, context=context) as response:
            return read_bounded(response, _MAX_BYTES)
    except urllib.error.HTTPError as exc:
        if 300 <= exc.code < 400:
            # Only a refused redirect reaches here: followed ones never raise.
            raise LibraryHTTPError(
                f"{url} redirects to an address that is not https://, so it was not followed."
            ) from exc
        raise LibraryHTTPError(f"{exc.code} fetching {url}") from exc
    except DownloadError as exc:
        # Over the cap or cut short: say so rather than hand back a truncated book.
        raise LibraryHTTPError(f"could not fetch {url}: {exc}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise LibraryHTTPError(f"could not fetch {url}: {exc}") from exc
