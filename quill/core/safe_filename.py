"""One set of rules for turning untrusted text into a file name stem.

Station names come from a community directory and episode titles from a feed,
so neither can be trusted to be a legal Windows file name. The rules that
``recording_split.song_file_name`` already applied (control characters, trailing
dots and spaces, reserved device names, a length cap) live here so every place
that names a file from outside text uses the same ones.

wx-free, strict-typed.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import PurePosixPath

__all__ = ["AUDIO_SUFFIXES", "audio_suffix", "short_discriminator", "safe_file_stem"]

#: Names Windows reserves for devices; a file called "CON.mp3" cannot exist.
_RESERVED_NAMES = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{index}" for index in range(1, 10)}
    | {f"lpt{index}" for index in range(1, 10)}
)

_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f\x7f]+')

#: Longest stem kept: a deep folder plus an extension stays inside MAX_PATH.
DEFAULT_MAX_CHARS = 120

#: The only suffixes a downloaded episode may be saved under. A feed names the
#: enclosure, so without this list it could make the saved file ``.exe``.
AUDIO_SUFFIXES = frozenset({
    ".mp3",
    ".m4a",
    ".m4b",
    ".aac",
    ".ogg",
    ".opus",
    ".flac",
    ".wav",
    ".mp4",
})


def safe_file_stem(
    text: str, *, max_chars: int = DEFAULT_MAX_CHARS, fallback: str = "download"
) -> str:
    """*text* as a file name stem that is legal on Windows (pure).

    Keeps any Unicode letter or digit; removes control characters and the
    characters no file name may hold, collapses whitespace, caps the length, drops
    trailing dots and spaces (Windows silently drops them) and renames a reserved
    device name to *fallback*.
    """
    cleaned = re.sub(r"\s+", " ", _UNSAFE.sub(" ", str(text))).strip()
    cleaned = cleaned[:max_chars].rstrip(" .")
    # "CON.something" is the device too on Windows, so test the part before a dot.
    if not cleaned or cleaned.split(".", 1)[0].strip().casefold() in _RESERVED_NAMES:
        return fallback
    return cleaned


def audio_suffix(address: str, *, default: str = ".mp3") -> str:
    """The extension to save *address* under: its own when it is audio or video."""
    path = address.split("?", 1)[0].split("#", 1)[0]
    suffix = PurePosixPath(path).suffix.lower()
    return suffix if suffix in AUDIO_SUFFIXES else default


def short_discriminator(*parts: str, length: int = 8) -> str:
    """A short stable hex tag from *parts*, so equal titles get distinct names."""
    digest = hashlib.sha256("\x1f".join(parts).encode("utf-8", "replace")).hexdigest()
    return digest[:length]
