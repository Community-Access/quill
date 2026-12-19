"""What the radio player may hand to mpv, and what mpv may open after it.

C216 (#4695). Station directories already pass every address through
``url_guard.web_url``. This is the player-side half: the mpv engine
(``quill/ui/radio/mpv_radio_engine.py``) refuses any location that is not an
http(s) stream before mpv sees it, and gives ffmpeg a protocol whitelist so a
redirect, or a segment or key an HLS manifest names, cannot walk it onto
``file:``, ``smb:`` or another local or exotic protocol. Pure and wx-free.
"""

from __future__ import annotations

__all__ = [
    "PROTOCOL_WHITELIST",
    "STREAM_RECONNECT_OPTIONS",
    "is_stream_location",
    "stream_lavf_options",
    "with_whitelist",
]

#: ffmpeg-level reconnect, passed through to the demuxer as ``stream-lavf-o``.
#: (Moved here from ``mpv_radio_engine.py`` for GATE-11 with C216.)
#:
#: Without these a **single** failed read is terminal: mpv reaches EOF, the poll
#: reports ACTION_FINISHED, and a live station stops. That is the exact shape of
#: the reported KFI fault -- iHeart serves those stations as HLS with a
#: three-segment (30-second) window behind a per-listener redirect and a
#: five-second token, so one missed playlist refresh drains the buffer and the
#: audio simply runs out twenty to thirty seconds later.
#:
#: ``reconnect_streamed`` is the one that matters here: without it ffmpeg
#: refuses to reconnect a non-seekable stream, which is every live station.
#: ``reconnect_delay_max`` bounds the retry backoff so a genuinely dead server
#: still fails rather than retrying forever behind a silent player -- the
#: controller's own bounded reconnect (``live_reconnect.py``) is the layer that
#: then speaks.
STREAM_RECONNECT_OPTIONS = (
    "reconnect=1,reconnect_streamed=1,reconnect_on_network_error=1,reconnect_delay_max=30"
)

#: The only protocols ffmpeg may open for a stream. Set on the stream
#: (``stream-lavf-o``) and on the demuxer (``demuxer-lavf-o``, which governs
#: the nested opens an HLS manifest causes).
PROTOCOL_WHITELIST = "protocol_whitelist=[http,https,tcp,tls,crypto,httpproxy]"

_STREAM_SCHEMES = ("http://", "https://")


def with_whitelist(options: str) -> str:
    """*options* (an mpv key=value list, possibly empty) plus the whitelist."""
    return f"{options},{PROTOCOL_WHITELIST}" if options else PROTOCOL_WHITELIST


def stream_lavf_options(reconnect: bool) -> str:
    """The per-load ``stream-lavf-o``: always the whitelist, reconnect when wanted."""
    return with_whitelist(STREAM_RECONNECT_OPTIONS if reconnect else "")


def is_stream_location(path: str) -> bool:
    """True for an http(s) address, or a local drive path the app itself chose.

    Refused: every other scheme (``file:``, ``smb:``, ``data:``, mpv's own
    ``memory://`` / ``lavf://`` / ``subfile,`` forms, ffmpeg's ``concat:``),
    UNC and protocol-relative paths, and a non-ASCII look-alike scheme.
    """
    text = (path or "").strip()
    if not text:
        return False
    if text.lower().startswith(_STREAM_SCHEMES):
        return True
    # A drive path ("C:\\...", "C:/...") is a file on this computer, opened by
    # mpv's own stream layer -- never something a remote playlist can name.
    return (
        len(text) > 3
        and text[0].isascii()
        and text[0].isalpha()
        and text[1] == ":"
        and text[2] in "\\/"
    )
