"""The Write.as API calls QUILL makes to a WriteFreely instance, and nothing else.

Five endpoints (https://developers.write.as/docs/api/), each a user action:

* ``POST /api/auth/login`` -- username and password in, an access token out.
  The password is sent once, in the body of this one request, and kept nowhere.
* ``GET /api/me/collections`` -- the blogs the account can post to.
* ``POST /api/collections/{alias}/posts`` -- publish a Markdown post to a blog.
* ``POST /api/posts`` -- with a token and no blog, an unpublished post: the
  account's Drafts.
* ``DELETE /api/auth/me`` -- end the sign-in on the server.

Every request goes through :func:`_request`, the single reviewed egress site
(``quill/tools/network_egress_entries.py``). HTTPS only, over a verified TLS
context; plain ``http`` is accepted only for a loopback or private-network
address, the rule WordPress publishing keeps. The token travels in
``Authorization: Token ...``, moved by :func:`keep_credentials_here` so a
redirect cannot carry it to another host.

Every failure is a :class:`WriteFreelyError` whose message is one plain sentence
that says what to do next; a refused or expired sign-in is the subclass
:class:`WriteFreelySignInExpired`, so a caller can ask for the password again.

No ``wx``.
"""

from __future__ import annotations

import http.client
import ipaddress
import json
import ssl
import urllib.error
import urllib.parse
from dataclasses import dataclass

from quill import __version__
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.safe_redirect import Request, read_capped, urlopen

__all__ = [
    "WRITE_AS_URL",
    "WriteFreelyCollection",
    "WriteFreelyError",
    "WriteFreelyPost",
    "WriteFreelySignInExpired",
    "display_host",
    "list_collections",
    "log_in",
    "log_out",
    "normalize_instance_url",
    "publish_post",
]

#: Write.as runs WriteFreely; typing "write.as" is the common case.
WRITE_AS_URL = "https://write.as"

_TIMEOUT_SECONDS = 20.0
_USER_AGENT = f"QUILL/{__version__}"
#: A post's reply echoes the post; a megabyte of headroom past any real one.
_MAX_REPLY_BYTES = 8 * 1024 * 1024


class WriteFreelyError(CodedError):
    """A WriteFreely request failed. ``str(error)`` is the sentence to say."""

    code = "QUILL-PUBLISH-WRITEFREELY-REQUEST"

    #: The HTTP status that caused it, or 0 when none was received.
    status: int = 0


class WriteFreelySignInExpired(WriteFreelyError):
    """The saved token was refused: sign in again."""

    code = "QUILL-PUBLISH-WRITEFREELY-EXPIRED"


@dataclass(frozen=True, slots=True)
class WriteFreelyCollection:
    """One blog the account can publish to."""

    alias: str
    title: str
    url: str


@dataclass(frozen=True, slots=True)
class WriteFreelyPost:
    """What the server said about a post it just took."""

    id: str
    slug: str
    title: str
    url: str
    #: The blog's title, or "" for a draft.
    collection_title: str
    draft: bool


def normalize_instance_url(raw: str) -> str:
    """``scheme://host[:port]`` for whatever was typed, or raise.

    ``write.as``, ``https://write.as/`` and ``https://write.as/matt/`` all give
    ``https://write.as``: the API lives at the instance's root, and a pasted
    blog address is the commonest near miss. No scheme means https. Plain http
    is refused unless the host is this computer or a private-network address.
    """
    value = (raw or "").strip()
    if not value:
        raise WriteFreelyError(
            "Type your WriteFreely instance's address, such as write.as, and try again."
        )
    if "://" not in value:
        value = "https://" + value
    parsed = urllib.parse.urlparse(value)
    scheme = parsed.scheme.lower()
    try:
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        host, port = "", None
    if scheme not in ("http", "https") or not host or " " in host:
        raise WriteFreelyError(
            f"{raw.strip()} is not an instance address QUILL can use. "
            "Type it as write.as or https://your.instance and try again."
        )
    if scheme == "http" and not _is_local_host(host):
        raise WriteFreelyError(
            "That address starts with http, which would send your password unprotected. "
            "Use the https address instead."
        )
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc += f":{port}"
    return f"{scheme}://{netloc}"


def display_host(instance_url: str) -> str:
    """``write.as`` for ``https://write.as``: how a place is named aloud."""
    return urllib.parse.urlparse(instance_url).netloc or instance_url


def log_in(
    instance_url: str, username: str, password: str, *, timeout: float = _TIMEOUT_SECONDS
) -> str:
    """Sign in and return the access token. The password is used for this call only."""
    if not username.strip():
        raise WriteFreelyError("Type your WriteFreely username and try again.")
    if not password:
        raise WriteFreelyError("Type your WriteFreely password and try again.")
    payload = _request(
        "POST",
        instance_url,
        "/api/auth/login",
        body={"alias": username.strip(), "pass": password},
        timeout=timeout,
        signing_in=True,
    )
    data = payload.get("data")
    token = str(data.get("access_token", "")).strip() if isinstance(data, dict) else ""
    if not token:
        raise WriteFreelyError(_NOT_WRITEFREELY.format(host=display_host(instance_url)))
    return token


def log_out(instance_url: str, token: str, *, timeout: float = _TIMEOUT_SECONDS) -> None:
    """End the sign-in on the server. A token it no longer knows counts as done."""
    try:
        _request("DELETE", instance_url, "/api/auth/me", token=token, timeout=timeout)
    except WriteFreelyError as error:
        # 401 or 403, or the 404 the API documents for "Token is invalid": the
        # sign-in is already gone there, which is what signing out wanted.
        if getattr(error, "status", 0) not in (401, 403, 404):
            raise


def list_collections(
    instance_url: str, token: str, *, timeout: float = _TIMEOUT_SECONDS
) -> list[WriteFreelyCollection]:
    """The account's blogs, in the order the server lists them."""
    payload = _request("GET", instance_url, "/api/me/collections", token=token, timeout=timeout)
    data = payload.get("data")
    if not isinstance(data, list):
        raise WriteFreelyError(_NOT_WRITEFREELY.format(host=display_host(instance_url)))
    blogs: list[WriteFreelyCollection] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        alias = str(item.get("alias") or "").strip()
        if not alias:
            continue
        title = str(item.get("title") or "").strip() or alias
        url = str(item.get("url") or "").strip() or f"{instance_url}/{alias}/"
        blogs.append(WriteFreelyCollection(alias=alias, title=title, url=url))
    return blogs


def publish_post(
    instance_url: str,
    token: str,
    *,
    body: str,
    title: str = "",
    collection_alias: str = "",
    timeout: float = _TIMEOUT_SECONDS,
) -> WriteFreelyPost:
    """Publish *body* (Markdown) to a blog, or with no *collection_alias* to Drafts."""
    if not body.strip():
        raise WriteFreelyError("The post is empty. Write something, then publish again.")
    fields: dict[str, object] = {"body": body}
    if title.strip():
        fields["title"] = title.strip()
    alias = collection_alias.strip()
    path = f"/api/collections/{urllib.parse.quote(alias, safe='')}/posts" if alias else "/api/posts"
    payload = _request("POST", instance_url, path, token=token, body=fields, timeout=timeout)
    data = payload.get("data")
    if not isinstance(data, dict):
        raise WriteFreelyError(_NOT_WRITEFREELY.format(host=display_host(instance_url)))
    post_id = str(data.get("id") or "").strip()
    slug = str(data.get("slug") or "").strip()
    collection = data.get("collection") if isinstance(data.get("collection"), dict) else None
    collection_title = ""
    if alias and collection is not None:
        collection_title = str(collection.get("title") or "").strip() or alias
        blog_url = str(collection.get("url") or "").strip() or f"{instance_url}/{alias}/"
        url = blog_url.rstrip("/") + "/" + (slug or post_id)
    elif alias:
        collection_title = alias
        url = f"{instance_url}/{alias}/{slug or post_id}"
    else:
        # A post with an owner and no blog is read at the instance's root by its id.
        url = f"{instance_url}/{post_id}" if post_id else ""
    return WriteFreelyPost(
        id=post_id,
        slug=slug,
        title=str(data.get("title") or title).strip(),
        url=url,
        collection_title=collection_title,
        draft=not alias,
    )


# -- the one egress site ------------------------------------------------------

_NOT_WRITEFREELY = (
    "{host} did not answer the way a WriteFreely instance does. "
    "Check the instance address and try again."
)


def _request(
    method: str,
    instance_url: str,
    path: str,
    *,
    token: str = "",
    body: dict[str, object] | None = None,
    timeout: float = _TIMEOUT_SECONDS,
    signing_in: bool = False,
) -> dict[str, object]:
    """One request to the instance; a JSON object back, or a :class:`WriteFreelyError`."""
    base = normalize_instance_url(instance_url)
    host = display_host(base)
    headers = {"Accept": "application/json", "User-Agent": _USER_AGENT}
    data: bytes | None = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Token {token}"
    request = Request(base + path, data=data, headers=headers, method=method)
    context: ssl.SSLContext | None = verified_ssl_context() if base.startswith("https:") else None
    try:
        with urlopen(request, timeout=timeout, context=context) as response:
            raw = read_capped(response, _MAX_REPLY_BYTES)
    except urllib.error.HTTPError as error:
        failure = _http_error(error.code, host, signing_in=signing_in)
        failure.status = error.code
        raise failure from None
    except TimeoutError:
        raise WriteFreelyError(f"{host} took too long to answer. Try again in a moment.") from None
    except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
        reason = getattr(error, "reason", error)
        if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
            raise WriteFreelyError(
                f"{host} took too long to answer. Try again in a moment."
            ) from None
        raise WriteFreelyError(
            f"Could not reach {host}. Check the instance address and your internet connection."
        ) from None
    if not raw.strip():
        return {}  # 204 No Content: a sign-out
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        raise WriteFreelyError(_NOT_WRITEFREELY.format(host=host)) from None
    if not isinstance(parsed, dict):
        raise WriteFreelyError(_NOT_WRITEFREELY.format(host=host))
    return parsed


def _http_error(status: int, host: str, *, signing_in: bool) -> WriteFreelyError:
    """The sentence for an HTTP failure. ``from None`` above keeps the body out of logs."""
    if signing_in:
        if status == 401:
            return WriteFreelyError(
                f"{host} did not accept that username and password. Check them and try again."
            )
        if status == 404:
            return WriteFreelyError(
                f"{host} has no account with that username. Check it and try again."
            )
        if status == 400:
            return WriteFreelyError(
                f"{host} could not read the sign-in. Check the username and password and try again."
            )
    elif status in (401, 403):
        return WriteFreelySignInExpired(
            f"Your sign-in to {host} has ended. Sign in again to continue."
        )
    if status == 429:
        return WriteFreelyError(
            f"{host} is asking QUILL to slow down. Wait a few minutes and try again."
        )
    if status == 404:
        return WriteFreelyError(
            f"{host} could not find that blog or page. Choose another blog or Drafts and try again."
        )
    if status == 410:
        return WriteFreelyError(f"{host} says that blog is no longer there. Choose another one.")
    if status == 400:
        return WriteFreelyError(
            f"{host} turned the post down as malformed. Check the post and try again."
        )
    if status >= 500:
        return WriteFreelyError(
            f"{host} had a problem of its own (error {status}). Try again later."
        )
    return WriteFreelyError(
        f"{host} answered with error {status}. Check the instance address and try again."
    )


def _is_local_host(host: str) -> bool:
    """``localhost`` or a literal loopback/private address -- never a prefix match."""
    bare = host.strip("[]").lower()
    if bare == "localhost" or bare.endswith(".localhost"):
        return True
    try:
        address = ipaddress.ip_address(bare)
    except ValueError:
        return False
    return address.is_loopback or address.is_private
