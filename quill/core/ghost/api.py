"""The Ghost Admin API requests QUILL makes, and nothing else.

https://docs.ghost.org/admin-api/ -- each request is a user action:

* ``GET /ghost/api/admin/site/`` -- the site's title and Ghost version, which
  needs no key: it proves the address is a Ghost site before the key is tried.
* ``GET /ghost/api/admin/posts/?limit=1&fields=id`` -- proves the key works.
* ``POST /ghost/api/admin/posts/?source=html`` -- a new post, published or as a
  draft, its body the HTML QUILL already makes for WordPress.

**The key.** An Admin API key is ``id:secret`` (Ghost Admin, Settings,
Integrations, Add custom integration). It never travels: every request carries a
short-lived token (:func:`make_token`), a JWT signed HS256 with the
hex-decoded secret, ``kid`` the id, ``aud`` ``/admin/``, and an ``exp`` five
minutes after ``iat``, in ``Authorization: Ghost <token>``. HS256 is the
standard library's ``hmac`` -- PyJWT is not a QUILL dependency, and one
algorithm does not need one.

``Accept-Version: v5.0`` names the oldest Admin API QUILL works with; Ghost
answers newer versions to it unchanged (the docs: "the minimum version").

Every request goes through :func:`_request`, the single reviewed egress site.
HTTPS only, over a verified TLS context; plain ``http`` only for a loopback or
private-network address. Every failure is a :class:`GhostError` whose message is
one plain sentence -- Ghost's own ``errors[].message`` when it has one worth
saying; a refused key is :class:`GhostSignInExpired`.

No ``wx``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import json
import re
import ssl
import time
import urllib.error
import urllib.parse
from dataclasses import dataclass

from quill import __version__
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.publishing_sites import SiteAddressError, display_host, parse_site_address
from quill.core.safe_redirect import Request, read_capped, urlopen

__all__ = [
    "ACCEPT_VERSION",
    "KEY_REFUSED",
    "GhostError",
    "GhostPost",
    "GhostSignInExpired",
    "GhostSite",
    "create_post",
    "display_host",
    "editor_url",
    "make_token",
    "normalize_site_url",
    "parse_admin_key",
    "site_info",
    "verify_key",
]

#: The oldest Admin API version QUILL speaks; Ghost serves newer ones to it.
ACCEPT_VERSION = "v5.0"
#: The token's lifetime. Ghost refuses one that lives longer than five minutes.
TOKEN_SECONDS = 300

#: The words of a refused key's sentence, which the commands recognise after the
#: registry has turned the error into its message.
KEY_REFUSED = "no longer accepts your Admin API key"

_TIMEOUT_SECONDS = 20.0
_USER_AGENT = f"QUILL/{__version__}"
_MAX_REPLY_BYTES = 8 * 1024 * 1024
_ADMIN = "/ghost/api/admin"


class GhostError(CodedError):
    """A Ghost request failed. ``str(error)`` is the sentence to say."""

    code = "QUILL-PUBLISH-GHOST-REQUEST"

    #: The HTTP status that caused it, or 0 when none was received.
    status: int = 0


class GhostSignInExpired(GhostError):
    """The saved key was refused: sign in again."""

    code = "QUILL-PUBLISH-GHOST-EXPIRED"


@dataclass(frozen=True, slots=True)
class GhostSite:
    title: str
    url: str
    version: str
    #: Where the Admin API answered, after any redirect (a custom domain often
    #: sends it to the site's ghost.io address). Signed requests go here, so a
    #: redirect never has to carry the token.
    api_url: str


@dataclass(frozen=True, slots=True)
class GhostPost:
    id: str
    title: str
    #: The public address; for a draft, Ghost's preview address.
    url: str
    status: str


def normalize_site_url(raw: str) -> str:
    """The site's address with its path (Ghost can live in a subfolder), or raise."""
    try:
        return parse_site_address(raw, keep_path=True)
    except SiteAddressError as error:
        if error.kind == "empty":
            raise GhostError(
                "Type your Ghost site's address, such as example.com, and try again."
            ) from None
        if error.kind == "http":
            raise GhostError(
                "That address starts with http, which would send your key unprotected. "
                "Use the https address instead."
            ) from None
        if re.fullmatch(r"\s*[0-9a-fA-F]{20,40}:[0-9a-fA-F]{20,}\s*", raw or ""):
            raise GhostError(
                "That looks like your Admin API key. Paste it in the Admin API key box, "
                "and type your site's address here."
            ) from None
        raise GhostError(
            "That is not a site address QUILL can use. "
            "Type it as example.com or https://example.com and try again."
        ) from None


def parse_admin_key(raw: str) -> tuple[str, bytes]:
    """``(id, secret bytes)`` from ``id:secret``, or the sentence that says what is wrong."""
    value = (raw or "").strip()
    if not value:
        raise GhostError("Paste your Admin API key and try again.")
    key_id, sep, secret = value.partition(":")
    if not sep:
        if re.fullmatch(r"[0-9a-fA-F]{20,40}", value):
            raise GhostError(
                "That looks like a Content API key, which can only read. Paste the "
                "Admin API key from the same integration instead."
            )
        raise GhostError(
            "That is not an Admin API key. It is two codes with a colon between them; "
            "copy it from Ghost Admin, Settings, Integrations."
        )
    try:
        secret_bytes = bytes.fromhex(secret.strip())
    except ValueError:
        secret_bytes = b""
    if not key_id.strip() or not secret_bytes:
        raise GhostError(
            "That is not an Admin API key. It is two codes with a colon between them; "
            "copy it from Ghost Admin, Settings, Integrations."
        )
    return key_id.strip(), secret_bytes


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def make_token(key: str, *, now: int | None = None) -> str:
    """A five-minute Admin API token for *key*: JWT, HS256, ``aud`` ``/admin/``."""
    key_id, secret = parse_admin_key(key)
    issued = int(time.time()) if now is None else int(now)
    header = {"alg": "HS256", "kid": key_id, "typ": "JWT"}
    payload = {"iat": issued, "exp": issued + TOKEN_SECONDS, "aud": "/admin/"}
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + _b64url(json.dumps(payload, separators=(",", ":")).encode())
    )
    signature = hmac.new(secret, signing_input.encode("ascii"), hashlib.sha256).digest()
    return signing_input + "." + _b64url(signature)


def editor_url(site_url: str, post_id: str) -> str:
    """Where a draft is opened in Ghost Admin to finish and publish it."""
    return f"{site_url.rstrip('/')}/ghost/#/editor/post/{post_id}"


def site_info(site: str, *, timeout: float = _TIMEOUT_SECONDS) -> GhostSite:
    """The site's own name for itself; proves the address is a Ghost site."""
    site_url = normalize_site_url(site)
    data, final = _request("GET", site_url, "/site/", purpose="site", timeout=timeout)
    info = data.get("site")
    if not isinstance(info, dict):
        raise GhostError(_NOT_GHOST.format(host=display_host(site_url)))
    return GhostSite(
        title=str(info.get("title") or "").strip() or display_host(site_url),
        url=str(info.get("url") or site_url).strip(),
        version=str(info.get("version") or "").strip(),
        api_url=_api_root(final) or site_url,
    )


def _api_root(final_url: str) -> str:
    """``https://x.ghost.io`` for ``https://x.ghost.io/ghost/api/admin/site/``."""
    marker = _ADMIN + "/site/"
    head, sep, _tail = final_url.partition(marker)
    if not sep:
        return ""
    try:
        return normalize_site_url(head)
    except GhostError:
        return ""


def verify_key(site: str, key: str, *, timeout: float = _TIMEOUT_SECONDS) -> None:
    """Raise unless *key* may read the site's posts -- the key is right."""
    _request(
        "GET",
        normalize_site_url(site),
        "/posts/?limit=1&fields=id",
        key=key,
        purpose="sign_in",
        timeout=timeout,
    )


def create_post(
    site: str,
    key: str,
    *,
    title: str,
    html: str,
    draft: bool,
    timeout: float = _TIMEOUT_SECONDS,
) -> GhostPost:
    """Create a post from *html* (``?source=html``), published or as a draft."""
    if not html.strip():
        raise GhostError("The post is empty. Write something, then publish again.")
    site_url = normalize_site_url(site)
    post: dict[str, object] = {
        "title": title.strip() or "(Untitled)",
        "html": html,
        "status": "draft" if draft else "published",
    }
    data, _final = _request(
        "POST",
        site_url,
        "/posts/?source=html",
        key=key,
        body={"posts": [post]},
        purpose="create",
        timeout=timeout,
    )
    posts = data.get("posts")
    first = posts[0] if isinstance(posts, list) and posts and isinstance(posts[0], dict) else None
    if first is None:
        raise GhostError(_NOT_GHOST.format(host=display_host(site_url)))
    return GhostPost(
        id=str(first.get("id") or "").strip(),
        title=str(first.get("title") or title).strip(),
        url=str(first.get("url") or "").strip(),
        status=str(first.get("status") or post["status"]).strip(),
    )


# -- the one egress site ------------------------------------------------------------

_NOT_GHOST = (
    "{host} did not answer the way a Ghost site does. Check the address; on Ghost(Pro), "
    "use the API URL shown beside your key."
)


def _request(
    method: str,
    site_url: str,
    path: str,
    *,
    key: str = "",
    body: dict[str, object] | None = None,
    purpose: str,
    timeout: float = _TIMEOUT_SECONDS,
) -> tuple[dict[str, object], str]:
    """One Admin API request: a JSON object and the address that answered."""
    base = normalize_site_url(site_url)
    host = display_host(base)
    headers = {
        "Accept": "application/json",
        "Accept-Version": ACCEPT_VERSION,
        "User-Agent": _USER_AGENT,
    }
    data: bytes | None = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if key:
        token = make_token(key)
        from quill.stability.redaction import remember_secret

        remember_secret(token)
        headers["Authorization"] = f"Ghost {token}"
    request = Request(base + _ADMIN + path, data=data, headers=headers, method=method)
    context: ssl.SSLContext | None = verified_ssl_context() if base.startswith("https:") else None
    try:
        with urlopen(request, timeout=timeout, context=context) as response:
            raw = read_capped(response, _MAX_REPLY_BYTES)
            final = str(response.geturl() or request.full_url)
    except urllib.error.HTTPError as error:
        try:
            detail = read_capped(error, 64 * 1024)
        except Exception:  # noqa: BLE001 - the status alone is enough to say
            detail = b""
        failure = _http_error(error.code, host, detail, purpose=purpose)
        failure.status = error.code
        raise failure from None
    except TimeoutError:
        raise GhostError(f"{host} took too long to answer. Try again in a moment.") from None
    except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
        reason = getattr(error, "reason", error)
        if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
            raise GhostError(f"{host} took too long to answer. Try again in a moment.") from None
        raise GhostError(
            f"Could not reach {host}. Check the address and your internet connection."
        ) from None
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace")) if raw.strip() else {}
    except ValueError:
        raise GhostError(_NOT_GHOST.format(host=host)) from None
    if not isinstance(parsed, dict):
        raise GhostError(_NOT_GHOST.format(host=host))
    return parsed, final


def _ghost_message(detail: bytes) -> str:
    """The first ``errors[].message`` Ghost sent, made one short sentence."""
    try:
        data = json.loads(detail.decode("utf-8", errors="replace"))
    except ValueError:
        return ""
    errors = data.get("errors") if isinstance(data, dict) else None
    first = errors[0] if isinstance(errors, list) and errors else None
    message = str(first.get("message") or "") if isinstance(first, dict) else ""
    return re.sub(r"\s+", " ", message).strip()[:200].rstrip(". ")


def _http_error(status: int, host: str, detail: bytes, *, purpose: str) -> GhostError:
    """The sentence for an HTTP failure. ``from None`` above keeps the body out of logs."""
    said = _ghost_message(detail)
    if status == 401:
        if purpose == "sign_in":
            return GhostError(
                f"{host} did not accept that Admin API key. Copy it again from Ghost "
                "Admin, Settings, Integrations, and try again."
            )
        return GhostSignInExpired(
            f"{host} {KEY_REFUSED}. Sign in again with the key from Ghost Admin, "
            "Settings, Integrations."
        )
    if status == 403:
        return GhostError(
            f"{host} does not let this key publish posts. Check the integration in "
            "Ghost Admin, Settings, Integrations."
        )
    if status == 404:
        return GhostError(_NOT_GHOST.format(host=host))
    if status == 429:
        return GhostError(f"{host} is asking QUILL to slow down. Wait a few minutes and try again.")
    if status in (400, 422):
        if said:
            return GhostError(f"{host} turned the post down: {said}.")
        return GhostError(f"{host} turned the post down. Check the post and try again.")
    if status >= 500:
        return GhostError(f"{host} had a problem of its own (error {status}). Try again later.")
    return GhostError(f"{host} answered with error {status}. Check the address and try again.")
