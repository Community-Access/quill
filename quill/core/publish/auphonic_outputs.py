"""Auphonic's finished-file choices: the format, its container and its bitrate (#2200).

Process with Auphonic offered five formats by Auphonic's own name and nothing
about bitrate. This module is the fuller table: WAV in 16 and 24 bits, AAC in an
M4A or an MP4 file, and a bitrate for the three compact formats with "the
format's default" as its first choice. It owns what one ``output_files`` entry
looks like, so the request, the confirmation and a saved preset all say the same
thing.

**Absent means the preset's, or Auphonic's default.** No output format chosen
sends no ``output_files`` at all (the preset's outputs stand). A format with the
bitrate left at "the format's default" sends the format alone, exactly as
before this module existed. An ``ending`` or a ``bitrate`` is in the request
only when the person chose a row that needs it.

Pure and wx-free: no network, no files.

UNVERIFIED, every one (:data:`OUTPUT_FIELD_STATUS`): the Accessible Auphonic
guide names the seven formats and "Use format default" but no field name, and
nothing here has been seen on a live production. The live run (#2200) must
confirm each before the beta label comes off.
"""

from __future__ import annotations

from quill.core.publish.auphonic import OUTPUT_FORMATS

WAV_24 = "wav-24bit"
AAC_MP4 = "aac-mp4"

#: Quill's key for each offered format and the words a person reads, in the
#: order they are listed. The first five keys are Auphonic's own format names
#: (:data:`quill.core.publish.auphonic.OUTPUT_FORMATS`) and are sent unchanged.
OUTPUT_CHOICES: dict[str, str] = {
    "mp3": "MP3",
    "aac": "AAC, in an M4A file",
    AAC_MP4: "AAC, in an MP4 file (sound only, not a video)",
    "opus": "Opus",
    "flac": "FLAC",
    "wav": "WAV, 16-bit",
    WAV_24: "WAV, 24-bit",
}
assert set(OUTPUT_FORMATS) <= set(OUTPUT_CHOICES)  # nothing offered before is dropped

#: What a key sends when it is not simply ``{"format": key}``.
_WIRE: dict[str, dict[str, str]] = {
    WAV_24: {"format": "wav-24bit"},  # UNVERIFIED
    AAC_MP4: {"format": "aac", "ending": "mp4"},  # UNVERIFIED
}

#: Bitrates offered for each compact format, in kbps, sent as text. WAV and
#: FLAC have none. UNVERIFIED: the lists are a cautious subset of what
#: Auphonic's output-file page names, never tried on a live production.
BITRATES: dict[str, tuple[str, ...]] = {
    "mp3": ("64", "96", "128", "160", "192", "256", "320"),
    "aac": ("64", "96", "128", "160", "192", "256"),
    AAC_MP4: ("64", "96", "128", "160", "192", "256"),
    "opus": ("32", "48", "64", "96", "128"),
}
#: The bitrate choice that sends nothing: Auphonic picks the format's usual rate.
FORMAT_DEFAULT = ""
FORMAT_DEFAULT_LABEL = "Use the format's default"

#: Every name this module can put in a request, and how it was checked.
OUTPUT_FIELD_STATUS: dict[str, str] = {
    "output_files[format=mp3|aac|opus|flac|wav]": "help/api/details.html (sent since 2026-10)",
    "output_files[format=wav] is 16-bit": (
        "UNVERIFIED: Auphonic's format list calls it WAV 16-bit PCM; no live file measured"
    ),
    "output_files[format=wav-24bit]": "UNVERIFIED: a format name from Auphonic's list, not tried",
    "output_files[format=aac, ending=mp4]": (
        "UNVERIFIED: that an ending of mp4 puts AAC in an MP4 file; not tried"
    ),
    "output_files[bitrate]": (
        'UNVERIFIED: the key, its text form ("96") and each offered rate; not tried'
    ),
    "a format with no bitrate uses the format's default": (
        "UNVERIFIED: read from the API pages, never seen on a live account"
    ),
}


def bitrate_rows(fmt: str) -> tuple[tuple[str, str], ...]:
    """The bitrate choices for *fmt*: the format's default first; ``()`` when it has none."""
    rates = BITRATES.get(fmt, ())
    if not rates:
        return ()
    return ((FORMAT_DEFAULT, FORMAT_DEFAULT_LABEL), *((r, f"{r} kbps") for r in rates))


def kept_bitrate(fmt: str, bitrate: str) -> str:
    """*bitrate* when *fmt* offers it, else the format's default (a stale remembered value)."""
    return bitrate if bitrate in BITRATES.get(fmt, ()) else FORMAT_DEFAULT


def bitrate_problem(fmt: str, bitrate: str) -> str:
    """Why *bitrate* cannot be sent with *fmt*, in words; ``""`` when it can."""
    if not bitrate or bitrate in BITRATES.get(fmt, ()):
        return ""
    if not fmt:
        return "A bitrate needs an output format chosen; the preset's own outputs keep theirs."
    label = OUTPUT_CHOICES.get(fmt, fmt)
    if fmt not in BITRATES:
        return f"{label} has no bitrate to choose. Set Output bitrate to the format's default."
    return f"Choose a bitrate for {label} from the list."


def entry(fmt: str, bitrate: str = FORMAT_DEFAULT) -> dict[str, str]:
    """One ``output_files`` entry for *fmt*; a bitrate is in it only when one was chosen."""
    out = dict(_WIRE.get(fmt, {"format": fmt}))
    if bitrate and bitrate in BITRATES.get(fmt, ()):
        out["bitrate"] = bitrate
    return out


def label(fmt: str, bitrate: str = FORMAT_DEFAULT, labels: dict[str, str] | None = None) -> str:
    """*fmt* in words, with its bitrate when one was chosen."""
    words = (labels or OUTPUT_CHOICES).get(fmt, fmt)
    return f"{words} at {bitrate} kbps" if kept_bitrate(fmt, bitrate) else words
