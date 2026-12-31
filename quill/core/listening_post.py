"""The words of a post about what you are listening to.

**Post What's Playing to Mastodon** is one command in QUILL Player, QUILL Cast
and Quill Radio (``quill/ui/share_listening.py``). Each app knows something
different about what is playing, so each has its own sentence here; the box they
open, and everything after it, is shared.

Nothing here fetches or sends anything. The text is a suggestion: it opens in
the compose box, where the listener reads it, changes it, and presses Post or
does not. Even so, an address is only suggested when it is plainly a public web
page (:func:`public_link`). A podcast's private feed or a server at home must
not be one careless Enter away from a public post.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from quill.core.podcasts.share_links import spoken_position

__all__ = ["episode_post", "file_post", "public_link", "station_post"]

_LEAD = "Listening to "
#: Names only a home or office network answers to.
_LOCAL_SUFFIXES = (".local", ".lan", ".home", ".internal", ".localhost", ".home.arpa")


def _line(text: str) -> str:
    return " ".join(str(text or "").split())


def _finish(sentence: str, link: str = "") -> str:
    address = public_link(link)
    return f"{sentence}\n{address}" if address else sentence


def public_link(address: str) -> str:
    """*address* when it is a public web page that carries no secret, else ``""``.

    Refused: anything but http and https, a user name or password, a query
    string (where a private feed keeps its token), and a host only this network
    can reach.
    """
    text = str(address or "").strip()
    if not text or any(ch.isspace() or not ch.isprintable() for ch in text):
        return ""
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").rstrip(".").lower()
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or parts.query or "@" in parts.netloc:
        return ""
    try:
        return text if ipaddress.ip_address(host).is_global else ""
    except ValueError:
        pass  # a name, not a number
    if "." not in host or host.endswith(_LOCAL_SUFFIXES):
        return ""
    return text


def file_post(title: str, artist: str = "", album: str = "") -> str:
    """QUILL Player: "Listening to Title by Artist, from Album", or ``""``."""
    title, artist, album = _line(title), _line(artist), _line(album)
    if not title:
        return ""
    sentence = _LEAD + title
    if artist:
        sentence += f" by {artist}"
    if album and album.casefold() != title.casefold():
        sentence += f", from {album}"
    return sentence


def episode_post(episode: str, podcast: str = "", position_ms: int = 0, homepage: str = "") -> str:
    """QUILL Cast: the episode, its podcast and how far in, then the podcast's page."""
    episode, podcast = _line(episode), _line(podcast)
    if not episode:
        return ""
    sentence = _LEAD + episode
    if podcast:
        sentence += f", from {podcast}"
    if position_ms >= 1000:
        sentence += f", at {spoken_position(position_ms)}"
    return _finish(sentence, homepage)


def station_post(station: str, title: str = "", artist: str = "", homepage: str = "") -> str:
    """Quill Radio: the song and the station, or the station alone, then its page."""
    station, title, artist = _line(station), _line(title), _line(artist)
    if not station:
        return ""
    if not title or title.casefold() == station.casefold():
        return _finish(_LEAD + station, homepage)
    song = f"{title} by {artist}" if artist else title
    return _finish(f"{_LEAD}{song} on {station}", homepage)
