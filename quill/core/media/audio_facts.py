"""Bit rate, sample rate and channels of an audio file, for File Info and Mono.

Winamp's JAWS scripts read these out as track information; QUILL Player shows
them in File Info (Alt+3) and uses the channel count to warn that Balance does
nothing on a mono recording. Read from the file with mutagen, which the family
already uses for tags, so it works on either engine and never plays anything.
An address, an unknown format or an unreadable file gives no facts, and the
caller leaves those lines out rather than guessing.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AudioFacts:
    """What the file says about its sound; 0 where it does not say."""

    bitrate_bps: int = 0
    sample_rate_hz: int = 0
    channels: int = 0

    @property
    def is_mono(self) -> bool:
        return self.channels == 1


def read_audio_facts(path: Path | str | None) -> AudioFacts:
    """The facts of the file at *path*, or an empty :class:`AudioFacts`."""
    if not path:
        return AudioFacts()
    try:
        import mutagen

        media = mutagen.File(str(path))
        info = getattr(media, "info", None)
    except Exception:  # noqa: BLE001 - an unreadable file simply has no facts
        return AudioFacts()
    if info is None:
        return AudioFacts()
    return AudioFacts(
        bitrate_bps=int(getattr(info, "bitrate", 0) or 0),
        sample_rate_hz=int(getattr(info, "sample_rate", 0) or 0),
        channels=int(getattr(info, "channels", 0) or 0),
    )


def has_replaygain_tags(path: Path | str | None) -> bool:
    """Whether the file carries ReplayGain tags, in any of the usual spellings.

    ID3's ``TXXX:REPLAYGAIN_TRACK_GAIN``, Vorbis and FLAC's
    ``replaygain_track_gain`` and MP4's ``----:com.apple.iTunes:replaygain_...``
    all contain the same words, so the tag names are searched for them. An
    address or an unreadable file has none, and is measured instead.
    """
    if not path or "://" in str(path):
        return False
    try:
        import mutagen

        media = mutagen.File(str(path))
        keys = list(getattr(media, "tags", None) or [])
    except Exception:  # noqa: BLE001 - unreadable: no tags to trust
        return False
    return any("replaygain_" in str(key).lower() for key in keys)


def channels_words(channels: int) -> str:
    """ "Mono", "Stereo", or "6 channels"."""
    if channels == 1:
        return "Mono"
    if channels == 2:
        return "Stereo"
    return f"{channels} channels"


def fact_lines(facts: AudioFacts) -> list[str]:
    """File Info's lines, in words: only the facts the file gave."""
    lines: list[str] = []
    if facts.bitrate_bps:
        lines.append(f"Bit rate: {round(facts.bitrate_bps / 1000)} kilobits per second")
    if facts.sample_rate_hz:
        khz = facts.sample_rate_hz / 1000
        lines.append(f"Sample rate: {khz:g} kilohertz")
    if facts.channels:
        lines.append(f"Channels: {channels_words(facts.channels)}")
    return lines


__all__ = [
    "AudioFacts",
    "channels_words",
    "fact_lines",
    "has_replaygain_tags",
    "read_audio_facts",
]
