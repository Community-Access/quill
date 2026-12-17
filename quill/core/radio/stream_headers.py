"""Per-host HTTP headers a stream needs before its server will answer.

ccMixter's content host answers 403 to any request without a Referer from
ccmixter.org (measured 2026-08-16: same URL, same client -- 403 bare, 206
with the header). The browse row was honest, the URL was right, and playback
still failed silently, because neither mpv nor ffmpeg sends a Referer unless
told to. This module is the one place that knowledge lives; the playback
engine and the recorder both ask it per URL.

Empty string means "send nothing", which is every other host. wx-free.
"""

from __future__ import annotations

from urllib.parse import urlparse


def referrer_for(url: str) -> str:
    """The Referer header *url* needs, or "" for none."""
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""
    if host == "ccmixter.org" or host.endswith(".ccmixter.org"):
        return "https://ccmixter.org/"
    return ""


#: Hosts whose streams must NOT get ffmpeg's streamed-reconnect options.
#: YouTube serves a live stream as an HLS playlist of five-second segments
#: from googlevideo.com. With ``reconnect_streamed=1`` ffmpeg treats the normal
#: end of every segment as a dropped connection ("Will reconnect at ...
#: error=End of file") and waits 0, 1, 3, 7 and 15 seconds before giving up on
#: it: about 26 seconds of buffering for each five seconds of sound. Reported
#: 2026-12-08 on the Sight Tech Global live stream ("the buffering period is
#: longer than the period for which the stream actually plays"), reproduced
#: with libmpv: 3 stalls of 20 to 30 s in 90 s with the options, none without.
#: iHeart's HLS (the KFI fault the options were added for) is not on this
#: list and keeps them.
_NO_STREAMED_RECONNECT = ("googlevideo.com", "youtube.com")


def wants_streamed_reconnect(url: str) -> bool:
    """Whether ffmpeg's reconnect-a-live-stream options suit *url*'s host."""
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return True
    return not any(host == h or host.endswith("." + h) for h in _NO_STREAMED_RECONNECT)
