"""Every request Quill makes to an Audiobookshelf server.

One egress site, :func:`_open` (``network_egress_entries_radio_listening``):
the host is whatever the listener typed when they connected a server, and
nothing is sent anywhere until they have. The rules it enforces:

* **Safe Mode makes no call at all** (:class:`AbsSafeModeError`).
* **Plain http only on the listener's own network** (:mod:`.address`), and the
  check is made here too, not only in the dialog, so no caller can forget it.
* **Certificates verify normally**, against the Windows store. A server whose
  certificate the listener explicitly trusted (:func:`fetch_certificate`, then
  pinned) is checked against that one certificate instead -- verification is
  never switched off, and a changed certificate is refused.
* **Redirects stay on the same host**, and may only go from http up to https
  (a reverse proxy's upgrade) -- never across hosts and never down to http. The
  token travels as an *unredirected* header besides, so a redirect cannot carry
  it anywhere.
* **Every request has a timeout** and a capped answer. Callers run on the task
  manager, never on the UI thread.
* **The token never reaches a log**: it is registered with the redaction
  module the moment it is known, and no message here contains it.

API reference: https://api.audiobookshelf.org (``/login``, ``/ping``,
``/api/authorize``, ``/api/libraries``, ``/api/libraries/<id>/items``,
``/api/libraries/<id>/search``, ``/api/items/<id>``, ``/api/items/<id>/play``,
``/api/session/<id>/sync`` and ``/close``, ``/api/me``,
``/api/me/items-in-progress`` and ``PATCH /api/me/progress/<id>``). Newer
servers (2.26 and later) also issue expiring access tokens with a refresh
token (``x-return-tokens``, ``POST /auth/refresh``), which this client renews
silently.

wx-free, strict-typed.
"""

from __future__ import annotations

import http.client
import json
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from quill.core import http_client
from quill.core.audiobookshelf import parse
from quill.core.audiobookshelf.address import (
    PLAIN_HTTP_PUBLIC_REFUSAL,
    ServerAddress,
    join,
    parse_address,
    signed_url,
)
from quill.core.audiobookshelf.errors import (
    AbsCertificateChangedError,
    AbsCertificateUntrustedError,
    AbsError,
    AbsNotFoundError,
    AbsNotServerError,
    AbsPlainHttpRefusedError,
    AbsRedirectRefusedError,
    AbsSafeModeError,
    AbsTooOldError,
    AbsUnreachableError,
    raise_for_status,
)
from quill.core.audiobookshelf.models import (
    Library,
    LibraryItem,
    ListPage,
    MediaProgress,
    PlaySession,
    ServerInfo,
)
from quill.core.net import (
    is_certificate_failure,
    pinned_ssl_context,
    verified_ssl_context,
)
from quill.core.net_read import read_capped

__all__ = [
    "API_TIMEOUT_SECONDS",
    "CONNECT_TIMEOUT_SECONDS",
    "MINIMUM_VERSION",
    "Credentials",
    "ServerClient",
]

#: An ordinary API call. Generous, because a server reached from outside may
#: be on a home upload link behind a proxy.
API_TIMEOUT_SECONDS = 20.0
#: The connection check and sign-in, which may wake a sleeping NAS.
CONNECT_TIMEOUT_SECONDS = 30.0
#: The oldest server this client speaks to: 2.0 introduced the API it uses.
MINIMUM_VERSION: tuple[int, ...] = (2, 0, 0)
#: Library pages are minified, but a big library's page is still sizeable.
_MAX_REPLY = 8 * 1024 * 1024
#: The client name the server shows in its own listening-session list, unless
#: the app names itself (``ServerClient.client_name``).
CLIENT_NAME = "QUILL"


@dataclass(frozen=True, slots=True)
class Credentials:
    """The token (and, on newer servers, its refresh token)."""

    token: str
    refresh_token: str = ""

    def __repr__(self) -> str:  # never let a token reach a log through repr()
        return "Credentials(<hidden>)"


def _is_dns_failure(error: BaseException) -> bool:
    reason = getattr(error, "reason", error)
    return isinstance(reason, socket.gaierror)


def _is_timeout(error: BaseException) -> bool:
    reason = getattr(error, "reason", error)
    return isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in str(reason)


class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to the same host, and only http->https or same scheme."""

    def redirect_request(  # type: ignore[no-untyped-def,override]
        self, req, fp, code, msg, headers, newurl
    ):
        old = urllib.parse.urlsplit(req.full_url)
        new = urllib.parse.urlsplit(urllib.parse.urljoin(req.full_url, newurl))
        same_host = (old.hostname or "").lower() == (new.hostname or "").lower()
        scheme_ok = new.scheme == old.scheme or (old.scheme == "http" and new.scheme == "https")
        if not same_host or not scheme_ok:
            raise AbsRedirectRefusedError("redirect refused", target=new.hostname or newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _context(url: str, pinned_pem: str) -> ssl.SSLContext:
    return pinned_ssl_context(pinned_pem) if pinned_pem else verified_ssl_context()


def _open(
    url: str,
    *,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = API_TIMEOUT_SECONDS,
    pinned_pem: str = "",
) -> tuple[int, bytes, str]:
    """The one network call: ``(status, body, final url)``, whatever the status.

    Only "could not reach it" raises (as urllib's own errors, mapped by the
    caller); an HTTP status is returned for the caller to explain.
    """
    request = urllib.request.Request(url, data=body, method=method)
    request.add_header("User-Agent", http_client.user_agent("Audiobookshelf"))
    request.add_header("Accept", "application/json")
    if body is not None:
        request.add_header("Content-Type", "application/json")
    for name, value in (headers or {}).items():
        # Unredirected: a redirect, even an allowed one, never forwards it.
        request.add_unredirected_header(name, value)
    opener = urllib.request.build_opener(
        _SameHostRedirect(), urllib.request.HTTPSHandler(context=_context(url, pinned_pem))
    )
    try:
        with opener.open(request, timeout=timeout) as response:
            return (
                int(getattr(response, "status", 200) or 200),
                read_capped(response, _MAX_REPLY),
                str(response.geturl() or url),
            )
    except urllib.error.HTTPError as error:
        try:
            text = read_capped(error, 64 * 1024)
        except (OSError, http.client.HTTPException, urllib.error.URLError):
            text = b""
        finally:
            error.close()
        return int(error.code), text, url


def _version_ok(version: str) -> bool:
    found = parse.version_tuple(version)
    return not found or found >= MINIMUM_VERSION


@dataclass
class ServerClient:
    """A connection to one server, with the listener's token.

    ``on_credentials`` is called (on the worker thread) when a refresh replaced
    the token, so the caller can store the new one.
    """

    address: ServerAddress
    credentials: Credentials | None = None
    pinned_pem: str = ""
    safe_mode: bool = False
    timeout: float = API_TIMEOUT_SECONDS
    on_credentials: Callable[[Credentials], None] | None = None
    #: How this app appears in the server's own list of listening sessions.
    client_name: str = CLIENT_NAME
    _progress_cache: dict[tuple[str, str], MediaProgress] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.credentials is not None:
            _remember_secrets(self.credentials)

    # -- the request core -------------------------------------------------

    def _check_allowed(self) -> None:
        if self.safe_mode:
            raise AbsSafeModeError("Audiobookshelf is turned off in Safe Mode.")
        if self.address.plain_http_refused:
            raise AbsPlainHttpRefusedError(PLAIN_HTTP_PUBLIC_REFUSAL)

    def _auth_headers(self) -> dict[str, str]:
        if self.credentials is None or not self.credentials.token:
            return {}
        return {"Authorization": f"Bearer {self.credentials.token}"}

    def _send(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        payload: object = None,
        headers: dict[str, str] | None = None,
        authenticated: bool = True,
        timeout: float | None = None,
    ) -> tuple[int, bytes, str]:
        self._check_allowed()
        url = join(self.address.base_url, path, query)
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        merged = {**(self._auth_headers() if authenticated else {}), **(headers or {})}
        try:
            return _open(
                url,
                method=method,
                body=body,
                headers=merged,
                timeout=timeout or self.timeout,
                pinned_pem=self.pinned_pem,
            )
        except AbsError:
            raise
        except (urllib.error.URLError, OSError, http.client.HTTPException, ssl.SSLError) as error:
            raise self._unreachable(error) from None

    def _unreachable(self, error: BaseException) -> AbsError:
        host = self.address.host
        if is_certificate_failure(error):
            if self.pinned_pem:
                return AbsCertificateChangedError(host)
            return AbsCertificateUntrustedError(host)
        if _is_dns_failure(error):
            return AbsUnreachableError(host, kind="dns")
        if _is_timeout(error):
            return AbsUnreachableError(host, kind="timeout")
        return AbsUnreachableError(host)

    def _json(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        payload: object = None,
        allow_refresh: bool = True,
        timeout: float | None = None,
    ) -> Any:
        status, body, _url = self._send(method, path, query=query, payload=payload, timeout=timeout)
        if status == 401 and allow_refresh and self._refresh():
            status, body, _url = self._send(
                method, path, query=query, payload=payload, timeout=timeout
            )
        raise_for_status(status)
        if not body.strip():
            return {}
        try:
            return json.loads(body.decode("utf-8", "replace"))
        except ValueError:
            # A proxy's HTML page, or the web app's index.html at a wrong path.
            raise AbsNotServerError(self.address.host) from None

    def _refresh(self) -> bool:
        """Swap an expired access token for a new one. True when it worked."""
        creds = self.credentials
        if creds is None or not creds.refresh_token:
            return False
        status, body, _url = self._send(
            "POST",
            "/auth/refresh",
            headers={"x-refresh-token": creds.refresh_token},
            authenticated=False,
        )
        if status != 200:
            return False
        fresh = _credentials_from(_loads(body))
        if fresh is None:
            return False
        if not fresh.refresh_token:
            fresh = replace(fresh, refresh_token=creds.refresh_token)
        self.credentials = fresh
        _remember_secrets(fresh)
        if self.on_credentials is not None:
            self.on_credentials(fresh)
        return True

    # -- connecting ----------------------------------------------------------

    def ping(self) -> ServerAddress:
        """Confirm Audiobookshelf answers here; returns the address it settled on.

        An http address that the server (or its proxy) redirects to https on
        the same host comes back as the https address, so it is used from then on.
        """
        status, body, final = self._send(
            "GET", "/ping", authenticated=False, timeout=CONNECT_TIMEOUT_SECONDS
        )
        raise_for_status(status, not_found_means_not_server=True)
        data = _loads(body)
        if not isinstance(data, dict) or data.get("success") is not True:
            raise AbsNotServerError(self.address.host)
        settled = parse_address(final.rsplit("/ping", 1)[0]) if final else None
        if settled is not None and settled.scheme != self.address.scheme:
            # Same host (the redirect handler refused anything else); the
            # port is the one the redirect named.
            self.address = ServerAddress(
                settled.scheme,
                self.address.host,
                settled.port,
                self.address.prefix,
                self.address.local_by_dns,
            )
        return self.address

    def login(self, username: str, password: str) -> ServerInfo:
        """Exchange a username and password for a token (``POST /login``)."""
        status, body, _url = self._send(
            "POST",
            "/login",
            payload={"username": username, "password": password},
            headers={"x-return-tokens": "true"},
            authenticated=False,
            timeout=CONNECT_TIMEOUT_SECONDS,
        )
        raise_for_status(status)
        data = _loads(body)
        creds = _credentials_from(data)
        if creds is None:
            raise AbsNotServerError(self.address.host)
        self.credentials = creds
        _remember_secrets(creds)
        return self._checked_info(data)

    def authorize(self) -> ServerInfo:
        """Check a pasted token and learn the account (``POST /api/authorize``)."""
        data = self._json("POST", "/api/authorize", timeout=CONNECT_TIMEOUT_SECONDS)
        return self._checked_info(data)

    def _checked_info(self, data: object) -> ServerInfo:
        info = parse.parse_server_info(data)
        if not _version_ok(info.version):
            raise AbsTooOldError(info.version, version=info.version)
        return info

    # -- browsing ----------------------------------------------------------------

    def libraries(self) -> list[Library]:
        return parse.parse_libraries(self._json("GET", "/api/libraries"))

    def progress_map(self, *, fresh: bool = False) -> dict[tuple[str, str], MediaProgress]:
        """Every saved place for this account (``GET /api/me``), cached per client."""
        if self._progress_cache is None or fresh:
            self._progress_cache = parse.parse_progress_map(self._json("GET", "/api/me"))
        return self._progress_cache

    def items(
        self,
        library_id: str,
        *,
        sort: str = "media.metadata.title",
        descending: bool = False,
        page: int = 0,
        limit: int = 50,
    ) -> ListPage:
        payload = self._json(
            "GET",
            f"/api/libraries/{_q(library_id)}/items",
            query={
                "sort": sort,
                "desc": "1" if descending else "0",
                "limit": str(limit),
                "page": str(page),
                "minified": "1",
            },
        )
        return parse.parse_list_page(payload, progress=self.progress_map())

    def in_progress(self, library_id: str) -> list[LibraryItem]:
        """Books and shows with a place saved, in this library, newest first."""
        payload = self._json("GET", "/api/me/items-in-progress", query={"limit": "50"})
        rows = payload.get("libraryItems") if isinstance(payload, dict) else None
        progress = self.progress_map()
        found: list[LibraryItem] = []
        for row in rows if isinstance(rows, list) else []:
            item = parse.parse_item(row, progress=progress.get((str(row.get("id", "")), "")))
            if item is not None and (not item.library_id or item.library_id == library_id):
                found.append(item)
        return found

    def search(self, library_id: str, query: str, *, limit: int = 25) -> list[LibraryItem]:
        payload = self._json(
            "GET",
            f"/api/libraries/{_q(library_id)}/search",
            query={"q": query, "limit": str(limit)},
        )
        return parse.parse_search(payload, progress=self.progress_map())

    def item(self, item_id: str) -> LibraryItem | None:
        payload = self._json(
            "GET", f"/api/items/{_q(item_id)}", query={"expanded": "1", "include": "progress"}
        )
        item = parse.parse_item(payload)
        if item is None or not item.is_podcast:
            return item
        progress = self.progress_map()
        episodes = tuple(
            replace(episode, progress=progress.get((item.id, episode.id)))
            for episode in item.episodes
        )
        return replace(item, episodes=episodes)

    def media_progress(self, item_id: str, episode_id: str = "") -> MediaProgress | None:
        path = f"/api/me/progress/{_q(item_id)}" + (f"/{_q(episode_id)}" if episode_id else "")
        try:
            return parse.parse_progress(self._json("GET", path))
        except AbsNotFoundError:
            return None

    # -- playing and progress ----------------------------------------------------

    def start_session(self, item_id: str, episode_id: str = "") -> PlaySession:
        """Open a listening session (``POST /api/items/<id>/play[/<episode>]``).

        Direct play: the files as they are, which every engine Radio has can
        open; no transcode is asked for.
        """
        path = f"/api/items/{_q(item_id)}/play" + (f"/{_q(episode_id)}" if episode_id else "")
        payload = self._json(
            "POST",
            path,
            payload={
                "deviceInfo": {
                    "clientName": self.client_name,
                    "deviceId": "quill-" + self.client_name.lower().replace(" ", "-"),
                },
                "forceDirectPlay": True,
                "forceTranscode": False,
                "supportedMimeTypes": [
                    "audio/mpeg",
                    "audio/mp4",
                    "audio/x-m4a",
                    "audio/x-m4b",
                    "audio/aac",
                    "audio/flac",
                    "audio/ogg",
                    "audio/opus",
                    "audio/wav",
                    "audio/webm",
                ],
                "mediaPlayer": "quill",
            },
        )
        session = parse.parse_session(payload)
        if session is None:
            raise AbsNotServerError(self.address.host)
        if not session.item_id:
            session = replace(session, item_id=item_id, episode_id=episode_id)
        return session

    def sync_session(
        self, session_id: str, *, current_time: float, time_listened: float, duration: float
    ) -> None:
        self._json(
            "POST",
            f"/api/session/{_q(session_id)}/sync",
            payload={
                "currentTime": round(current_time, 2),
                "timeListened": round(max(0.0, time_listened), 2),
                "duration": round(duration, 2),
            },
        )

    def close_session(
        self, session_id: str, *, current_time: float, time_listened: float, duration: float
    ) -> None:
        self._json(
            "POST",
            f"/api/session/{_q(session_id)}/close",
            payload={
                "currentTime": round(current_time, 2),
                "timeListened": round(max(0.0, time_listened), 2),
                "duration": round(duration, 2),
            },
        )

    def update_progress(
        self,
        item_id: str,
        episode_id: str = "",
        *,
        current_time: float,
        duration: float,
        finished: bool = False,
    ) -> None:
        """``PATCH /api/me/progress/<item>[/<episode>]`` -- the sessionless report."""
        path = f"/api/me/progress/{_q(item_id)}" + (f"/{_q(episode_id)}" if episode_id else "")
        progress = 1.0 if finished else (current_time / duration if duration > 0 else 0.0)
        self._json(
            "PATCH",
            path,
            payload={
                "currentTime": round(current_time, 2),
                "duration": round(duration, 2),
                "progress": round(min(1.0, max(0.0, progress)), 4),
                "isFinished": bool(finished),
            },
        )

    def stream_url(self, content_url: str) -> str:
        """A track's playable address, with the token the engine cannot send as a header.

        Audiobookshelf documents ``?token=`` for exactly this (GET requests from
        a media element). The result is handed straight to the engine and
        never stored: the station Radio remembers carries a token-free address.
        """
        token = self.credentials.token if self.credentials else ""
        return signed_url(self.address, content_url, token)


def _q(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def _loads(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8", "replace")) if body.strip() else {}
    except ValueError:
        return None


def _credentials_from(data: object) -> Credentials | None:
    """``user.token`` (every 2.x server) or ``user.accessToken`` plus refresh (2.26+)."""
    user = data.get("user") if isinstance(data, dict) else None
    if not isinstance(user, dict):
        return None
    access = str(user.get("accessToken") or "").strip()
    refresh = str(user.get("refreshToken") or "").strip()
    legacy = str(user.get("token") or "").strip()
    if access and refresh:
        return Credentials(access, refresh)
    if legacy:
        return Credentials(legacy)
    if access:
        return Credentials(access)
    return None


def _remember_secrets(creds: Credentials) -> None:
    from quill.stability.redaction import remember_secret

    remember_secret(creds.token)
    remember_secret(creds.refresh_token)
