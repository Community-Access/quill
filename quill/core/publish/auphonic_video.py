"""Video through Quill Converter's Process with Auphonic (#2200, 2026-12-21).

Auphonic takes a video file as a production's input, processes its sound, and
can hand back the video with the processed sound in it. Until now Quill
Converter refused every video ("this sends sound only"). It now sends the
**whole video file** for a separate production -- one file or a batch -- the way
Accessible Auphonic does for its Singletrack and Batch pages. A multitrack
production still takes sound files only, as that program's guide says
("Browse for multitrack audio files").

Because the picture leaves the computer and a video is large, this module owns
the words and the guards around that:

* **What counts as a video.** A file whose picture ffprobe found, or, when
  ffprobe cannot be asked, one of :data:`VIDEO_INPUT_EXTENSIONS`.
* **The size guard.** :data:`UPLOAD_LIMIT_BYTES` is Quill Converter's own
  ceiling for one upload unless the person changed it in Preferences
  (:func:`quill.core.publish.auphonic_results.limit_bytes`), checked when the
  queue is inspected and again just before a production is created
  (:func:`size_refusal`). The upload itself is streamed a block at a time by
  the shared client; nothing here reads a file.
* **The consent words.** :func:`consent_lines` says plainly that the video is
  uploaded, how large each one is, at least how much credit each one uses, what
  comes back, and that Auphonic's terms decide how long it keeps the video.
* **The result.** :func:`results` keeps a video result for a production whose
  input was a video; a sound-only production keeps leaving videos out.

UNVERIFIED against a live Auphonic account, every one of them (no account, no
upload and no network were used to write this; the local fake stood in):

* that the JSON API's upload route takes a video in the same ``input_file``
  field as a sound file;
* the input endings in :data:`VIDEO_INPUT_EXTENSIONS` (a short list of common
  containers; the rest are refused in words, with the local conversion named);
* the output format name :data:`VIDEO_FORMAT` (``"video"``). Only that name is
  sent: no ending, no bit rate and no other video setting is guessed, so
  Auphonic chooses the container;
* how a finished production describes a video result (``format`` ``"video"``,
  or no format and a video ending);
* any per-file or per-account upload limit. None is known, so
  :data:`UPLOAD_LIMIT_BYTES` is Quill Converter's own number, not Auphonic's.

Pure apart from reading a file's size. wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.publish.auphonic import is_result_url
from quill.core.publish.auphonic_credit import MINIMUM_SECONDS, billed_seconds
from quill.core.publish.auphonic_outputs import OUTPUT_CHOICES as OUTPUT_FORMATS

#: What a production's input was; kept with pending work and in the history.
AUDIO = "audio"
VIDEO = "video"

#: The video files sent as they are (UNVERIFIED, see the module docstring).
#: Any other video ending is refused with the suggestion to convert it to MP4
#: first, which Quill Converter does on this computer.
VIDEO_INPUT_EXTENSIONS: frozenset[str] = frozenset({
    ".mp4",
    ".m4v",
    ".mov",
    ".mkv",
    ".webm",
    ".avi",
})
#: Auphonic's output format for "the video, with the processed sound"
#: (UNVERIFIED). Sent bare: ``{"format": "video"}``.
VIDEO_FORMAT = "video"
VIDEO_FORMAT_LABEL = "Video, with the processed sound"
#: The most Quill Converter sends in one upload. Its own ceiling -- Auphonic
#: publishes no limit this could be checked against (UNVERIFIED) -- so that a
#: file queued by mistake is refused before the upload instead of hours into it.
UPLOAD_LIMIT_BYTES = 8 * 1024 * 1024 * 1024

_RESULT_ENDINGS = frozenset(ending.lstrip(".") for ending in VIDEO_INPUT_EXTENSIONS)


@dataclass(frozen=True, slots=True)
class VideoInput:
    """One queued video: its size, and its length when ffprobe could read it."""

    path: Path
    size: int = 0
    seconds: float | None = None


# -- words ------------------------------------------------------------------------


def size_words(size: int) -> str:
    """``1288490188`` -> ``"1.2 GB"``: a size a person can weigh."""
    value = float(max(size, 0))
    for unit in ("bytes", "KB", "MB"):
        if value < 1024:
            return f"{int(value)} {unit}" if unit == "bytes" else f"{value:.0f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def _minutes(seconds: float) -> str:
    whole = max(1, -(-int(seconds) // 60))  # rounded up: never promise less
    return f"{whole} minute{'s' if whole != 1 else ''}"


def credit_words(seconds: float | None) -> str:
    """At least how much credit a production of this length uses."""
    if seconds is None or seconds <= 0:
        return (
            f"at least {_minutes(MINIMUM_SECONDS)} of Auphonic credit, and more if it is "
            "longer: its length could not be read"
        )
    return f"at least {_minutes(billed_seconds(seconds))} of Auphonic credit"


# -- which files ------------------------------------------------------------------


def is_video(videos: Iterable[VideoInput], path: Path) -> bool:
    return any(item.path == path for item in videos)


def kind_of(videos: Iterable[VideoInput], path: Path) -> str:
    return VIDEO if is_video(videos, path) else AUDIO


def list_names(videos: Sequence[VideoInput], files: Iterable[Path]) -> list[str]:
    """The rows of Files to send: a video says so."""
    return [f"{p.name} (video)" if is_video(videos, p) else p.name for p in files]


def format_rows(videos: Sequence[VideoInput]) -> tuple[tuple[str, str], ...]:
    """Output format's rows: the preset's own, each sound format, and -- only
    when a video is queued -- the video with its processed sound."""
    rows = (("", "Use the preset's outputs"), *OUTPUT_FORMATS.items())
    return (*rows, (VIDEO_FORMAT, VIDEO_FORMAT_LABEL)) if videos else rows


# -- guards -----------------------------------------------------------------------


def too_large(size: int, *, limit: int | None = None) -> str:
    """Why a file of *size* is not uploaded, in words; ``""`` when it is."""
    ceiling = UPLOAD_LIMIT_BYTES if limit is None else limit
    if size <= ceiling:
        return ""
    return (
        f"it is {size_words(size)}, and Quill Converter sends at most "
        f"{size_words(ceiling)} in one upload (File, Preferences changes that limit)"
    )


def size_refusal(paths: Iterable[Path], *, limit: int | None = None) -> str:
    """A sentence naming the first of *paths* over the limit; ``""`` when none is.

    Asked again just before a production is created: the file may have grown
    since the queue was checked. A file that has gone fails its own upload, in
    its own words.
    """
    for path in paths:
        try:
            reason = too_large(path.stat().st_size, limit=limit)
        except OSError:
            continue
        if reason:
            return f"{path.name} was not uploaded: {reason}."
    return ""


def problem(
    multitrack: bool, output_format: str, videos: Sequence[VideoInput], files: Sequence[Path]
) -> str:
    """Why these files cannot be sent this way, in words; ``""`` when they can."""
    from quill.core.audio.formats import VIDEO_EXTENSIONS

    if multitrack:
        found = [p for p in files if is_video(videos, p) or p.suffix.lower() in VIDEO_EXTENSIONS]
        if found:
            names = _names(found)
            return (
                "A multitrack production takes sound files only, and "
                f"{names} {'is a video' if len(found) == 1 else 'are videos'}. Send the "
                "files as separate productions, or remove the video in Multitrack Tracks."
            )
    if output_format == VIDEO_FORMAT:
        if multitrack:
            return "A multitrack production saves sound; choose a sound format for it."
        sound = [p for p in files if not is_video(videos, p)]
        if sound:
            return (
                "The video output needs every file to be a video, and "
                f"{_names(sound)} {'is a sound file' if len(sound) == 1 else 'are sound files'}. "
                "Choose a sound format or the preset's outputs, or send the videos on their own."
            )
    return ""


def _names(paths: Sequence[Path]) -> str:
    shown = ", ".join(p.name for p in paths[:3])
    return shown if len(paths) <= 3 else f"{shown} and {len(paths) - 3} more"


# -- the consent ------------------------------------------------------------------


def consent_lines(
    videos: Sequence[VideoInput], files: Sequence[Path], output_format: str
) -> list[str]:
    """The confirmation's video paragraph; empty when no video is being sent."""
    sent = [item for item in videos if item.path in files]
    if not sent:
        return []
    count = len(sent)
    lines = [
        f"Video: {count} of these files {'is a video' if count == 1 else 'are videos'}. "
        "The whole video file is uploaded, the picture as well as the sound, so the "
        "picture leaves this computer too. Auphonic's own terms decide how long it "
        "keeps the video.",
    ]
    lines += [
        f"  {item.path.name}: {size_words(item.size)} to upload, {credit_words(item.seconds)}."
        for item in sent
    ]
    if count > 1:
        lines.append(f"Video to upload in all: {size_words(sum(item.size for item in sent))}.")
    lines.append(
        "A large upload can take a long time. Stopping during an upload cancels it: "
        "the production is never started and uses no credit."
    )
    if output_format == VIDEO_FORMAT:
        lines.append("Each video comes back as a video with the processed sound in it.")
    elif output_format:
        lines.append(
            "Only sound comes back for a video in the format you chose; the picture is "
            "uploaded but not returned."
        )
    else:
        lines.append(
            "What comes back for a video is up to the preset: a video only if the preset "
            "asks for one, otherwise its sound."
        )
    return [*lines, ""]


# -- the result -------------------------------------------------------------------


def _is_video_result(output: dict[str, object]) -> bool:
    fmt = str(output.get("format", "")).lower()
    if fmt:
        return fmt == VIDEO_FORMAT
    ending = str(output.get("ending", "")).lower().lstrip(".")
    if not ending:
        name = str(output.get("filename", ""))
        ending = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return ending in _RESULT_ENDINGS


def results(client: Any, status: Any, kind: str) -> tuple[Any, int, str]:
    """The results to download, how many were left out, and what was wanted.

    The client's own ``audio_results`` decides everything for a sound
    production. For a video production (*kind* is :data:`VIDEO`) the video
    results on Auphonic's own host are kept too, in the order Auphonic listed
    them. The last value names what a production with nothing to save lacked.
    """
    kept, left_out = client.audio_results(status)
    if kind != VIDEO:
        return kept, left_out, "sound"
    wanted = [
        output
        for output in status.output_files
        if output in kept.output_files
        or (_is_video_result(output) and is_result_url(str(output.get("download_url", ""))))
    ]
    kept.output_files = wanted
    return kept, len(status.output_files) - len(wanted), "video or sound"
