"""Save and Save As for a QUILL Capture take: the formats, the plan, the sentence.

Capture finishes every take into its recordings folder under a name it makes
up (``quill.core.demo_recording``), in the format Preferences chose. Save As
is how that take becomes *your* file: a name, a folder and a format you pick,
with the take's title and date written into the file where the format keeps
them. Save puts it there again (or, the first time, is Save As).

Nothing here converts anything. A save is a list of
:class:`quill.core.audio.convert.ConversionJob` handed to the shared runner
QUILL Converter uses (``run_conversion_batch``), so the encoders, the
temp-file-then-move write and the readable failure reasons are the
converter's own -- there is no second conversion implementation to drift.

**Tracks.** When the take was recorded with separate tracks (Preferences >
Sound tracks), Capture wrote one WAV per track beside it, each as long as the
take and starting at the same moment so they line up in a multitrack editor
(``quill.core.demo_tracks``). Save As can then write the mixed file, a file per
track in the chosen format, or both. With **Separate tracks** on a take with
no picture, Capture keeps only the tracks and the take *is* its first track;
then Save As writes every track, since there is no mixed file to write.

wx-free and platform-free.
"""

from __future__ import annotations

import glob
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from quill.core.audio.convert import ConversionJob, ConversionSpec
from quill.core.speech.ffmpeg import AudioMetadata

__all__ = [
    "DEFAULT_FORMAT",
    "SAVE_FORMATS",
    "TRACK_CHOICES",
    "SaveFormat",
    "SavePlan",
    "choice_from_settings",
    "duration_words",
    "format_by_key",
    "formats_for",
    "outcome_sentence",
    "plan_save",
    "suggested_name",
    "take_name",
    "take_tracks",
    "track_files",
    "track_target",
    "wildcard",
    "with_extension",
]


@dataclass(frozen=True, slots=True)
class SaveFormat:
    """One row of Save As's "Save as type" list."""

    key: str
    #: The row as the file dialog lists it (the pattern is added by ``wildcard``).
    label: str
    #: The ``ConversionSpec.fmt`` it writes.
    fmt: str
    extension: str
    bitrate_kbps: int | None = None
    bit_depth: int | None = None
    #: MP4 as recorded: the picture and sound copied, not encoded again.
    video: bool = False

    @property
    def spoken(self) -> str:
        """``MP3 64 kbps``, ``WAV 24-bit``, ``FLAC``: for the outcome sentence."""
        name = self.label.split(",", 1)[0]
        if self.bitrate_kbps:
            return f"{name} {self.bitrate_kbps} kbps"
        if self.bit_depth:
            return f"{name} {self.bit_depth}-bit"
        return name

    def spec(self, metadata: AudioMetadata | None, *, from_video: bool) -> ConversionSpec:
        """The converter's recipe for this row."""
        if self.video:
            return ConversionSpec(fmt="mp4", copy_video=True, metadata=metadata)
        return ConversionSpec(
            fmt=self.fmt,
            bitrate_kbps=self.bitrate_kbps,
            bit_depth=self.bit_depth,
            extract_from_video=from_video,
            metadata=metadata,
        )


def _row(key: str, label: str, fmt: str, ext: str, **extra: Any) -> SaveFormat:
    return SaveFormat(key, label, fmt, ext, **extra)


#: Every row, in the order the list offers them. Low voice rates are there on
#: purpose: an hour of speech at MP3 32 kbps is about 14 MB.
SAVE_FORMATS: tuple[SaveFormat, ...] = (
    _row("mp4", "MP4 video, as recorded", "mp4", ".mp4", video=True),
    _row("wav16", "WAV, 16-bit, uncompressed, for editing", "wav", ".wav", bit_depth=16),
    _row("wav24", "WAV, 24-bit, uncompressed, for editing", "wav", ".wav", bit_depth=24),
    _row("flac", "FLAC, lossless and smaller than WAV", "flac", ".flac"),
    _row("mp3-32", "MP3, 32 kbps, speech, smallest", "mp3", ".mp3", bitrate_kbps=32),
    _row("mp3-48", "MP3, 48 kbps, speech", "mp3", ".mp3", bitrate_kbps=48),
    _row("mp3-64", "MP3, 64 kbps, speech and podcasts", "mp3", ".mp3", bitrate_kbps=64),
    _row("mp3-96", "MP3, 96 kbps", "mp3", ".mp3", bitrate_kbps=96),
    _row("mp3-128", "MP3, 128 kbps, plays everywhere", "mp3", ".mp3", bitrate_kbps=128),
    _row("mp3-192", "MP3, 192 kbps, music", "mp3", ".mp3", bitrate_kbps=192),
    _row("mp3-320", "MP3, 320 kbps, highest", "mp3", ".mp3", bitrate_kbps=320),
    _row("m4a-64", "M4A (AAC), 64 kbps, speech", "m4a", ".m4a", bitrate_kbps=64),
    _row("m4a-128", "M4A (AAC), 128 kbps", "m4a", ".m4a", bitrate_kbps=128),
    _row("m4a-256", "M4A (AAC), 256 kbps, music", "m4a", ".m4a", bitrate_kbps=256),
    _row("opus-24", "Opus, 24 kbps, speech, smallest", "opus", ".opus", bitrate_kbps=24),
    _row("opus-32", "Opus, 32 kbps, speech", "opus", ".opus", bitrate_kbps=32),
    _row("opus-64", "Opus, 64 kbps", "opus", ".opus", bitrate_kbps=64),
    _row("opus-128", "Opus, 128 kbps, music", "opus", ".opus", bitrate_kbps=128),
    _row("ogg-96", "Ogg Vorbis, 96 kbps", "ogg", ".ogg", bitrate_kbps=96),
    _row("ogg-160", "Ogg Vorbis, 160 kbps", "ogg", ".ogg", bitrate_kbps=160),
)

_BY_KEY = {row.key: row for row in SAVE_FORMATS}

#: What Save As offers first, until a person has chosen something else.
DEFAULT_FORMAT = "mp3-128"

#: Save As's track question, in order: (key, what the list says).
TRACK_CHOICES: tuple[tuple[str, str], ...] = (
    ("mix", "One mixed file"),
    ("tracks", "One file per track, lined up for a multitrack editor"),
    ("both", "Both: the mixed file and a file per track"),
)

_TRACK_NAME = re.compile(r" - Track (\d+) - (.+)\.wav$", re.IGNORECASE)
#: A take that is its own first track: ``Talk - Track 1 - Microphone.wav``.
_OWN_TRACK = re.compile(r"^(.+) - Track \d+ - .+\.wav$", re.IGNORECASE)
#: Extensions a typed name may carry that the chosen row replaces.
_KNOWN_EXTENSIONS = frozenset(row.extension for row in SAVE_FORMATS) | {".aac", ".weba"}


def format_by_key(key: str) -> SaveFormat | None:
    return _BY_KEY.get(key)


def formats_for(has_picture: bool) -> tuple[SaveFormat, ...]:
    """The rows for a take: MP4 only when the take has a picture to keep."""
    return tuple(row for row in SAVE_FORMATS if has_picture or not row.video)


def wildcard(formats: Sequence[SaveFormat]) -> str:
    """The ``wx.FileDialog`` wildcard: one "Save as type" row per format."""
    return "|".join(f"{row.label} (*{row.extension})|*{row.extension}" for row in formats)


def with_extension(path: Path, row: SaveFormat) -> Path:
    """*path* ending in the row's extension: a typed known one is replaced."""
    if path.suffix.lower() == row.extension:
        return path
    if path.suffix.lower() in _KNOWN_EXTENSIONS:
        return path.with_suffix(row.extension)
    return path.with_name(path.name + row.extension)


def suggested_name(recording: Path, row: SaveFormat) -> str:
    """The file name Save As starts with: the take's own name, the row's extension."""
    return take_name(recording) + row.extension


def take_name(recording: Path) -> str:
    """The take's name: its file's stem, or the recording's when it is a track."""
    own = _OWN_TRACK.match(recording.name)
    if own and recording in [
        path for _n, _s, path in track_files(recording.with_name(own[1] + ".wav"))
    ]:
        return own[1]
    return recording.stem


def take_tracks(recording: Path) -> tuple[bool, list[tuple[int, str, Path]]]:
    """Whether the take has a mixed file, and its track files.

    ``(True, [])`` for a plain take. A take recorded as separate tracks with no
    picture *is* its first track, so it has no mixed file: ``(False, tracks)``.
    """
    name = take_name(recording)
    if name != recording.stem:
        return False, track_files(recording.with_name(name + ".wav"))
    return True, track_files(recording)


def track_files(recording: Path) -> list[tuple[int, str, Path]]:
    """The take's separate track WAVs, as ``(number, sources, path)``, by number."""
    pattern = glob.escape(str(recording.parent / recording.stem)) + " - Track *.wav"
    found = []
    for name in glob.glob(pattern):
        match = _TRACK_NAME.match(Path(name).name[len(recording.stem) :])
        if match:
            found.append((int(match.group(1)), match.group(2), Path(name)))
    return sorted(found)


def track_target(target: Path, number: int, sources: str, row: SaveFormat) -> Path:
    """``interview - Track 2 - Zoom.mp3`` beside *target*."""
    return target.with_name(f"{target.stem} - Track {number} - {sources}{row.extension}")


@dataclass(frozen=True, slots=True)
class SavePlan:
    """What one Save writes: the jobs, and the files they make."""

    jobs: tuple[ConversionJob, ...]
    target: Path
    row: SaveFormat
    #: True when the mixed file is one of the outputs.
    mixed: bool
    tracks: tuple[Path, ...]


def plan_save(
    recording: Path,
    target: Path,
    row: SaveFormat,
    *,
    tracks: str = "mix",
    when: date | None = None,
    take: tuple[bool, Sequence[tuple[int, str, Path]]] | None = None,
) -> SavePlan:
    """The conversions that write *recording* to *target* as *row*.

    *tracks* is a :data:`TRACK_CHOICES` key; it only matters when the take has
    track files and the row is a sound format (an MP4 copy is the mixed take).
    A take with no mixed file (``take_tracks``) always saves its tracks.
    *take* is ``take_tracks(recording)``, worked out here when not given.
    """
    from_video = recording.suffix.lower() == ".mp4"
    day = f"{when:%Y-%m-%d}" if when else ""
    jobs: list[ConversionJob] = []
    outputs: list[Path] = []
    has_mix, available = take if take is not None else take_tracks(recording)
    wanted = tracks if available and not row.video else "mix"
    if not has_mix and available:
        wanted = "tracks"
    mixed = wanted in ("mix", "both")
    if mixed:
        meta = _metadata(target.stem, day)
        jobs.append(ConversionJob(recording, target, row.spec(meta, from_video=from_video)))
    if wanted in ("tracks", "both"):
        for number, sources, path in available:
            dest = track_target(target, number, sources, row)
            meta = _metadata(dest.stem, day, track=str(number))
            jobs.append(ConversionJob(path, dest, row.spec(meta, from_video=False)))
            outputs.append(dest)
    return SavePlan(tuple(jobs), target, row, mixed, tuple(outputs))


def _metadata(title: str, day: str, *, track: str = "") -> AudioMetadata:
    return AudioMetadata(title=title, year=day, track=track, comment="Recorded with QUILL Capture")


def duration_words(seconds: float) -> str:
    """``12 minutes``, ``1 hour 5 minutes``, ``40 seconds``: a length to listen to."""
    total = int(round(max(0.0, seconds)))
    if total < 60:
        return f"{total} second{'s' if total != 1 else ''}"
    hours, minutes = divmod(int(round(total / 60)), 60)
    parts = []
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes or not hours:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    return " ".join(parts)


def outcome_sentence(plan: SavePlan, seconds: float = 0.0, *, copy: bool = False) -> str:
    """The one sentence a finished save says: ``Saved interview.mp3, MP3 64 kbps, 12 minutes.``"""
    count = len(plan.tracks)
    files = f"{count} track file{'s' if count != 1 else ''}"
    if plan.mixed and count:
        what = f"{plan.target.name} and {files}"
    elif plan.mixed:
        what = plan.target.name
    else:
        what = f"{files} for {plan.target.stem}"
    parts = [("Saved a copy, " if copy else "Saved ") + what, plan.row.spoken]
    if seconds > 0:
        parts.append(duration_words(seconds))
    return ", ".join(parts) + "."


def choice_from_settings(data: Mapping[str, Any]) -> dict[str, str]:
    """The remembered folder, format and tracks from capture-recording.json, checked."""
    folder = data.get("save_folder")
    key = data.get("save_format")
    tracks = data.get("save_tracks")
    choice: dict[str, str] = {}
    if isinstance(folder, str) and folder.strip():
        choice["save_folder"] = folder
    if isinstance(key, str) and key in _BY_KEY:
        choice["save_format"] = key
    if tracks in {key for key, _label in TRACK_CHOICES}:
        choice["save_tracks"] = str(tracks)
    return choice
