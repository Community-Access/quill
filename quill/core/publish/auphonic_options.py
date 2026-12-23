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
from typing import Any

from quill.core.publish import auphonic_outputs

#: Every format offered, by Quill's key (WAV in two depths, AAC in two files).
OUTPUT_FORMATS = auphonic_outputs.OUTPUT_CHOICES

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
BREATH_AMOUNTS: tuple[tuple[int, str], ...] = (
    (BREATH_OFF, "Off"),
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
    ("static", "Steady noise only, such as hum and hiss"),
    ("dynamic", "Changing noise too, such as traffic and voices"),
    ("speech_isolation", "Keep only the speech, removing everything else"),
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
#: The result files a transcript adds: captions and a transcript web page.
#: Auphonic's transcript format has one ending, ``html``; ``txt`` is refused
#: with a 400 that names it (info/output_files.json and a live POST,
#: 2026-12-22, #2200), so no production asking for a transcript was ever made.
TRANSCRIPT_OUTPUTS: tuple[dict[str, str], ...] = (
    {"format": "subtitle", "ending": "srt"},
    {"format": "transcript", "ending": "html"},
)
#: A multitrack production's processed tracks, as one zip (UNVERIFIED: the
#: ``tracks`` format and its ``flac.zip`` / ``wav.zip`` endings are from
#: Auphonic's multitrack page, 2026-12-21, not from a live production). ``""``
#: asks for none; the zip is unpacked beside the final mix after it downloads.
TRACKS_FORMAT = "tracks"
TRACK_FILES: tuple[tuple[str, str], ...] = (
    ("", "No separate track files"),
    ("flac.zip", "FLAC, one file for each processed track"),
    ("wav.zip", "WAV, one file for each processed track"),
)
TRACK_FILES_LABELS: dict[str, str] = {"flac.zip": "FLAC", "wav.zip": "WAV"}
#: Cover images Auphonic takes, and the largest Quill Converter will send.
COVER_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
COVER_MAX_BYTES = 10 * 1024 * 1024
#: The upload form field a cover image travels in.
COVER_FIELD = "image"


@dataclass(frozen=True, slots=True)
class CustomProcessing:
    """Custom processing's choices, every one a value from the tables above."""

    leveler: bool = True
    filtering: bool = True
    loudness: int = -16
    max_peak: float = -1.0
    noise: int = NOISE_OFF
    noise_method: str = ""
    reverb: int = REVERB_DEFAULT
    breath: int = BREATH_OFF

    def algorithms(self, *, multitrack: bool) -> tuple[dict[str, object], dict[str, object]]:
        """``(production, per_track)`` algorithm settings.

        A multitrack production levels and normalizes the mix and filters and
        denoises each track, the split Quick cleanup already uses.
        """
        master: dict[str, object] = {
            "leveler": self.leveler,
            "normloudness": True,
            "loudnesstarget": self.loudness,
            "maxpeak": self.max_peak,
        }
        track: dict[str, object] = {"filtering": self.filtering, "denoise": self.noise != NOISE_OFF}
        if self.noise != NOISE_OFF:
            track["denoiseamount"] = self.noise
            if self.noise_method:
                track["denoisemethod"] = self.noise_method
            if self.reverb != REVERB_DEFAULT and self.noise_method in REVERB_METHODS:
                track["deverbamount"] = self.reverb
            if self.breath != BREATH_OFF and self.noise_method in BREATH_METHODS:
                track["debreathamount"] = self.breath
        if multitrack:
            return master, track
        return {**track, **master}, {}

    def describe(self) -> str:
        """The custom choices in one plain sentence, for the confirmation."""
        loud = _label(LOUDNESS_TARGETS, self.loudness, f"{self.loudness} LUFS")
        peak = _label(PEAK_LIMITS, self.max_peak, f"{self.max_peak:g} dB")
        parts = [
            "filtering on" if self.filtering else "filtering off",
            "even levels" if self.leveler else "levels left as they are",
            loud.split(" (")[0],
            peak.split(" (")[0].replace("Peaks", "peaks"),
        ]
        if self.noise == NOISE_OFF:
            parts.append("no noise reduction")
        else:
            amount = _label(NOISE_AMOUNTS, self.noise, str(self.noise)).split(":")[0]
            method = _label(NOISE_METHODS, self.noise_method, self.noise_method)
            parts.append(f"noise reduction {amount.lower()}, {method[0].lower()}{method[1:]}")
            if self.reverb != REVERB_DEFAULT:
                reverb = _label(REVERB_AMOUNTS, self.reverb, str(self.reverb)).split(":")[0]
                parts.append(f"reverb reduction {reverb.lower()}")
            if self.breath != BREATH_OFF:
                breath = _label(BREATH_AMOUNTS, self.breath, str(self.breath))
                parts.append(f"breath reduction {breath.lower()}")
        return "Custom processing, which replaces the preset's own: " + ", ".join(parts)

    def problem(self) -> str:
        """Why these values cannot be sent; ``""`` when they can."""
        if self.loudness not in {value for value, _l in LOUDNESS_TARGETS}:
            return "Choose a loudness target from the list."
        if self.max_peak not in {value for value, _l in PEAK_LIMITS}:
            return "Choose a peak limit from the list."
        if self.noise not in {value for value, _l in NOISE_AMOUNTS}:
            return "Choose a noise reduction strength from the list."
        if self.noise_method not in {value for value, _l in NOISE_METHODS}:
            return "Choose a noise reduction method from the list."
        if self.reverb not in {value for value, _l in REVERB_AMOUNTS}:
            return "Choose a reverb reduction strength from the list."
        if self.breath not in {value for value, _l in BREATH_AMOUNTS}:
            return "Choose a breath reduction strength from the list."
        if self.reverb != REVERB_DEFAULT and (
            self.noise == NOISE_OFF or self.noise_method not in REVERB_METHODS
        ):
            return (
                "Reverb reduction works with noise reduction on and a method of steady "
                "noise, changing noise, or keep only the speech."
            )
        if self.breath != BREATH_OFF and (
            self.noise == NOISE_OFF or self.noise_method not in BREATH_METHODS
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
    tracks: str = "",
    bitrate: str = "",
) -> list[dict[str, str]]:
    """The ``output_files`` list: the chosen format, the second one, the
    transcript's files, a chapters file when chapters are generated, and the
    zip of processed tracks when one is asked for.

    *bitrate* belongs to the first format only and is sent only when one was
    chosen (:mod:`quill.core.publish.auphonic_outputs`); the second format
    always uses its own default.
    """
    files: list[dict[str, str]] = []
    for name, rate in ((primary, bitrate), (second, "")):
        if name and auphonic_outputs.entry(name) not in files:
            files.append(auphonic_outputs.entry(name, rate))
    if transcript:
        files += [dict(item) for item in TRANSCRIPT_OUTPUTS]
    if chapters:
        files.append(dict(CHAPTERS_OUTPUT))
    if tracks:
        files.append({"format": TRACKS_FORMAT, "ending": tracks})
    return files


def describe_results(choices: Any, labels: dict[str, str], multitrack: bool) -> str:
    """What comes back, for the confirmation: the formats (the first with its
    bitrate when one was chosen), the track files and the transcript.

    *choices* is the window's ``AuphonicChoices``; *labels* the words for every
    format key, the video's among them.
    """
    if not choices.output_format:
        return "saved in the formats the preset chooses"
    label = auphonic_outputs.label(choices.output_format, choices.bitrate, labels)
    if choices.second_format:
        label += " and " + labels.get(choices.second_format, choices.second_format)
    output = f"saved as {label} instead of the preset's outputs"
    if choices.tracks_zip and multitrack:
        kind = TRACK_FILES_LABELS.get(choices.tracks_zip, choices.tracks_zip)
        output += f", and every processed track as a separate {kind} file"
    if choices.transcript:
        output += f", with captions and a transcript in {language_label(choices.language)}"
        if choices.shownotes:
            output += (
                ", and generated chapters and show notes (a paying Auphonic "
                "account only; a free one may refuse the production)"
            )
    return output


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
            # start_output is where the mark falls in the finished file: a free
            # account's jingle at the start moves every chapter later (4.85 s on a
            # live production, 2026-12-22, #2200); start is the input's time.
            when = mark.get("start_output") or mark.get("start", "")
            lines.append(f"{str(when).strip()} {str(mark.get('title', '')).strip()}")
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
    tracks: str = "",
    multitrack: bool = True,
    bitrate: str = "",
) -> str:
    """Why the extra choices cannot be sent, in words; ``""`` when they can."""
    if wrong := auphonic_outputs.bitrate_problem(output_format, bitrate):
        return wrong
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
    if tracks and tracks not in {key for key, _l in TRACK_FILES}:
        return "Choose the track files format from the list."
    if tracks and not multitrack:
        return "Separate track files belong to a multitrack production; this one is not."
    if (second_format or transcript or tracks) and not output_format:
        return (
            "A second format, a transcript or separate track files need an output format "
            "chosen too, because asking for extra files replaces the preset's own outputs."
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
