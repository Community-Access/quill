"""A read-only RSS / Atom feed adapter (plan xxx.md Part 3, PRD 34 extensibility).

This is the reference *read-only* :class:`NetworkAdapter`: it fetches and parses
one feed and maps its entries onto the shared :class:`SocialItem` model, newest
first, exactly like a timeline. It never publishes -- ``publish`` and the
interaction hooks raise a ``permission`` :class:`AdapterError`, and the RSS
capability profile hides those actions in the UI.

Design choices that fit product B:
- **No new hard dependency.** The parser is a focused, safe standard-library
  implementation covering RSS 2.0 and Atom (the overwhelming majority of feeds),
  so an RSS account works with zero extra install -- just like the mock network.
  Robustness beyond these formats can later ride an optional ``feedparser`` path.
- **Two-mode construction.** The adapter takes the feed URL plus an optional
  ``fetch`` callable (dependency injection); tests pass fixture bytes and never
  touch the network. The default fetch is HTTPS-only, TLS-verified, timed out,
  and size-capped.
- **Untrusted input.** Feed XML is hostile: the parser rejects DOCTYPE/ENTITY
  declarations (billion-laughs / XXE defense) before parsing, and entry bodies
  are stripped to plain text here (rich, sanitized HTML rendering lands with the
  reader UI increment).
"""

from __future__ import annotations

import urllib.error
import urllib.request
import zlib
from collections.abc import Callable
from dataclasses import dataclass, field

from quill.apps.social.adapters.base import (
    AdapterError,
    NetworkAdapter,
    PublishRequest,
    PublishResult,
)
from quill.apps.social.adapters.feed_parser import _ATOM as _ATOM
from quill.apps.social.adapters.feed_parser import _CONTENT as _CONTENT
from quill.apps.social.adapters.feed_parser import _DC as _DC
from quill.apps.social.adapters.feed_parser import _JSONFEED_PREFIX as _JSONFEED_PREFIX
from quill.apps.social.adapters.feed_parser import _MAX_BYTES as _MAX_BYTES
from quill.apps.social.adapters.feed_parser import _NOT_WIRED as _NOT_WIRED
from quill.apps.social.adapters.feed_parser import _TIMEOUT_S as _TIMEOUT_S
from quill.apps.social.adapters.feed_parser import _USER_AGENT as _USER_AGENT

# A fetch takes a URL and returns the raw feed bytes.
from quill.apps.social.adapters.feed_parser import Fetch as Fetch
from quill.apps.social.adapters.feed_parser import ParsedEntry as ParsedEntry
from quill.apps.social.adapters.feed_parser import ParsedFeed as ParsedFeed
from quill.apps.social.adapters.feed_parser import _add_category as _add_category
from quill.apps.social.adapters.feed_parser import _atom_author as _atom_author
from quill.apps.social.adapters.feed_parser import _atom_link as _atom_link
from quill.apps.social.adapters.feed_parser import _enclosure as _enclosure
from quill.apps.social.adapters.feed_parser import _find_text as _find_text
from quill.apps.social.adapters.feed_parser import _hub_links as _hub_links
from quill.apps.social.adapters.feed_parser import _jsonfeed_attachments as _jsonfeed_attachments
from quill.apps.social.adapters.feed_parser import _jsonfeed_author as _jsonfeed_author
from quill.apps.social.adapters.feed_parser import _local as _local
from quill.apps.social.adapters.feed_parser import _looks_like_json as _looks_like_json
from quill.apps.social.adapters.feed_parser import _parse_atom as _parse_atom
from quill.apps.social.adapters.feed_parser import _parse_rss as _parse_rss
from quill.apps.social.adapters.feed_parser import _reject_dtd as _reject_dtd
from quill.apps.social.adapters.feed_parser import _TextStripper as _TextStripper
from quill.apps.social.adapters.feed_parser import _to_ms as _to_ms
from quill.apps.social.adapters.feed_parser import entry_to_item as entry_to_item
from quill.apps.social.adapters.feed_parser import parse_date_ms as parse_date_ms
from quill.apps.social.adapters.feed_parser import parse_feed as parse_feed
from quill.apps.social.adapters.feed_parser import parse_json_feed as parse_json_feed
from quill.apps.social.adapters.feed_parser import strip_html as strip_html
from quill.apps.social.capabilities import Capabilities, default_for
from quill.apps.social.model import SocialItem


@dataclass
class FetchResult:
    """The outcome of a (possibly conditional) feed fetch.

    ``status`` is the HTTP status; ``304`` means *not modified* and ``body`` is
    empty. ``etag``/``last_modified`` are the validators the server returned (or,
    on a ``304``, the ones the caller sent), to persist for the next poll.
    """

    body: bytes = b""
    status: int = 200
    etag: str = ""
    last_modified: str = ""

    @property
    def not_modified(self) -> bool:
        return self.status == 304


# A conditional fetch takes a URL plus the caller's stored validators and returns
# a full :class:`FetchResult` (honoring 304 and transparent gzip/deflate).
ConditionalFetch = Callable[..., FetchResult]


def _decode_body(raw: bytes, encoding: str) -> bytes:
    """Transparently decode a gzip/deflate response body, bounded to the cap.

    A hostile server could ship a small payload that inflates to gigabytes, so
    decompression is capped at ``_MAX_BYTES`` and simply truncated past it (the
    XML/JSON parser then rejects the fragment) -- never an unbounded expansion.
    """
    enc = (encoding or "").strip().lower()
    if enc in ("", "identity"):
        return raw[:_MAX_BYTES]
    if enc == "gzip":
        decompressor = zlib.decompressobj(zlib.MAX_WBITS | 16)
    elif enc == "deflate":
        # Prefer zlib-wrapped deflate; fall back to raw deflate if that fails.
        try:
            return zlib.decompressobj(zlib.MAX_WBITS).decompress(raw, _MAX_BYTES)
        except zlib.error:
            decompressor = zlib.decompressobj(-zlib.MAX_WBITS)
    else:
        # Unknown encoding: hand back the bytes and let the parser decide.
        return raw[:_MAX_BYTES]
    try:
        return decompressor.decompress(raw, _MAX_BYTES)
    except zlib.error as exc:
        raise AdapterError(f"could not decode feed body: {exc}", kind="validation") from exc


def default_conditional_fetch(url: str, *, etag: str = "", last_modified: str = "") -> FetchResult:
    """Fetch a feed over HTTPS with conditional GET and gzip/deflate support.

    Sends ``If-None-Match`` / ``If-Modified-Since`` from the stored validators
    and ``Accept-Encoding: gzip, deflate``. A ``304 Not Modified`` returns an
    empty-body :class:`FetchResult` carrying the caller's validators forward.
    """
    if not url.lower().startswith("https://"):
        raise AdapterError("feed URL must be https://", kind="validation")
    headers = {
        "User-Agent": _USER_AGENT,
        "Accept-Encoding": "gzip, deflate",
    }
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    req = urllib.request.Request(url, headers=headers)
    # The family's one certificate check: the Windows store (organisation
    # roots, fetched intermediates), always verifying (quill.core.net).
    from quill.core.net import verified_ssl_context

    ctx = verified_ssl_context()
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT_S, context=ctx) as resp:
            raw = resp.read(_MAX_BYTES + 1)
            body = _decode_body(raw, resp.headers.get("Content-Encoding", ""))
            return FetchResult(
                body=body,
                status=getattr(resp, "status", 200) or 200,
                etag=resp.headers.get("ETag", "") or etag,
                last_modified=resp.headers.get("Last-Modified", "") or last_modified,
            )
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            hdrs = exc.headers or {}
            return FetchResult(
                status=304,
                etag=hdrs.get("ETag", "") or etag,
                last_modified=hdrs.get("Last-Modified", "") or last_modified,
            )
        raise _rss_error(exc) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        from quill.core.net import certificate_problem

        sentence = certificate_problem(exc)
        if sentence:
            raise AdapterError(sentence, kind="transient") from exc
        raise AdapterError(f"could not fetch feed: {exc}", kind="transient") from exc


def default_fetch(url: str) -> bytes:
    """Fetch feed bytes over HTTPS (non-conditional): the simple ``Fetch`` path."""
    return default_conditional_fetch(url).body


def _rss_error(exc: Exception) -> AdapterError:
    """Normalize a fetch failure into an :class:`AdapterError`."""
    if isinstance(exc, AdapterError):
        return exc
    status = getattr(exc, "code", None)
    msg = str(exc) or "rss error"
    if status in (401, 403):
        return AdapterError(msg, kind="permission")
    if status in (400, 404, 410, 422):
        return AdapterError(msg, kind="validation")
    if status == 429 or (isinstance(status, int) and status >= 500):
        return AdapterError(msg, kind="transient")
    return AdapterError(msg, kind="transient")


# -- adapter ------------------------------------------------------------------


@dataclass
class FeedPoll:
    """The result of a conditional feed poll (plan xxx.md 1.1 conditional GET).

    ``not_modified`` is ``True`` when the server answered ``304`` -- ``items`` is
    then empty and the caller should keep its cached entries. ``etag`` and
    ``last_modified`` are the validators to persist for the next poll.
    """

    items: list[SocialItem] = field(default_factory=list)
    etag: str = ""
    last_modified: str = ""
    not_modified: bool = False
    hub_url: str = ""  # WebSub hub advertised by the feed (rel="hub"), if any


class RssAdapter(NetworkAdapter):
    """A read-only feed subscription surfaced as a home timeline."""

    name = "rss"

    def __init__(
        self,
        *,
        feed_url: str,
        account_id: str = "",
        fetch: Fetch | None = None,
        conditional_fetch: ConditionalFetch | None = None,
    ) -> None:
        self.feed_url = feed_url
        self._account_id = account_id
        self._fetch: Fetch = fetch or default_fetch
        # A conditional fetch is optional: without one (e.g. a test injecting a
        # plain ``fetch``), ``poll`` degrades to an unconditional GET.
        self._conditional_fetch = conditional_fetch

    @classmethod
    def available(cls) -> bool:
        # Pure standard library -- always usable.
        return True

    def capabilities(self) -> Capabilities:
        return default_for("rss")

    def home_timeline(self, *, limit: int = 40, since_id: str = "") -> list[SocialItem]:
        if not self.feed_url:
            raise AdapterError("no feed URL configured", kind="validation")
        raw = self._fetch(self.feed_url)
        feed = parse_feed(raw)
        items: list[SocialItem] = []
        for entry in feed.entries:
            if since_id and (entry.guid == since_id or entry.link == since_id):
                break
            items.append(entry_to_item(entry, account_id=self._account_id, feed_url=self.feed_url))
        items.sort(key=lambda it: it.created_at, reverse=True)
        return items[:limit]

    def poll(self, *, etag: str = "", last_modified: str = "", limit: int = 60) -> FeedPoll:
        """Conditionally re-fetch the feed, honoring ETag / Last-Modified.

        Uses conditional GET when a conditional fetch is available: a ``304`` is
        returned as ``FeedPoll(not_modified=True)`` with no body parsed. Without
        a conditional fetch it falls back to a plain GET (never reports 304).
        """
        if not self.feed_url:
            raise AdapterError("no feed URL configured", kind="validation")
        if self._conditional_fetch is None:
            return FeedPoll(items=self.home_timeline(limit=limit))
        result = self._conditional_fetch(self.feed_url, etag=etag, last_modified=last_modified)
        if result.not_modified:
            return FeedPoll(
                etag=result.etag,
                last_modified=result.last_modified,
                not_modified=True,
            )
        feed = parse_feed(result.body)
        items = [
            entry_to_item(e, account_id=self._account_id, feed_url=self.feed_url)
            for e in feed.entries
        ]
        items.sort(key=lambda it: it.created_at, reverse=True)
        return FeedPoll(
            items=items[:limit],
            etag=result.etag,
            last_modified=result.last_modified,
            hub_url=feed.hub_url,
        )

    def notifications(self, *, limit: int = 40) -> list[SocialItem]:
        # Feeds have no notifications.
        return []

    def thread(self, item: SocialItem) -> list[SocialItem]:
        # A feed entry stands alone.
        return [item]

    def publish(self, request: PublishRequest) -> PublishResult:
        raise AdapterError(_NOT_WIRED, kind="permission")

    def set_favourite(self, remote_id: str, on: bool = True) -> None:
        raise AdapterError(_NOT_WIRED, kind="permission")

    def set_reblog(self, remote_id: str, on: bool = True) -> None:
        raise AdapterError(_NOT_WIRED, kind="permission")

    def delete(self, remote_id: str) -> None:
        raise AdapterError(_NOT_WIRED, kind="permission")
