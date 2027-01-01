"""Which podcast addresses may go into the plain, readable sync file.

The plain ``listening-places/1`` file can be opened by anybody who can see the
folder. Some paid feeds put the listener's own key in the *path* of the address
(``.../feed/eyJabc.../show.rss``), where a list of query names never finds it,
so writing that address down gives the feed away.

Two answers, because they have different costs:

* :func:`is_private` -- certain: a sign-in, or a key in a named query field.
  Nothing about the podcast is shared at all.
* :func:`looks_private` -- a judgement about the address. The podcast's
  *address* stays out of the file and its places still travel, since a place is
  only a hashed id. The listener can say "share it anyway"
  (``SubscriptionPolicy.share_anyway``).

It errs towards keeping an address back: a podcast that has to be allowed once
costs a moment, and a leaked key cannot be called back. Hosts that give every
public show a long random id are listed, so ordinary podcasts pass.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import ipaddress
import re
from functools import lru_cache
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

__all__ = ["is_private", "looks_private", "shareable_address", "without_sign_in"]

#: Query parameters that make an address a key rather than an address.
_TOKEN_KEYS = frozenset({
    "token",
    "auth",
    "key",
    "apikey",
    "api_key",
    "access_token",
    "secret",
    "sig",
    "signature",
    "password",
    "pass",
    "uid",
})
#: More names that usually carry a person or a key, without being certain.
_LIKELY_KEYS = frozenset({
    "t",
    "k",
    "hash",
    "hmac",
    "member",
    "member_id",
    "user",
    "user_id",
    "username",
    "email",
    "login",
    "session",
    "sid",
    "code",
    "access",
    "subscriber",
    "pw",
})
_KEY_WORDS = ("token", "auth", "secret", "passw", "signature", "apikey", "credential")

#: Hosts whose feeds are, by design, one address per paying listener.
_PAID_HOSTS = (
    "patreon.com",
    "supportingcast.fm",
    "supercast.com",
    "supercast.tech",
    "memberful.com",
    "glow.fm",
    "subscribers.transistor.fm",
)
#: Hosts that give public shows long random ids, so an id there is not a key.
_PUBLIC_HOSTS = (
    "omnycontent.com",
    "omny.fm",
    "acast.com",
    "megaphone.fm",
    "simplecast.com",
    "art19.com",
    "anchor.fm",
    "audioboom.com",
    "buzzsprout.com",
    "captivate.fm",
    "feedburner.com",
    "fireside.fm",
    "libsyn.com",
    "npr.org",
    "podbean.com",
    "podigee.io",
    "rss.com",
    "soundcloud.com",
    "spreaker.com",
    "transistor.fm",
    "youtube.com",
)
_LOCAL_ENDINGS = (".local", ".internal", ".home.arpa", ".lan", ".localhost")
_PRIVATE_WORDS = frozenset({"private", "premium", "members", "subscriber", "subscribers"})
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
_SPLIT = re.compile(r"[-_.~=+]")


def is_private(show: Any) -> bool:
    """A feed with a sign-in, or a key in its address (sync.md 6.7)."""
    url = str(getattr(show, "feed_url", "") or "")
    if getattr(show, "public_collection_only", False):
        return True  # restricted collection shows must never become ordinary remote subscriptions
    if str(getattr(show, "feed_username", "") or "").strip():
        return True
    parts = urlsplit(url)
    if parts.username or parts.password:
        return True
    return any(name.lower() in _TOKEN_KEYS for name, _value in parse_qsl(parts.query))


def without_sign_in(url: str) -> str:
    """The address without any sign-in in it, whatever else is true."""
    parts = urlsplit(url.strip())
    netloc = parts.hostname or ""
    if parts.port is not None:
        netloc += f":{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def _on(host: str, names: tuple[str, ...]) -> bool:
    return any(host == name or host.endswith("." + name) for name in names)


def _runs(text: str) -> int:
    """How many times *text* changes between letters and digits."""
    kinds = [char.isdigit() for char in text if char.isalnum()]
    return sum(1 for before, after in zip(kinds, kinds[1:], strict=False) if before != after)


def _looks_random(piece: str) -> bool:
    """Whether one part of an address reads as a key rather than as words."""
    if "@" in piece or _UUID.search(piece):
        return True
    for chunk in [*_SPLIT.split(piece), piece]:
        if len(chunk) < 16 or not any(c.isdigit() for c in chunk):
            continue
        if not any(c.isalpha() for c in chunk):
            continue  # digits only: a show number
        if re.fullmatch(r"[0-9a-fA-F]+", chunk) or _runs(chunk) >= 6:
            return True
        plain = chunk.isalnum()
        if plain and any(c.isupper() for c in chunk) and any(c.islower() for c in chunk):
            return True
        if plain and _runs(chunk) >= 3:
            return True
    return False


@lru_cache(maxsize=8192)
def looks_private(url: str) -> bool:
    """Whether *url* may be one listener's own address, or one inside a home."""
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").lower().rstrip(".")
        named = bool(parts.username or parts.password)
    except ValueError:
        return True
    if named or parts.fragment or not host or "." not in host or host.endswith(_LOCAL_ENDINGS):
        return True
    try:
        ipaddress.ip_address(host)
        return True  # a numbered address is somebody's own server
    except ValueError:
        pass
    if _on(host, _PAID_HOSTS) or _PRIVATE_WORDS & set(host.split(".")[:-2]):
        return True
    pieces = [piece for piece in parts.path.split("/") if piece]
    if _PRIVATE_WORDS & {piece.lower() for piece in pieces[:-1]}:
        return True
    query = parse_qsl(parts.query, keep_blank_values=True)
    for name, _value in query:
        low = name.lower()
        if low in _TOKEN_KEYS or low in _LIKELY_KEYS or any(word in low for word in _KEY_WORDS):
            return True
    if _on(host, _PUBLIC_HOSTS):
        return False
    return any(_looks_random(piece) for piece in [*pieces, *(value for _name, value in query)])


def shareable_address(url: str) -> str:
    """*url* when it may be written down in the plain file, or ``""``."""
    return "" if looks_private(url) else url
