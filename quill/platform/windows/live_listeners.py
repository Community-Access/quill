"""Who is listening: ask each live server's public statistics page (drop.md G10).

One GET per server of the show, to the statistics page the server itself
publishes for anyone (``quill.core.streaming_listeners``). No password, login
or cookie is ever sent, and only when the presenter asks.
"""

from __future__ import annotations

from quill.core.streaming import StreamSettings
from quill.core.streaming_listeners import (
    ListenerCount,
    listeners_url,
    parse_icecast_status,
    parse_shoutcast_seven,
)

__all__ = ["fetch_listeners"]

#: SHOUTcast v1 answers ``7.html`` only to a browser-like agent; nothing about
#: the person is in it.
_AGENT = "Mozilla/5.0 (compatible; QUILL)"


def fetch_listeners(
    target: StreamSettings, name: str = "", *, timeout: float = 10.0
) -> ListenerCount:
    """This server's listener count, or the plain reason it could not be read."""
    from urllib.error import URLError
    from urllib.request import Request, urlopen

    from quill.core.net import context_for

    url = listeners_url(target)
    try:
        request = Request(url, headers={"User-Agent": _AGENT})
        with urlopen(request, timeout=timeout, context=context_for(url)) as answer:
            text = answer.read(1_000_000).decode("utf-8", "replace")
    except (URLError, OSError) as error:
        return ListenerCount(name, None, f"the statistics page could not be read ({error}).")
    if target.kind == "icecast":
        count = parse_icecast_status(text, target.mount)
        if count is None:
            return ListenerCount(name, None, f"its statistics do not list {target.mount}.")
    else:
        count = parse_shoutcast_seven(text)
        if count is None:
            return ListenerCount(name, None, "its statistics page is not available.")
    return ListenerCount(name, count)
