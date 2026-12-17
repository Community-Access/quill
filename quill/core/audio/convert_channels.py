"""The ffmpeg audio-filter fragment for a converter channel choice."""

from __future__ import annotations

__all__ = ["channel_filter"]


def channel_filter(channels: str) -> str:
    """A channel-layout-safe -af fragment for a requested channel choice.

    *channels* is a ``Channels`` value. Mono input stays audible at its
    expected level for Mono, Left and Right alike.
    """
    if channels == "mono":
        return "aformat=channel_layouts=mono"
    if channels == "left":
        return "pan=mono|c0=FL+FC"
    if channels == "right":
        return "pan=mono|c0=FR+FC"
    return ""  # keep / stereo are handled by -ac (or nothing)
