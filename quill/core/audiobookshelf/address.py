"""What an Audiobookshelf address is, and whether it may be plain http.

The listener types an address; this module turns it into a base URL and
decides how it may be reached. The rules, in order:

1. **HTTPS is the default.** ``abs.example.org`` means
   ``https://abs.example.org``. A path stays: a reverse proxy commonly serves
   Audiobookshelf at ``https://example.org/audiobookshelf``, and every API call
   must keep that prefix.
2. **HTTPS to any address works**, public or private, with no extra step.
3. **Plain http only on the listener's own network**: a loopback or private
   address, a link-local one, a Tailscale/CGNAT address (100.64.0.0/10), an
   IPv6 unique-local one (fc00::/7), or a name that can only be local --
   ``localhost``, a single-label name, or one ending ``.local``, ``.lan``,
   ``.home.arpa``, ``.internal`` or ``.ts.net`` (Tailscale's MagicDNS). Even
   then the listener is warned once that the password and token travel
   unencrypted across that network.
4. **Plain http to a public address is refused**, because the password and
   the token would cross the internet unencrypted.

A host name is judged by its *name*, never by resolving it: a DNS answer can
change between the check and the connection, and the check would itself be a
network call made before the listener pressed anything.

wx-free, network-free, strict-typed, pure.
"""

from __future__ import annotations

import ipaddress
import urllib.parse
from dataclasses import dataclass

__all__ = [
    "LOCAL_SUFFIXES",
    "PLAIN_HTTP_PUBLIC_REFUSAL",
    "ServerAddress",
    "host_is_private",
    "join",
    "parse_address",
    "signed_url",
]

#: Name endings that only ever mean "on my own network" (or my tailnet).
LOCAL_SUFFIXES: tuple[str, ...] = (
    ".local",
    ".lan",
    ".home",
    ".home.arpa",
    ".internal",
    ".localdomain",
    ".ts.net",
)

#: Tailscale (and carrier-grade NAT) hands out addresses here. Python does not
#: count it as private, but nothing in it is reachable from the public internet.
_CGNAT = ipaddress.ip_network("100.64.0.0/10")

#: Said when plain http is aimed at a public address. Plain words, a reason,
#: and the way forward -- the same text the user guide uses.
PLAIN_HTTP_PUBLIC_REFUSAL = (
    "Plain http is only allowed on your own network. Your password and token "
    "would cross the internet unencrypted. Audiobookshelf can be reached over "
    "HTTPS with a reverse proxy or Tailscale; see your server's documentation."
)


@dataclass(frozen=True, slots=True)
class ServerAddress:
    """A parsed server address: scheme, host, port and path prefix."""

    scheme: str
    host: str
    port: int
    #: The reverse proxy's path, without a trailing slash ("" at the root).
    prefix: str = ""
    #: True when the name is not local by its spelling but resolved only to
    #: private addresses when the listener connected (split-horizon home DNS).
    local_by_dns: bool = False

    @property
    def is_https(self) -> bool:
        return self.scheme == "https"

    @property
    def is_private(self) -> bool:
        return self.local_by_dns or host_is_private(self.host)

    @property
    def base_url(self) -> str:
        """``scheme://host[:port]/prefix`` -- the port only when not the default."""
        default = 443 if self.is_https else 80
        host = f"[{self.host}]" if ":" in self.host else self.host
        netloc = host if self.port == default else f"{host}:{self.port}"
        return f"{self.scheme}://{netloc}{self.prefix}"

    @property
    def plain_http_refused(self) -> bool:
        """True for plain http to a public address: never allowed."""
        return not self.is_https and not self.is_private

    @property
    def needs_plain_http_warning(self) -> bool:
        """True for plain http on the listener's own network: allowed, after a warning."""
        return not self.is_https and self.is_private

    def with_scheme(self, scheme: str) -> ServerAddress:
        """The same host and path over *scheme* (an http-to-https upgrade)."""
        port = self.port
        if self.scheme == "http" and scheme == "https" and port == 80:
            port = 443
        return ServerAddress(scheme, self.host, port, self.prefix, self.local_by_dns)


def host_is_private(host: str) -> bool:
    """Whether *host* can only be on the listener's own network (pure, no DNS)."""
    name = host.strip().strip("[]").rstrip(".").lower()
    if not name:
        return False
    try:
        address = ipaddress.ip_address(name.split("%", 1)[0])
    except ValueError:
        address = None
    if address is not None:
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
            address = address.ipv4_mapped
        if isinstance(address, ipaddress.IPv4Address) and address in _CGNAT:
            return True
        return bool(address.is_loopback or address.is_private or address.is_link_local)
    if name == "localhost" or name.endswith(".localhost"):
        return True
    if "." not in name:
        return True  # a single-label name only resolves inside a network
    return name.endswith(LOCAL_SUFFIXES)


def parse_address(text: str) -> ServerAddress | None:
    """Turn what the listener typed into a :class:`ServerAddress`, or ``None``.

    ``None`` means the text is not an address at all (empty, a scheme other
    than http or https, credentials in the address, no host). It does not judge
    plain http -- :attr:`ServerAddress.plain_http_refused` does that.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    if "://" not in raw:
        raw = "https://" + raw
    try:
        parts = urllib.parse.urlsplit(raw)
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        return None
    if parts.username or parts.password:
        return None  # a password in an address ends up in history and logs
    host = (parts.hostname or "").lower()
    if not host or any(ch.isspace() for ch in host):
        return None
    prefix = parts.path.rstrip("/")
    # A pasted link to the web app's own pages is still the server.
    for tail in ("/login", "/api"):
        if prefix.lower().endswith(tail):
            prefix = prefix[: -len(tail)]
    if "/library/" in prefix.lower():
        prefix = prefix[: prefix.lower().index("/library/")]
    if prefix.lower().endswith("/library"):
        prefix = prefix[: -len("/library")]
    return ServerAddress(scheme, host, port or (443 if scheme == "https" else 80), prefix)


def join(base_url: str, path: str, query: dict[str, str] | None = None) -> str:
    """*base_url* plus an API *path*, keeping the reverse proxy's prefix (pure)."""
    url = base_url.rstrip("/") + "/" + path.lstrip("/")
    if query:
        url += "?" + urllib.parse.urlencode(query)
    return url


def signed_url(address: ServerAddress, content_url: str, token: str) -> str:
    """*content_url* made absolute under *address*, plus ``token=`` when given (pure)."""
    path = content_url if content_url.startswith("/") else "/" + content_url
    prefix = address.prefix
    if prefix and path.startswith(prefix + "/"):
        path = path[len(prefix) :]  # the server already included the proxy's path
    quoted = urllib.parse.quote(path, safe="/%?=&")
    url = join(address.base_url, quoted)
    if token:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode({"token": token})
    return url
