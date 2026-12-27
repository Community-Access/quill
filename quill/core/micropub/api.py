"""The Micropub and IndieAuth requests QUILL makes, and nothing else.

Each is a user action (Micropub: https://www.w3.org/TR/micropub/; IndieAuth:
https://indieauth.spec.indieweb.org/):

* ``GET <site>`` -- discovery: the ``micropub``, ``authorization_endpoint``,
  ``token_endpoint`` and ``indieauth-metadata`` links, from the ``Link``
  headers or the page's ``<link rel>`` elements; and ``GET <metadata>`` when
  the site names an IndieAuth metadata document instead.
* ``GET <micropub>?q=config`` -- the media endpoint and the destinations (the
  blogs Micro.blog lets one account post to). It also proves the token works.
* ``POST <micropub>`` -- a new post, as JSON (an ``h-entry``). The post's
  address comes back in the ``Location`` header of the 201 or 202.
* ``GET <micropub>?q=source`` -- after a draft only: did the server keep it as
  a draft, or publish it anyway?
* ``POST <token endpoint>`` -- the browser sign-in's last step: the one-time
  code and its PKCE verifier for a token.

Every request goes through :func:`_request`, the single reviewed egress site
(``quill/tools/network_egress_entries_wordpress.py``). HTTPS only, over a
verified TLS context; plain ``http`` only for a loopback or private-network
address. The token travels in ``Authorization: Bearer ...``, which
:mod:`quill.core.safe_redirect` keeps off a redirect to another host.

**Content.** Micro.blog takes Markdown in ``content``, so a post to Micro.blog
is sent as Markdown text; every other site gets HTML (``{"html": ...}``), the
one form the Recommendation guarantees a server understands.

Every failure is a :class:`MicropubError` whose message is one plain sentence;
a refused token is :class:`MicropubSignInExpired`, so a caller can ask again.

No ``wx``.
"""

from __future__ import annotations

import http.client
import json
import re
import ssl
import urllib.error
import urllib.parse
from dataclasses import dataclass
from html.parser import HTMLParser

from quill import __version__
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.publishing_sites import SiteAddressError, display_host, parse_site_address
from quill.core.safe_redirect import Request, read_capped, urlopen

__all__ = [
    "MICRO_BLOG_ENDPOINT",
    "MicropubConfig",
    "MicropubDestination",
    "MicropubEndpoints",
    "MicropubError",
    "MicropubPost",
    "MicropubSignInExpired",
    "create_post",
    "discover",
    "display_host",
    "exchange_code",
    "get_config",
    "is_micro_blog",
    "normalize_site_url",
    "parse_link_header",
]

#: Micro.blog's own endpoint, where its app tokens (Account, App tokens) work.
MICRO_BLOG_ENDPOINT = "https://micro.blog/micropub"

_TIMEOUT_SECONDS = 20.0
_USER_AGENT = f"QUILL/{__version__}"
#: A site's home page is read for its links; a few megabytes is any real one.
_MAX_REPLY_BYTES = 4 * 1024 * 1024

#: The words of a refused token's sentence, which the commands recognise after
#: the registry has turned the error into its message.
TOKEN_REFUSED = "did not accept your token"

_RELS = ("micropub", "authorization_endpoint", "token_endpoint", "indieauth-metadata")


class MicropubError(CodedError):
    """A Micropub request failed. ``str(error)`` is the sentence to say."""

    code = "QUILL-PUBLISH-MICROPUB-REQUEST"

    #: The HTTP status that caused it, or 0 when none was received.
    status: int = 0


class MicropubSignInExpired(MicropubError):
    """The saved token was refused: sign in again."""

    code = "QUILL-PUBLISH-MICROPUB-EXPIRED"


@dataclass(frozen=True, slots=True)
class MicropubEndpoints:
    """What a site said about where to post and how to sign in."""

    micropub: str
    authorization: str = ""
    token: str = ""


@dataclass(frozen=True, slots=True)
class MicropubDestination:
    """One place the account can post to (Micro.blog: one of its blogs)."""

    uid: str
    name: str


@dataclass(frozen=True, slots=True)
class MicropubConfig:
    """The endpoint's ``q=config`` answer, as far as QUILL uses it."""

    media_endpoint: str
    destinations: tuple[MicropubDestination, ...]
    #: True when the config lists ``draft`` among its post statuses, False when
    #: it lists statuses without it, None when it says nothing about them.
    drafts_supported: bool | None


@dataclass(frozen=True, slots=True)
class MicropubPost:
    """What the server said about a post it just took."""

    url: str
    draft_requested: bool
    #: For a draft: True when the server published it anyway, False when it
    #: kept it as a draft, None when it would not say.
    published_anyway: bool | None


def normalize_site_url(raw: str) -> str:
    """The site's address with its path, ``https`` when none was typed, or raise."""
    try:
        return parse_site_address(raw, keep_path=True)
    except SiteAddressError as error:
        if error.kind == "empty":
            raise MicropubError(
                "Type your site's address, such as micro.blog or example.com, and try again."
            ) from None
        if error.kind == "http":
            raise MicropubError(
                "That address starts with http, which would send your token unprotected. "
                "Use the https address instead."
            ) from None
        raise MicropubError(
            f"{(raw or '').strip()} is not a site address QUILL can use. "
            "Type it as example.com or https://example.com and try again."
        ) from None


def is_micro_blog(endpoint: str) -> bool:
    """True for Micro.blog's endpoint, which takes Markdown and has destinations."""
    host = urllib.parse.urlparse(endpoint).hostname or ""
    return host.lower() == "micro.blog"


# -- discovery ------------------------------------------------------------------


def parse_link_header(value: str) -> dict[str, str]:
    """``rel -> URL`` for the rels QUILL looks for, from one ``Link`` header value.

    ``<https://a/micropub>; rel="micropub", <...>; rel="authorization_endpoint
    token_endpoint"`` -- a rel may list several names, and the first link for
    each name wins, as the IndieAuth spec says.
    """
    found: dict[str, str] = {}
    for match in re.finditer(r"<([^>]*)>([^,<]*)", value or ""):
        target, params = match.group(1).strip(), match.group(2)
        rel = re.search(r"""rel\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s;,]+))""", params, re.I)
        if not rel:
            continue
        names = (rel.group(1) or rel.group(2) or rel.group(3) or "").lower().split()
        for name in names:
            if name in _RELS and name not in found:
                found[name] = target
    return found


class _LinkFinder(HTMLParser):
    """The first ``<link rel=...>`` (or ``<a rel=...>``) for each rel QUILL looks for."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in ("link", "a"):
            return
        values = {key.lower(): (value or "") for key, value in attrs}
        href = values.get("href", "").strip()
        if not href:
            return
        for name in values.get("rel", "").lower().split():
            if name in _RELS and name not in self.found:
                self.found[name] = href

    handle_startendtag = handle_starttag


def discover(site: str, *, timeout: float = _TIMEOUT_SECONDS) -> MicropubEndpoints:
    """Find the site's Micropub endpoint and, when it names them, its sign-in ones.

    ``micro.blog`` itself needs no request: its endpoint is known. Headers win
    over the page, as the specs say; relative links resolve against the address
    the page was finally served from.
    """
    site_url = normalize_site_url(site)
    host = display_host(site_url)
    if host.lower() == "micro.blog":
        return MicropubEndpoints(
            micropub=MICRO_BLOG_ENDPOINT,
            authorization="https://micro.blog/indieauth/auth",
            token="https://micro.blog/indieauth/token",
        )
    reply = _request("GET", site_url, accept="text/html", purpose="discover", timeout=timeout)
    links: dict[str, str] = {}
    for header in reply.links:
        for name, target in parse_link_header(header).items():
            links.setdefault(name, target)
    if "html" in reply.content_type or not reply.content_type:
        finder = _LinkFinder()
        try:
            finder.feed(reply.body.decode("utf-8", errors="replace"))
        except Exception:  # noqa: BLE001 - a broken page still has its headers
            pass
        for name, target in finder.found.items():
            links.setdefault(name, target)
    resolved = {name: urllib.parse.urljoin(reply.url, target) for name, target in links.items()}
    authorization = resolved.get("authorization_endpoint", "")
    token = resolved.get("token_endpoint", "")
    metadata = resolved.get("indieauth-metadata", "")
    if metadata and not (authorization and token):
        try:
            meta = _request("GET", metadata, purpose="discover", timeout=timeout).json()
        except MicropubError:
            meta = {}
        authorization = authorization or str(meta.get("authorization_endpoint") or "")
        token = token or str(meta.get("token_endpoint") or "")
    micropub = resolved.get("micropub", "")
    if not micropub:
        raise MicropubError(
            f"{host} does not name a Micropub endpoint, so QUILL cannot post there. "
            "Check the address, or turn on Micropub in your site's settings."
        )
    return MicropubEndpoints(micropub=micropub, authorization=authorization, token=token)


# -- config, posting ------------------------------------------------------------


def get_config(endpoint: str, token: str, *, timeout: float = _TIMEOUT_SECONDS) -> MicropubConfig:
    """``q=config``: the destinations to choose from, and whether drafts are known."""
    reply = _request(
        "GET",
        _with_query(endpoint, {"q": "config"}),
        token=token,
        purpose="config",
        timeout=timeout,
    )
    data = reply.json() if reply.body.strip() else {}
    destinations: list[MicropubDestination] = []
    raw = data.get("destination")
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        uid = str(item.get("uid") or "").strip()
        if uid:
            name = str(item.get("name") or "").strip() or display_host(uid) or uid
            destinations.append(MicropubDestination(uid=uid, name=name))
    statuses = data.get("post-status")
    drafts: bool | None = None
    if isinstance(statuses, list) and statuses:
        drafts = "draft" in {str(s).strip().lower() for s in statuses}
    return MicropubConfig(
        media_endpoint=str(data.get("media-endpoint") or "").strip(),
        destinations=tuple(destinations),
        drafts_supported=drafts,
    )


def create_post(
    endpoint: str,
    token: str,
    *,
    content: str,
    title: str = "",
    content_format: str = "html",
    destination: str = "",
    draft: bool = False,
    timeout: float = _TIMEOUT_SECONDS,
) -> MicropubPost:
    """Create an ``h-entry``; its address comes from the reply's ``Location``.

    *content_format* ``markdown`` sends the text as it is (Micro.blog);
    anything else sends ``{"html": content}``.
    """
    if not content.strip():
        raise MicropubError("The post is empty. Write something, then publish again.")
    properties: dict[str, object] = {
        "content": [content] if content_format == "markdown" else [{"html": content}],
    }
    if title.strip():
        properties["name"] = [title.strip()]
    if draft:
        properties["post-status"] = ["draft"]
    if destination.strip():
        properties["mp-destination"] = [destination.strip()]
    reply = _request(
        "POST",
        endpoint,
        token=token,
        body={"type": ["h-entry"], "properties": properties},
        purpose="create",
        timeout=timeout,
    )
    url = reply.location
    if url:
        url = urllib.parse.urljoin(reply.url, url)
    published_anyway: bool | None = None
    if draft and url:
        published_anyway = _published_anyway(endpoint, token, url, timeout=timeout)
    return MicropubPost(url=url, draft_requested=draft, published_anyway=published_anyway)


def _published_anyway(endpoint: str, token: str, url: str, *, timeout: float) -> bool | None:
    """Ask the source of a just-made draft for its status; None when it will not say."""
    try:
        reply = _request(
            "GET",
            _with_query(endpoint, {"q": "source", "url": url, "properties[]": "post-status"}),
            token=token,
            purpose="source",
            timeout=timeout,
        )
        properties = reply.json().get("properties")
    except MicropubError:
        return None
    if not isinstance(properties, dict):
        return None
    status = properties.get("post-status")
    values = {str(v).strip().lower() for v in status} if isinstance(status, list) else set()
    if "draft" in values:
        return False
    if "published" in values:
        return True
    return None


def exchange_code(
    token_endpoint: str,
    *,
    code: str,
    client_id: str,
    redirect_uri: str,
    code_verifier: str,
    timeout: float = _TIMEOUT_SECONDS,
) -> tuple[str, str]:
    """The browser sign-in's last step: ``(access token, me)`` for the one-time code."""
    reply = _request(
        "POST",
        token_endpoint,
        form={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
        },
        purpose="token",
        timeout=timeout,
    )
    data = reply.json()
    token = str(data.get("access_token") or "").strip()
    if not token:
        raise MicropubError(
            f"{display_host(token_endpoint)} did not give QUILL a token. "
            "Try signing in again, or paste an app token instead."
        )
    return token, str(data.get("me") or "").strip()


def _with_query(url: str, params: dict[str, str]) -> str:
    joiner = "&" if urllib.parse.urlparse(url).query else "?"
    return url + joiner + urllib.parse.urlencode(params)


# -- the one egress site ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Reply:
    status: int
    url: str
    body: bytes
    content_type: str
    location: str
    links: tuple[str, ...]

    def json(self) -> dict[str, object]:
        try:
            parsed = json.loads(self.body.decode("utf-8", errors="replace"))
        except ValueError:
            raise MicropubError(_NOT_MICROPUB.format(host=display_host(self.url))) from None
        if not isinstance(parsed, dict):
            raise MicropubError(_NOT_MICROPUB.format(host=display_host(self.url)))
        return parsed


_NOT_MICROPUB = (
    "{host} did not answer the way a Micropub site does. Check the address and try again."
)


def _request(
    method: str,
    url: str,
    *,
    token: str = "",
    body: dict[str, object] | None = None,
    form: dict[str, str] | None = None,
    accept: str = "application/json",
    purpose: str,
    timeout: float = _TIMEOUT_SECONDS,
) -> _Reply:
    """One request; the reply, or a :class:`MicropubError` with the sentence to say."""
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc or url
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise MicropubError(_NOT_MICROPUB.format(host=host))
    if parsed.scheme == "http":
        # The rule normalize_site_url keeps, for every discovered endpoint too.
        normalize_site_url(f"http://{parsed.netloc}")
    headers = {"Accept": accept, "User-Agent": _USER_AGENT}
    data: bytes | None = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, data=data, headers=headers, method=method)
    context: ssl.SSLContext | None = verified_ssl_context() if parsed.scheme == "https" else None
    try:
        with urlopen(request, timeout=timeout, context=context) as response:
            raw = read_capped(response, _MAX_REPLY_BYTES)
            return _Reply(
                status=int(getattr(response, "status", 200) or 200),
                url=str(response.geturl() or url),
                body=raw,
                content_type=str(response.headers.get("Content-Type") or "").lower(),
                location=str(response.headers.get("Location") or "").strip(),
                links=tuple(response.headers.get_all("Link") or ()),
            )
    except urllib.error.HTTPError as error:
        try:
            detail = read_capped(error, 64 * 1024)
        except Exception:  # noqa: BLE001 - the status alone is enough to say
            detail = b""
        failure = _http_error(error.code, host, detail, purpose=purpose)
        failure.status = error.code
        raise failure from None
    except TimeoutError:
        raise MicropubError(f"{host} took too long to answer. Try again in a moment.") from None
    except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
        reason = getattr(error, "reason", error)
        if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
            raise MicropubError(f"{host} took too long to answer. Try again in a moment.") from None
        raise MicropubError(
            f"Could not reach {host}. Check the address and your internet connection."
        ) from None


def _error_code(detail: bytes) -> tuple[str, str]:
    """``(error, error_description)`` from a Micropub or OAuth error body."""
    try:
        data = json.loads(detail.decode("utf-8", errors="replace"))
    except ValueError:
        return "", ""
    if not isinstance(data, dict):
        return "", ""
    return (
        str(data.get("error") or "").strip().lower(),
        str(data.get("error_description") or "").strip(),
    )


def _http_error(status: int, host: str, detail: bytes, *, purpose: str) -> MicropubError:
    """The sentence for an HTTP failure. ``from None`` above keeps the body out of logs."""
    error, description = _error_code(detail)
    if purpose == "token":
        return MicropubError(
            f"{host} did not finish the sign-in. Try again, or paste an app token instead."
        )
    if error == "insufficient_scope":
        return MicropubError(
            f"Your sign-in to {host} is not allowed to create posts. Sign out, then sign "
            "in again with a token that can create posts."
        )
    if status == 401 or error in ("unauthorized", "invalid_token"):
        if purpose == "discover":
            return MicropubError(
                f"{host} asks for a password to see the site. QUILL cannot read it."
            )
        return MicropubSignInExpired(f"{host} {TOKEN_REFUSED}. Sign in again with a new one.")
    if status == 403 or error == "forbidden":
        return MicropubError(
            f"{host} will not let this sign-in create posts. Check the token's permissions "
            "and sign in again."
        )
    if status == 404:
        if purpose == "discover":
            return MicropubError(f"{host} has no page at that address. Check it and try again.")
        return MicropubError(_NOT_MICROPUB.format(host=host))
    if status == 429:
        return MicropubError(
            f"{host} is asking QUILL to slow down. Wait a few minutes and try again."
        )
    if status == 400 or error == "invalid_request":
        said = re.sub(r"\s+", " ", description)[:200].rstrip(". ")
        if said:
            return MicropubError(f"{host} turned the post down: {said}.")
        return MicropubError(f"{host} turned the post down. Check the post and try again.")
    if status >= 500:
        return MicropubError(f"{host} had a problem of its own (error {status}). Try again later.")
    return MicropubError(f"{host} answered with error {status}. Check the address and try again.")
