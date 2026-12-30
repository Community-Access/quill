"""Per-show credentials for private (HTTP Basic auth) podcast feeds.

The username lives on the ``PodcastShow`` record (it is not a secret); the
password lives in the platform secret store via
``quill.platform.windows.credential_store`` (Windows Credential Manager on
installed copies, the DPAPI ``keys.enc`` file in portable mode, the macOS
login Keychain upstream) under ``quill-podcast-feed:<show_id>``.

:func:`auth_for_url` is the one same-host gate every network call site uses:
credentials are returned only for requests to the feed URL's own host, so a
password is never sent to a third-party CDN. wx-free, strict-typed.
"""

from __future__ import annotations

import base64
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from quill.core import net_public
from quill.core.net import http_ssl_context
from quill.core.podcasts.models import PodcastEpisode, PodcastShow

_CRED_PREFIX = "quill-podcast-feed:"

#: How many redirects an episode link may take. More than the five a feed or a
#: page gets (:data:`net_public.MAX_REDIRECTS`): an episode link is often a chain
#: of measurement prefixes (podtrac, pdst.fm, pscrb.fm, mgln.ai, claritaspod,
#: swap.fm...) in front of the host, one hop each, and the December 2026 check
#: of 1,307 feeds found 130 newest episodes that took six to ten hops and so
#: never downloaded in QUILL Cast while curl fetched them. Every hop is still
#: checked public on its own; browsers allow twenty.
EPISODE_MAX_REDIRECTS = 15
#: The range the listener may choose in Preferences ("Most redirects an
#: episode link may follow"); outside it, the nearest end is used.
EPISODE_REDIRECTS_RANGE = (5, 50)

#: Where the listener's choice is read from, set by the app when it starts
#: (``None``: the default). Read on every download, so a change in Preferences
#: applies to the next one without a restart.
_redirect_limit_source: Callable[[], object] | None = None


def set_episode_redirect_limit(source: Callable[[], object] | None) -> None:
    """Tell episode downloads where to read the listener's redirect limit."""
    global _redirect_limit_source
    _redirect_limit_source = source


def episode_max_redirects() -> int:
    """How many redirects the next episode link may follow."""
    low, high = EPISODE_REDIRECTS_RANGE
    value: object = EPISODE_MAX_REDIRECTS
    if _redirect_limit_source is not None:
        try:
            value = _redirect_limit_source()
        except Exception:  # noqa: BLE001 - a broken source never breaks a download
            value = EPISODE_MAX_REDIRECTS
    if isinstance(value, bool) or not isinstance(value, int):
        value = EPISODE_MAX_REDIRECTS
    return max(low, min(high, value))


#: Per-thread redirect log, active only inside :func:`recording_redirects`.
_REDIRECTS = threading.local()


@contextmanager
def recording_redirects() -> Iterator[list[tuple[int, str]]]:
    """Collect every redirect followed on this thread, as ``(status, url)``.

    urllib follows 301, 302, 303, 307 and 308 alike and silently, and the
    response's final address cannot say which kind got it there -- so a
    temporary bounce used to be recorded as a permanent move (check.md bug 4).
    Thread-local rather than a parameter so every fetch site, and every test
    double standing in for :func:`urlopen_auth_safe`, keeps its signature.
    """
    hops: list[tuple[int, str]] = []
    previous = getattr(_REDIRECTS, "hops", None)
    _REDIRECTS.hops = hops
    try:
        yield hops
    finally:
        _REDIRECTS.last_hops = tuple(hops)
        _REDIRECTS.hops = previous


def last_redirects() -> tuple[tuple[int, str], ...]:
    """Redirects recorded by the most recent request on this thread."""
    return getattr(_REDIRECTS, "last_hops", ())


def _same_origin(url_a: str, url_b: str) -> bool:
    """True when scheme, host, and port all match (case-insensitive)."""
    a = urllib.parse.urlsplit(url_a)
    b = urllib.parse.urlsplit(url_b)
    return (
        a.scheme.lower() == b.scheme.lower()
        and (a.hostname or "").lower() == (b.hostname or "").lower()
        and a.port == b.port
    )


def _refuse_redirect(old_url: str, new_url: str) -> None:
    """Stop a redirect off http(s), or from a public host into a private one.

    urllib follows a redirect to ``ftp:`` by default, and a feed-supplied
    address (chapters, transcript, enclosure) could otherwise bounce a request
    into the router, a NAS or this computer (#2416). A feed that is itself on
    the home network may still redirect within it.
    """
    from quill.core.net_public import NotPublicAddress, host_is_private
    from quill.core.podcasts import transport

    if not transport.is_allowed(new_url):
        raise NotPublicAddress("That address moved to one Cast does not fetch.")
    old_host = urllib.parse.urlsplit(old_url).hostname or ""
    new_host = urllib.parse.urlsplit(new_url).hostname or ""
    if not host_is_private(old_host) and host_is_private(new_host):
        raise NotPublicAddress("That address moved into your own network. Nothing was read.")


class _AuthStrippingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Redirect handler that drops the ``Authorization`` header whenever a
    redirect crosses origin (scheme/host/port).

    CPython's default handler re-sends every non-``Content-*`` header —
    including ``Authorization`` — to the redirect target regardless of
    host, so a ``302`` to a third party would leak private-feed
    credentials. This restores the guarantee that a feed password is
    never sent anywhere but the feed's own origin.
    """

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> Any:
        _refuse_redirect(req.full_url, newurl)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        hops = getattr(_REDIRECTS, "hops", None)
        if new is not None and hops is not None:
            hops.append((int(code), str(newurl)))
        if new is not None and not _same_origin(req.full_url, newurl):
            new.headers = {
                key: value for key, value in new.headers.items() if key.lower() != "authorization"
            }
        return new


def _open_episode(request: urllib.request.Request, timeout: float) -> Any:
    """An episode comes from the feed, even when the listener supplied the feed URL.

    Each hop gets a new checked connection. Only replay the range and user agent
    across origins. Drop credentials on origin changes and leave proxy headers behind.

    A secure link may move to a plain ``http`` one only when the request carries
    no password: a public episode is public audio either way (and other podcast
    apps and curl follow such a move), but a private feed's password is never
    sent in clear text, so a private episode that moves to ``http`` is refused.
    """
    limit = episode_max_redirects()
    for hop in range(limit + 1):
        try:
            return net_public.open_public_once(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            location = error.headers.get("Location", "") if error.headers else ""
            if error.code not in (301, 302, 303, 307, 308) or not location:
                raise
            error.close()
            if hop == limit:
                break
            # Preserve percent escapes, including signed query strings. As with
            # urllib's normal redirects, quote spaces in a Location header.
            url = urllib.parse.urljoin(request.full_url, location.strip().replace(" ", "%20"))
            target = net_public.check_url(url)
            private = request.has_header("Authorization")
            if private and request.type == "https" and target.scheme != "https":
                raise net_public.RefusedAddress(
                    "The episode moved to an unencrypted address."
                ) from error
            allowed = {"user-agent", "range", "if-range"}
            if _same_origin(request.full_url, url):
                allowed.add("authorization")
            headers = {k: v for k, v in request.headers.items() if k.lower() in allowed}
            request = urllib.request.Request(url, headers=headers)
    raise net_public.RefusedAddress("That episode redirected too many times.")


def urlopen_auth_safe(
    request: Any, *, timeout: float, context: Any = None, enclosure: bool = False
) -> Any:
    """``urlopen`` for authenticated feed requests that strips credentials on
    cross-origin redirects. Use this at every private-feed fetch site
    instead of the default opener. Without a *context* it still verifies
    certificates through the shared system-store context."""
    if enclosure:
        try:
            return _open_episode(request, timeout)
        except ValueError as error:
            raise net_public.RefusedAddress("The episode address is not valid.") from error
    handlers: list[Any] = [
        _AuthStrippingRedirectHandler(),
        urllib.request.HTTPSHandler(context=context or http_ssl_context()),
    ]
    opener = urllib.request.build_opener(*handlers)
    return opener.open(request, timeout=timeout)


def _cred_name(show_id: str) -> str:
    return f"{_CRED_PREFIX}{show_id}"


def save_feed_password(show_id: str, password: str) -> None:
    """Persist *password* for *show_id* (empty password deletes the entry)."""
    from quill.platform.windows import credential_store

    credential_store.save_secret(_cred_name(show_id), password)


def load_feed_password(show_id: str) -> str:
    """The stored password for *show_id*, or ``""``."""
    from quill.platform.windows import credential_store

    return credential_store.load_secret(_cred_name(show_id))


def delete_feed_password(show_id: str) -> None:
    """Remove *show_id*'s stored password (no-op when absent)."""
    from quill.platform.windows import credential_store

    credential_store.delete_secret(_cred_name(show_id))


def basic_auth_header(username: str, password: str) -> str:
    """``Authorization`` header value for HTTP Basic auth."""
    token = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
    return f"Basic {token}"


def _hosts_match(feed_url: str, url: str) -> bool:
    """True only when *url* shares the feed's scheme AND host.

    Requiring the scheme to match prevents credentials stored for an
    ``https`` feed from being attached to an ``http`` request to the same
    host (a downgrade that would put HTTP Basic on the wire in cleartext).
    The port is intentionally not compared here: a feed legitimately
    serves enclosures on a different port of the same host. Cross-origin
    *redirects* are the attacker-influenced case and are guarded
    separately, strictly (scheme+host+port), by
    :class:`_AuthStrippingRedirectHandler`.
    """
    feed = urllib.parse.urlsplit(feed_url)
    target = urllib.parse.urlsplit(url)
    feed_host = (feed.hostname or "").lower()
    target_host = (target.hostname or "").lower()
    return (
        bool(feed_host)
        and feed_host == target_host
        and feed.scheme.lower() == target.scheme.lower()
    )


def auth_for_url(show: PodcastShow, url: str) -> tuple[str, str]:
    """``(username, password)`` for *url*, or ``("", "")``.

    The same-host gate: non-empty only when the show has a username, the
    request host equals the feed's host exactly (case-insensitive; a
    subdomain is a different host), and a password is actually stored.
    """
    if (
        getattr(show, "public_collection_only", False)
        or show.is_local
        or not show.feed_username
        or not show.feed_url
    ):
        return ("", "")
    if not _hosts_match(show.feed_url, url):
        return ("", "")
    password = load_feed_password(show.id)
    if not password:
        return ("", "")
    return (show.feed_username, password)


def auth_header_for_url(show: PodcastShow, url: str) -> str:
    """A ready ``Authorization`` header value for *url*, or ``""``.

    A Quillin-contributed feed-auth provider (Quill Cast, ``podcast.feed.auth``)
    is consulted first: when one matches *url*'s host and returns a header, it
    wins. Otherwise the built-in per-show HTTP Basic path is used, so existing
    private feeds behave exactly as before. The provider returns a header the
    host attaches -- it makes no network call of its own.
    """
    if getattr(show, "public_collection_only", False):
        return ""
    from quill.core.podcasts import feed_auth_registry

    provider_header = feed_auth_registry.auth_header_from_providers(show.feed_url, url)
    if provider_header:
        return provider_header
    username, password = auth_for_url(show, url)
    return basic_auth_header(username, password) if username else ""


def url_with_auth(show: PodcastShow, url: str) -> str:
    """*url* with percent-encoded userinfo embedded, for playback engines
    (mpv, the ffmpeg enhancement relay) that accept only a URL string.
    Unchanged when :func:`auth_for_url` yields nothing."""
    username, password = auth_for_url(show, url)
    if not username:
        return url
    parts = urllib.parse.urlsplit(url)
    user = urllib.parse.quote(username, safe="")
    secret = urllib.parse.quote(password, safe="")
    host = parts.hostname or ""
    if parts.port:
        host = f"{host}:{parts.port}"
    netloc = f"{user}:{secret}@{host}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def playback_source(show: PodcastShow, episode: PodcastEpisode) -> str:
    """What to hand the playback engine: the downloaded file when there is
    one, otherwise the stream URL -- with userinfo embedded when the
    same-host gate yields credentials (mpv and the ffmpeg relay accept
    userinfo URLs; QUILL's own log lines are scrubbed by
    ``quill.stability.redaction.redact_url_userinfo``)."""
    if getattr(show, "public_collection_only", False):
        from quill.core.podcasts.public_collection_feed import verified_audio

        return (
            episode.downloaded_path
            if episode.downloaded_path and verified_audio(Path(episode.downloaded_path))
            else ""
        )
    if episode.downloaded_path:
        return episode.downloaded_path
    return url_with_auth(show, episode.audio_url)
