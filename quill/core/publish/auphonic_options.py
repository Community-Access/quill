"""Quill Converter's Auphonic options beyond the MVP: custom processing, metadata,
cover art, chapter marks, a second output format, and a transcript.

The post-MVP half of Process with Auphonic
(``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``, section 14).
The MVP sent a preset as it is or Quick cleanup's three switches, one format,
and whatever tags the source file carried. This module adds, in the order the
PRD's section 8 lists the later work:

* **Custom processing** -- a loudness target, a true-peak limit, leveling and
  filtering on or off, and noise reduction with a strength and a method
  (speech isolation among them). The words a person reads are plain ("Podcast
  loudness, -16 LUFS"); the numbers go only into the request.
* **Metadata and cover art** -- an artist and an album that replace the
  source's own, edited chapter marks for a single production, and a JPEG or
  PNG cover uploaded with each production.
* **More results** -- one more output format beside the first, and a
  transcript with captions made by Auphonic's own speech recognition.

Everything here is pure: no network, no wx. The JSON field names come from
Auphonic's published API pages; they were written against recorded fakes, not
a live account, and section 14 of the PRD lists them for a live check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from quill.core.publish.auphonic import OUTPUT_FORMATS

# Auphonic's public /api/info/output_files.json catalogue, checked 2026-12-03.
CONVERTER_OUTPUT_FORMATS = {
    **OUTPUT_FORMATS,
    "wav": "WAV 16-bit PCM",
    "wav-24bit": "WAV 24-bit PCM",
}
OUTPUT_BITRATES: dict[str, tuple[str, ...]] = {
    "mp3": (
        "32",
        "40",
        "48",
        "56",
        "64",
        "80",
        "96",
        "112",
        "128",
        "160",
        "192",
        "224",
        "256",
        "320",
    ),
    "aac": (
        "24",
        "32",
        "40",
        "48",
        "56",
        "64",
        "80",
        "96",
        "112",
        "128",
        "160",
        "192",
        "256",
        "320",
    ),
    "opus": (
        "6",
        "12",
        "16",
        "20",
        "24",
        "32",
        "40",
        "48",
        "56",
        "64",
        "80",
        "96",
        "112",
        "128",
        "160",
        "192",
        "256",
    ),
}
AAC_ENDINGS = ("", "m4a", "mp4")

#: Loudness targets offered, in LUFS, with the words a person reads.
LOUDNESS_TARGETS: tuple[tuple[int, str], ...] = (
    (-16, "Podcast loudness, -16 LUFS (the usual choice)"),
    (-14, "Music streaming loudness, -14 LUFS"),
    (-18, "Quieter podcast, -18 LUFS"),
    (-19, "Mono podcast, -19 LUFS"),
    (-20, "Audiobook loudness, -20 LUFS"),
    (-23, "European broadcast, -23 LUFS"),
    (-24, "American broadcast, -24 LUFS"),
)
LOUDNESS_METHODS: tuple[tuple[str, str], ...] = (
    ("", "Use the preset or Auphonic default"),
    ("program", "Programme loudness"),
    ("dialog", "Dialogue loudness"),
    ("rms", "RMS levels for Audible and ACX"),
)
RMS_TARGETS: tuple[tuple[int, str], ...] = (
    (-18, "-18 dB RMS"),
    (-19, "-19 dB RMS"),
    (-20, "-20 dB RMS (recommended for Audible and ACX)"),
    (-23, "-23 dB RMS"),
)
TREATMENT_CHOICES: tuple[tuple[bool | None, str], ...] = (
    (None, "Use the preset"),
    (True, "On"),
    (False, "Off"),
)
#: True-peak ceilings offered, in dBTP.
PEAK_LIMITS: tuple[tuple[float, str], ...] = (
    (-1.0, "Peaks no louder than -1 dB (the usual choice)"),
    (-2.0, "Peaks no louder than -2 dB, safer for MP3 and AAC"),
    (-3.0, "Peaks no louder than -3 dB, for audiobook stores"),
)
#: Noise reduction strengths, in dB; -1 is off. 0 is Auphonic's default, whose
#: meaning depends on the method: automatic with Auphonic's usual (classic)
#: method, but full strength with static, dynamic and speech isolation
#: (auphonic.com/help/api/details.html, checked 2026-11-26).
NOISE_OFF = -1
NOISE_AMOUNTS: tuple[tuple[int, str], ...] = (
    (NOISE_OFF, "Off"),
    (0, "Auphonic's default: automatic with its usual method, full with the others"),
    (6, "Light"),
    (12, "Medium"),
    (18, "Strong"),
    (100, "As much as possible"),
)
NOISE_CHOICES: tuple[tuple[int | None, str], ...] = (
    *NOISE_AMOUNTS,
    (None, "Use the preset"),
)
#: Reverb reduction (``deverbamount``), in dB. It needs the static, dynamic or
#: speech isolation method, where Auphonic's own default is full strength, so
#: "Auphonic's default" sends nothing and keeps that behaviour.
REVERB_DEFAULT = -2
REVERB_AMOUNTS: tuple[tuple[int, str], ...] = (
    (REVERB_DEFAULT, "Auphonic's default, which is full strength"),
    (-1, "Off: keep the room's sound"),
    (6, "Light"),
    (12, "Medium"),
    (24, "Strong"),
    (100, "As much as possible"),
)
#: Breath reduction (``debreathamount``), in dB; -1 (off) is Auphonic's default.
#: It needs the dynamic or speech isolation method.
BREATH_OFF = -1
BREATH_DEFAULT = -2
BREATH_AMOUNTS: tuple[tuple[int, str], ...] = (
    (BREATH_OFF, "Off"),
    (BREATH_DEFAULT, "Use the preset or Auphonic default"),
    (6, "Light"),
    (12, "Medium"),
    (24, "Strong"),
    (100, "As much as possible"),
)
#: The noise methods each of those works with (Auphonic's API pages).
REVERB_METHODS = frozenset({"static", "dynamic", "speech_isolation"})
BREATH_METHODS = frozenset({"dynamic", "speech_isolation"})

#: Noise reduction methods, by Auphonic's name.
NOISE_METHODS: tuple[tuple[str, str], ...] = (
    ("", "Auphonic's usual method"),
    ("classic", "Classic noise reduction"),
    ("static", "Steady noise only, such as hum and hiss"),
    ("dynamic", "Changing noise too, such as traffic and voices"),
    ("speech_isolation", "Keep only the speech, removing everything else"),
)
LEVELER_STRENGTHS: tuple[tuple[int | None, str], ...] = (
    (None, "Use the preset or Auphonic default"),
    *((value, f"{value} percent") for value in range(0, 121, 10)),
)
COMPRESSOR_METHODS: tuple[tuple[str, str], ...] = (
    ("", "Use the preset or Auphonic default"),
    ("auto", "Automatic"),
    ("off", "Off"),
    ("soft", "Soft"),
    ("medium", "Medium"),
    ("hard", "Hard"),
)
FILTER_METHODS: tuple[tuple[str, str], ...] = (
    ("", "Use the preset or Auphonic default"),
    ("hipfilter", "Adaptive high-pass filter"),
    ("autoeq", "Voice AutoEQ"),
    ("bwe", "Voice AutoEQ and bandwidth extension"),
    ("studiovoice", "Studio Voice (beta)"),
)
HUM_FREQUENCIES: tuple[tuple[int | None, str], ...] = (
    (None, "No separate hum choice"),
    (0, "Detect automatically"),
    (50, "50 Hz"),
    (60, "60 Hz"),
)
#: Transcript languages offered, by Auphonic's language code.
TRANSCRIPT_LANGUAGES: tuple[tuple[str, str], ...] = (
    ("en", "English"),
    ("de", "German"),
    ("es", "Spanish"),
    ("fr", "French"),
    ("it", "Italian"),
    ("nl", "Dutch"),
    ("pt", "Portuguese"),
)
#: The result files a transcript adds: captions and a plain-text transcript.
TRANSCRIPT_OUTPUTS: tuple[dict[str, str], ...] = (
    {"format": "subtitle", "ending": "srt"},
    {"format": "transcript", "ending": "txt"},
)
#: Cover images Auphonic takes, and the largest Quill Converter will send.
COVER_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
COVER_MAX_BYTES = 10 * 1024 * 1024
#: The upload form field a cover image travels in.
COVER_FIELD = "image"


@dataclass(frozen=True, slots=True)
class CustomProcessing:
    """Custom processing's choices, every one a value from the tables above."""

    leveler: bool | None = True
    filtering: bool | None = True
    loudness: int = -16
    max_peak: float = -1.0
    noise: int | None = NOISE_OFF
    noise_method: str = ""
    reverb: int = REVERB_DEFAULT
    breath: int = BREATH_DEFAULT
    leveler_strength: int | None = None
    compressor: str = ""
    filter_method: str = ""
    hum_frequency: int | None = None
    normalize: bool | None = True
    loudness_method: str = ""

    def algorithms(self, *, multitrack: bool) -> tuple[dict[str, object], dict[str, object]]:
        """``(production, per_track)`` algorithm settings.

        A multitrack production levels and normalizes the mix and filters and
        denoises each track, the split Quick cleanup already uses.
        """
        master: dict[str, object] = {}
        if self.leveler is not None:
            master["leveler"] = self.leveler
        if self.normalize is not None:
            master["normloudness"] = self.normalize
        if self.normalize is True:
            master["loudnesstarget"] = self.loudness
            master["maxpeak"] = self.max_peak
            if self.loudness_method:
                master["loudnessmethod"] = self.loudness_method
        track: dict[str, object] = {}
        if self.filtering is not None:
            track["filtering"] = self.filtering
        if self.noise is not None:
            track["denoise"] = self.noise != NOISE_OFF
        if self.filtering is True and self.filter_method:
            track["filtermethod"] = self.filter_method
        if self.leveler is True:
            if self.leveler_strength is not None:
                track["levelerstrength"] = self.leveler_strength
            if self.compressor:
                track["compressor"] = self.compressor
        if self.noise is not None and self.noise != NOISE_OFF:
            track["denoiseamount"] = self.noise
            if self.noise_method:
                track["denoisemethod"] = self.noise_method
            if self.reverb != REVERB_DEFAULT and self.noise_method in REVERB_METHODS:
                track["deverbamount"] = self.reverb
            if self.breath != BREATH_DEFAULT and self.noise_method in BREATH_METHODS:
                track["debreathamount"] = self.breath
        if self.hum_frequency is not None:
            track["denoise"] = True
            track["dehum"] = self.hum_frequency
            track["dehumamount"] = 0
            if not self.noise_method or self.noise == NOISE_OFF:
                track["denoisemethod"] = "classic"
            if self.noise == NOISE_OFF:
                track["denoiseamount"] = NOISE_OFF
        if multitrack:
            return master, track
        return {**track, **master}, {}

    def describe(self) -> str:
        """The custom choices in one plain sentence, for the confirmation."""
        targets = RMS_TARGETS if self.loudness_method == "rms" else LOUDNESS_TARGETS
        loud = _label(targets, self.loudness, str(self.loudness))
        peak = _label(PEAK_LIMITS, self.max_peak, f"{self.max_peak:g} dB")
        parts = [
            f"filtering {_label(TREATMENT_CHOICES, self.filtering, 'unknown').lower()}",
            f"leveler {_label(TREATMENT_CHOICES, self.leveler, 'unknown').lower()}",
        ]
        if self.normalize is True:
            method = _label(LOUDNESS_METHODS, self.loudness_method, self.loudness_method)
            parts += [method, loud.split(" (")[0], peak.split(" (")[0].replace("Peaks", "peaks")]
        else:
            treatment = _label(TREATMENT_CHOICES, self.normalize, "unknown").lower()
            parts.append(f"loudness normalization {treatment}")
        if self.leveler and self.leveler_strength is not None:
            parts.append(f"leveler strength {self.leveler_strength} percent")
        if self.leveler and self.compressor:
            parts.append(f"compression {self.compressor}")
        if self.filtering and self.filter_method:
            filtering = _label(FILTER_METHODS, self.filter_method, self.filter_method)
            parts.append(f"filtering method {filtering}")
            if self.filter_method in {"bwe", "studiovoice"}:
                parts.append("this treatment may require paid Auphonic credit")
        if self.hum_frequency is not None:
            hum = _label(HUM_FREQUENCIES, self.hum_frequency, str(self.hum_frequency))
            parts.append(f"hum reduction {hum.lower()}")
            if self.noise is None:
                parts.append("noise reduction uses the preset")
            elif self.noise == NOISE_OFF:
                parts.append("classic noise method")
        if self.noise == NOISE_OFF:
            parts.append("no noise reduction")
        else:
            amount = _label(NOISE_AMOUNTS, self.noise, str(self.noise)).split(":")[0]
            method_key = "classic" if self.hum_frequency is not None else self.noise_method
            method = _label(NOISE_METHODS, method_key, method_key)
            parts.append(f"noise reduction {amount.lower()}, {method[0].lower()}{method[1:]}")
            if self.reverb != REVERB_DEFAULT:
                reverb = _label(REVERB_AMOUNTS, self.reverb, str(self.reverb)).split(":")[0]
                parts.append(f"reverb reduction {reverb.lower()}")
            if self.breath != BREATH_DEFAULT:
                breath = _label(BREATH_AMOUNTS, self.breath, str(self.breath))
                parts.append(f"breath reduction {breath.lower()}")
        return "Custom processing, overriding the selected preset settings: " + ", ".join(parts)

    def problem(self) -> str:
        """Why these values cannot be sent; ``""`` when they can."""
        targets = RMS_TARGETS if self.loudness_method == "rms" else LOUDNESS_TARGETS
        if self.loudness not in {value for value, _l in targets}:
            return "Choose a loudness target from the list."
        if self.loudness_method not in {value for value, _l in LOUDNESS_METHODS}:
            return "Choose a loudness measurement method from the list."
        if self.max_peak not in {value for value, _l in PEAK_LIMITS}:
            return "Choose a peak limit from the list."
        if self.noise not in {value for value, _l in NOISE_CHOICES}:
            return "Choose a noise reduction strength from the list."
        if self.noise_method not in {value for value, _l in NOISE_METHODS}:
            return "Choose a noise reduction method from the list."
        if self.leveler_strength not in {value for value, _l in LEVELER_STRENGTHS}:
            return "Choose a leveler strength from the list."
        if self.compressor not in {value for value, _l in COMPRESSOR_METHODS}:
            return "Choose a compression method from the list."
        if self.filter_method not in {value for value, _l in FILTER_METHODS}:
            return "Choose a filtering method from the list."
        if self.hum_frequency not in {value for value, _l in HUM_FREQUENCIES}:
            return "Choose a hum frequency from the list."
        if (
            self.hum_frequency is not None
            and self.noise is not None
            and self.noise != NOISE_OFF
            and self.noise_method not in {"", "classic"}
        ):
            return "Choose classic noise reduction to set the hum frequency."
        if self.reverb not in {value for value, _l in REVERB_AMOUNTS}:
            return "Choose a reverb reduction strength from the list."
        if self.breath not in {value for value, _l in BREATH_AMOUNTS}:
            return "Choose a breath reduction strength from the list."
        if self.reverb != REVERB_DEFAULT and (
            self.noise in (None, NOISE_OFF) or self.noise_method not in REVERB_METHODS
        ):
            return (
                "Reverb reduction works with noise reduction on and a method of steady "
                "noise, changing noise, or keep only the speech."
            )
        if self.breath != BREATH_DEFAULT and (
            self.noise in (None, NOISE_OFF) or self.noise_method not in BREATH_METHODS
        ):
            return (
                "Breath reduction works with noise reduction on and a method of changing "
                "noise, or keep only the speech."
            )
        return ""


def _label(table: tuple[tuple[object, str], ...], value: object, fallback: str) -> str:
    return next((label for key, label in table if key == value), fallback)


# -- chapter marks ------------------------------------------------------------------


_CHAPTER_LINE = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{1,2}(?:\.\d+)?)\s+(.+?)\s*$")


def format_chapters(chapters: tuple[tuple[float, str], ...]) -> str:
    """One ``H:MM:SS Title`` line per chapter, the form :func:`parse_chapters` reads."""
    lines = []
    for start, title in chapters:
        whole = int(max(0.0, start))
        hours, rest = divmod(whole, 3600)
        minutes, seconds = divmod(rest, 60)
        lines.append(f"{hours}:{minutes:02d}:{seconds:02d} {title}")
    return "\n".join(lines)


def parse_chapters(text: str) -> tuple[tuple[tuple[float, str], ...], str]:
    """``(chapters, problem)``: one ``H:MM:SS Title`` or ``MM:SS Title`` per line.

    Blank lines are skipped. A line that cannot be read, or a start earlier
    than the line before it, is the problem, named by its line number.
    """
    chapters: list[tuple[float, str]] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        match = _CHAPTER_LINE.match(line)
        if match is None:
            return (), (
                f"Chapter line {number} needs a start time and a title, such as 0:05:30 Interview."
            )
        hours, minutes, seconds, title = match.groups()
        start = int(hours or 0) * 3600 + int(minutes) * 60 + float(seconds)
        if (hours is not None and int(minutes) > 59) or float(seconds) >= 60:
            return (), f"Chapter line {number} has a time that cannot be right."
        if chapters and start < chapters[-1][0]:
            return (), f"Chapter line {number} starts before the chapter above it."
        chapters.append((start, title))
    return tuple(chapters), ""


# -- cover art ------------------------------------------------------------------------


def cover_problem(cover: str) -> str:
    """Why *cover* cannot be sent as cover art; ``""`` when it can (or there is none)."""
    if not cover:
        return ""
    path = Path(cover)
    if path.suffix.lower() not in COVER_EXTENSIONS:
        return "The cover image must be a JPEG or PNG file."
    try:
        size = path.stat().st_size
    except OSError:
        return f"The cover image {path.name} is no longer there."
    if size == 0:
        return f"The cover image {path.name} is empty."
    if size > COVER_MAX_BYTES:
        return f"The cover image {path.name} is larger than 10 MB; choose a smaller one."
    return ""


# -- the request ------------------------------------------------------------------------


#: The chapters file Auphonic writes beside the audio (``info.json`` output_files).
CHAPTERS_OUTPUT: dict[str, str] = {"format": "chaps", "ending": "chapters.txt"}


def outputs(
    primary: str,
    second: str,
    transcript: bool,
    chapters: bool = False,
    *,
    bitrate: str = "",
    ending: str = "",
) -> list[dict[str, str]]:
    """The ``output_files`` list: the chosen format, the second one, the
    transcript's files, and a chapters file when chapters are generated."""
    files: list[dict[str, str]] = []
    if primary:
        first = {"format": primary}
        if bitrate:
            first["bitrate"] = bitrate
        if ending:
            first["ending"] = ending
        files.append(first)
    if second and second != primary:
        files.append({"format": second})
    if transcript:
        files += [dict(item) for item in TRANSCRIPT_OUTPUTS]
    if chapters:
        files.append(dict(CHAPTERS_OUTPUT))
    return files


def speech_recognition(language: str, *, shownotes: bool = False) -> dict[str, object]:
    """The request's speech-recognition block: Auphonic's own, in *language*.

    With *shownotes*, Auphonic also writes chapters and show notes: summaries
    and tags (``"shownotes": true``, for paying Auphonic accounts only;
    auphonic.com/help/api/details.html, checked 2026-11-26).
    """
    block: dict[str, object] = {"type": "auphonic", "language": language or "en"}
    if shownotes:
        block["shownotes"] = True
    return block


def shownotes_text(title: str, shownotes: object, chapters: object) -> str:
    """Auphonic's generated show notes and chapters as plain text, or ``""``.

    ``shownotes`` is the production's ``{"summaries": {"long", "brief",
    "subtitle"}, "tags": [...]}``; ``chapters`` its list of ``{"start",
    "title"}``. Written as a text file beside the audio, for reading and
    editing in any editor.
    """
    lines: list[str] = []
    notes = shownotes if isinstance(shownotes, dict) else {}
    summaries = notes.get("summaries") if isinstance(notes.get("summaries"), dict) else {}
    for key, heading in (("subtitle", "Subtitle"), ("brief", "Brief summary"), ("long", "Summary")):
        values = summaries.get(key) if isinstance(summaries, dict) else None
        texts = (
            [str(v).strip() for v in values or [] if str(v).strip()]
            if isinstance(values, list)
            else []
        )
        if texts:
            lines += [heading, *texts, ""]
    tags = [str(tag).strip() for tag in notes.get("tags") or [] if str(tag).strip()]
    if tags:
        lines += ["Tags", ", ".join(tags), ""]
    marks = [c for c in chapters or [] if isinstance(c, dict)] if isinstance(chapters, list) else []
    if marks:
        lines.append("Chapters")
        for mark in marks:
            lines.append(
                f"{str(mark.get('start', '')).strip()} {str(mark.get('title', '')).strip()}"
            )
        lines.append("")
    if not lines:
        return ""
    return "\n".join([f"Show notes for {title}", "", *lines]).rstrip() + "\n"


def extras_problem(
    *,
    output_format: str,
    second_format: str,
    transcript: bool,
    language: str,
    cover: str,
    chapters_edited: bool,
    productions: int,
    shownotes: bool = False,
) -> str:
    """Why the extra choices cannot be sent, in words; ``""`` when they can."""
    if shownotes and not transcript:
        return (
            "Generated chapters and show notes come from Auphonic's speech recognition, "
            "so turn on Make captions and a transcript as well."
        )
    if shownotes and chapters_edited:
        return (
            "Auphonic generates chapters only when none are given. Clear the edited "
            "chapter marks, or turn off generated chapters and show notes."
        )
    if (second_format or transcript) and not output_format:
        return (
            "A second format or a transcript needs an output format chosen too, because "
            "asking for extra files replaces the preset's own outputs."
        )
    if second_format and second_format not in OUTPUT_FORMATS:
        return "Choose the second format from the list."
    if second_format and second_format == output_format:
        return "The second format is the same as the first; choose a different one or none."
    if transcript and language not in {code for code, _l in TRANSCRIPT_LANGUAGES}:
        return "Choose the transcript's language from the list."
    if chapters_edited and productions > 1:
        return (
            "Edited chapter marks belong to one production, and this sends "
            f"{productions}. Send one file, or clear the chapter marks."
        )
    return cover_problem(cover)


def language_label(code: str) -> str:
    return _label(TRANSCRIPT_LANGUAGES, code, code)
