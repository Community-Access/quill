"""How a transcript is written out: the options, the presets, the old setting.

Two independent settings shared by every app (plan C.6): **show speakers**
(on) and **show timestamps**, with where -- none, section headings only (the
default), each speaker turn, each paragraph, or every N minutes. The rest are
C.4's option table. Hiding is the renderer's business only: the transcript
model always keeps both, so turning either back on needs no new
transcription.

The **automatic notice** is not an option. A machine transcript says so in
every format, always.

**Presets** (C.4) are what the options window offers first: Reading (the
defaults), Citing (a time on every turn), Just the words (no labels or times,
sections kept) and Captions (a time on every paragraph; the format a player
wants is VTT, which the caption writers handle). :func:`from_legacy_detail`
maps Cast's four-way ``transcript_detail`` across exactly as C.6 says.

Pure and wx-free.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from quill.core.podcasts.transcript_export import (
    BOTH,
    SPEAKERS,
    TIMESTAMPS,
    normalize_detail,
)

__all__ = [
    "CONTENTS_CHOICES",
    "CONTENTS_MIN_SECTIONS",
    "DEFAULT_OPTIONS",
    "LABEL_STYLES",
    "PRESETS",
    "PRESET_LABELS",
    "SUMMARY_CHOICES",
    "TIMESTAMP_CHOICES",
    "VERBATIM_CHOICES",
    "TranscriptRenderOptions",
    "from_legacy_detail",
    "preset",
    "preset_name",
]

#: Where times are written. "headings" is the reading default.
TIMESTAMP_CHOICES: tuple[str, ...] = ("none", "headings", "turn", "paragraph", "interval")
LABEL_STYLES: tuple[str, ...] = ("bold", "plain")
CONTENTS_CHOICES: tuple[str, ...] = ("auto", "always", "never")
SUMMARY_CHOICES: tuple[str, ...] = ("top", "bottom", "off")
VERBATIM_CHOICES: tuple[str, ...] = ("clean", "full")

#: "auto" contents appear at this many sections or more (C.5.6).
CONTENTS_MIN_SECTIONS = 4


@dataclass(frozen=True, slots=True)
class TranscriptRenderOptions:
    """What a rendered transcript shows. The defaults are the Reading preset."""

    show_speakers: bool = True
    timestamps: str = "headings"
    interval_minutes: int = 5
    #: Bold names where the format has bold (Markdown, later Word and HTML);
    #: plain text never has markup whatever this says.
    label_style: str = "bold"
    repeat_speaker_on_continuation: bool = False
    contents: str = "auto"
    summary: str = "top"
    verbatim: str = "clean"
    #: Written beside the summary, when the transcript has them.
    actions: bool = True
    highlights: bool = False
    keywords: bool = False

    def __post_init__(self) -> None:
        for name, value, allowed in (
            ("timestamps", self.timestamps, TIMESTAMP_CHOICES),
            ("label_style", self.label_style, LABEL_STYLES),
            ("contents", self.contents, CONTENTS_CHOICES),
            ("summary", self.summary, SUMMARY_CHOICES),
            ("verbatim", self.verbatim, VERBATIM_CHOICES),
        ):
            if value not in allowed:
                raise ValueError(f"{name} must be one of {', '.join(allowed)}, not {value!r}")
        if self.interval_minutes < 1:
            raise ValueError("interval_minutes must be at least 1")

    @property
    def automatic_notice(self) -> bool:
        """Always True: the notice cannot be turned off (C.4)."""
        return True

    @property
    def show_heading_times(self) -> bool:
        return self.timestamps != "none"

    def wants_contents(self, section_count: int) -> bool:
        if self.contents == "never" or section_count == 0:
            return False
        return self.contents == "always" or section_count >= CONTENTS_MIN_SECTIONS


DEFAULT_OPTIONS = TranscriptRenderOptions()

#: The presets, in the order the options window lists them.
PRESETS: dict[str, TranscriptRenderOptions] = {
    "reading": DEFAULT_OPTIONS,
    "citing": TranscriptRenderOptions(timestamps="turn"),
    "just_the_words": TranscriptRenderOptions(show_speakers=False, timestamps="none"),
    "captions": TranscriptRenderOptions(
        timestamps="paragraph",
        label_style="plain",
        repeat_speaker_on_continuation=True,
        contents="never",
        summary="off",
        actions=False,
    ),
}

PRESET_LABELS: dict[str, str] = {
    "reading": "Reading",
    "citing": "Citing",
    "just_the_words": "Just the words",
    "captions": "Captions",
}


def preset(name: str) -> TranscriptRenderOptions:
    """The options for preset *name*; Reading for anything unknown."""
    return PRESETS.get(name, DEFAULT_OPTIONS)


def preset_name(options: TranscriptRenderOptions) -> str:
    """Which preset *options* are, or "custom" when they match none."""
    for name, candidate in PRESETS.items():
        if candidate == options:
            return name
    return "custom"


def from_legacy_detail(
    value: object, *, base: TranscriptRenderOptions = DEFAULT_OPTIONS
) -> TranscriptRenderOptions:
    """Cast's stored ``transcript_detail`` as render options (C.6).

    speakers: speakers on, times at headings only. timestamps: speakers off,
    a time on each turn. both: speakers on, each turn. plain: both off.
    Junk reads as the old default (speakers), as it always did.
    """
    detail = normalize_detail(value)
    if detail == SPEAKERS:
        return replace(base, show_speakers=True, timestamps="headings")
    if detail == TIMESTAMPS:
        return replace(base, show_speakers=False, timestamps="turn")
    if detail == BOTH:
        return replace(base, show_speakers=True, timestamps="turn")
    # PLAIN, the only value left.
    return replace(base, show_speakers=False, timestamps="none")
