"""Chapter audio and chapter transcripts (Podcast PR 6).

Three things the Chapter List does with a chapter's *sound*, without a window:

* **Save it as a file** (:func:`cut_chapter`), MP3 by default and "same format as
  the original" as the second choice, tagged with the podcast, episode and
  chapter. ffmpeg does the cutting; it is found by
  :func:`quill.core.speech.ffmpeg.find_ffmpeg`, which only ever returns an
  allow-listed executable.
* **Join several** (:func:`join_files`) into one.
* **Transcribe just that chapter** (:func:`transcribe_chapter`), cached per
  episode and chapter, or **take it from the episode's transcript** when there
  already is one (:func:`cues_between`) -- no speech engine needed for that.

Everything that runs a program or an engine takes it as a parameter, so a test
proves the command lines and the flow without ffmpeg or a model. The file name
pattern is ``{podcast} - {episode} - {chapter title}`` and is cleaned for
Windows: no reserved characters, no trailing dot or space, no device names.
"""

from __future__ import annotations

import os
import re
import tempfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cues_to_vtt,
    load_cached_transcript_vtt,
    parse_transcript_cues,
    save_cached_transcript_vtt,
)

__all__ = [
    "DEFAULT_PATTERN",
    "ChapterAudioError",
    "ChapterTags",
    "chapter_cache_key",
    "chapter_recording",
    "chapter_file_name",
    "cues_between",
    "cut_args",
    "cut_chapter",
    "join_args",
    "join_files",
    "publish_audio",
    "save_cut",
    "transcribe_chapter",
]

DEFAULT_PATTERN = "{podcast} - {episode} - {chapter}"
FORMAT_MP3 = "mp3"
FORMAT_ORIGINAL = "original"

_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_DEVICE = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])$", re.IGNORECASE)
_MAX_NAME = 120


class ChapterAudioError(CodedError):
    """A chapter file or transcript could not be made; the message is for the listener."""

    code = "QUILL-PODCASTS-CHAPTER-AUDIO"


@dataclass(frozen=True, slots=True)
class ChapterTags:
    """What is written into the file so it names where it came from."""

    podcast: str = ""
    episode: str = ""
    chapter: str = ""
    track: int = 0
    tracks: int = 0

    def as_args(self) -> list[str]:
        pairs = [
            ("title", self.chapter),
            ("artist", self.podcast),
            ("album", self.episode),
            ("track", f"{self.track}/{self.tracks}" if self.track and self.tracks else ""),
        ]
        args: list[str] = []
        for key, value in pairs:
            if value:
                args += ["-metadata", f"{key}={value}"]
        return args


NO_TAGS = ChapterTags()


def _clean(text: str) -> str:
    text = _BAD.sub(" ", text)
    text = " ".join(text.split()).strip(" .")
    return text


def chapter_file_name(
    pattern: str, *, podcast: str, episode: str, chapter: str, ext: str, index: int = 0
) -> str:
    """The file name for a chapter: the pattern filled in and made safe for Windows."""
    try:
        name = (pattern or DEFAULT_PATTERN).format(
            podcast=_clean(podcast) or "Podcast",
            episode=_clean(episode) or "Episode",
            chapter=_clean(chapter) or "Untitled",
            n=index,
        )
    except (KeyError, IndexError, ValueError):
        name = DEFAULT_PATTERN.format(
            podcast=_clean(podcast) or "Podcast",
            episode=_clean(episode) or "Episode",
            chapter=_clean(chapter) or "Untitled",
        )
    name = _clean(name)[:_MAX_NAME].strip(" .") or "Chapter"
    if _DEVICE.match(name):
        name = f"{name}_"
    return f"{name}.{ext.lstrip('.')}"


def _seconds(ms: int) -> str:
    return f"{max(0, ms) / 1000:.3f}"


def cut_args(
    ffmpeg: str,
    source: Path,
    target: Path,
    start_ms: int,
    end_ms: int,
    *,
    fmt: str,
    tags: ChapterTags,
    audio_filter: str = "",
) -> list[str]:
    """The ffmpeg command line that cuts ``[start_ms, end_ms)`` of *source* into *target*.

    ``end_ms <= start_ms`` means "to the end". MP3 re-encodes with libmp3lame
    (the same encoder Converter uses); "original" copies the stream untouched.
    """
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(source)]
    args += ["-ss", _seconds(start_ms)]
    if end_ms > start_ms:
        args += ["-to", _seconds(end_ms)]
    args += ["-vn", "-map_metadata", "-1"]
    if audio_filter:
        args += ["-af", audio_filter]
    if fmt == FORMAT_ORIGINAL:
        # A filter needs the audio decoded, so the container's own encoder is used.
        if not audio_filter:
            args += ["-c:a", "copy"]
    else:
        args += ["-c:a", "libmp3lame", "-q:a", "2"]
    args += tags.as_args()
    args.append(str(target))
    return args


def _run(runner: Callable[..., Any], args: list[str], timeout: float = 600.0) -> None:
    try:
        result = runner(args, timeout_seconds=timeout)
    except Exception as error:  # noqa: BLE001 - a missing or failing tool is an answer
        raise ChapterAudioError(f"ffmpeg could not run: {error}") from error
    if getattr(result, "returncode", 0) != 0:
        detail = " ".join(str(getattr(result, "stderr", "") or "").split())[:200]
        raise ChapterAudioError(f"ffmpeg could not cut that chapter. {detail}".strip())


def cut_chapter(
    source: Path,
    target: Path,
    start_ms: int,
    end_ms: int,
    *,
    fmt: str = FORMAT_MP3,
    tags: ChapterTags = NO_TAGS,
    ffmpeg: str | None = None,
    runner: Callable[..., Any] | None = None,
    audio_filter: str = "",
) -> Path:
    """Write one chapter of *source* to *target*; returns *target*."""
    tool = ffmpeg or _find_ffmpeg()
    run = runner or _default_runner()
    target.parent.mkdir(parents=True, exist_ok=True)
    _run(
        run,
        cut_args(
            tool, source, target, start_ms, end_ms, fmt=fmt, tags=tags, audio_filter=audio_filter
        ),
    )
    if not target.is_file():
        raise ChapterAudioError("ffmpeg finished but wrote no file.")
    return target


def publish_audio(staged: Path, target: Path, *, replace: bool) -> Path:
    """Claim a free name atomically. Only an approved single-file save may replace."""
    if replace:
        return staged.replace(target)
    from quill.core.safe_paths import unique_path

    for _ in range(32):
        candidate = unique_path(target.parent, target.name)
        try:
            if os.name == "nt":
                staged.rename(candidate)  # Windows refuses a concurrent destination.
            else:
                os.link(staged, candidate)
        except FileExistsError:
            continue
        return candidate
    raise ChapterAudioError("The folder kept changing. Try saving to another folder.")


def save_cut(
    source: Path,
    target: Path,
    start_ms: int,
    end_ms: int,
    *,
    fmt: str,
    tags: ChapterTags,
    replace: bool,
    audio_filter: str = "",
) -> Path:
    """Keep partial encodes away from the destination and the original episode."""
    if replace and source.resolve() == target.resolve():
        raise ChapterAudioError("Choose a different name to keep the original episode.")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".quill-audio-") as scratch:
        staged = Path(scratch) / f"cut{target.suffix}"
        cut_chapter(source, staged, start_ms, end_ms, fmt=fmt, tags=tags, audio_filter=audio_filter)
        return publish_audio(staged, target, replace=replace)


def join_args(
    ffmpeg: str, list_file: Path, target: Path, *, fmt: str, tags: ChapterTags
) -> list[str]:
    args = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
    ]  # fmt: skip
    args += ["-map_metadata", "-1"]
    args += ["-c:a", "copy"] if fmt == FORMAT_ORIGINAL else ["-c:a", "libmp3lame", "-q:a", "2"]
    args += tags.as_args()
    args.append(str(target))
    return args


def _concat_line(path: Path) -> str:
    escaped = str(path).replace("\\", "/").replace("'", r"'\''")
    return f"file '{escaped}'"


def join_files(
    files: Sequence[Path],
    target: Path,
    *,
    fmt: str = FORMAT_MP3,
    tags: ChapterTags = NO_TAGS,
    ffmpeg: str | None = None,
    runner: Callable[..., Any] | None = None,
) -> Path:
    """Join already-cut chapter files, in order, into *target*."""
    if not files:
        raise ChapterAudioError("There is nothing to join.")
    tool = ffmpeg or _find_ffmpeg()
    run = runner or _default_runner()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="quill-join-") as scratch:
        listing = Path(scratch) / "list.txt"
        listing.write_text("\n".join(_concat_line(f) for f in files) + "\n", encoding="utf-8")
        _run(run, join_args(tool, listing, target, fmt=fmt, tags=tags))
    if not target.is_file():
        raise ChapterAudioError("ffmpeg finished but wrote no file.")
    return target


def _find_ffmpeg() -> str:
    from quill.core.speech.ffmpeg import find_ffmpeg

    tool = find_ffmpeg()
    if not tool:
        raise ChapterAudioError(
            "Saving a chapter needs ffmpeg, which QUILL could not find. "
            "Install it from Tools > Speech, then try again."
        )
    return tool


def _default_runner() -> Callable[..., Any]:
    from quill.stability.safe_subprocess import run_subprocess_safely

    return run_subprocess_safely


# -- transcripts ----------------------------------------------------------------


def cues_between(
    cues: Sequence[TranscriptCue], start_ms: int, end_ms: int, *, rebase: bool = False
) -> list[TranscriptCue]:
    """The cues that fall inside a chapter; ``end_ms <= start_ms`` means to the end.

    A cue belongs to the chapter in which it *starts*. With *rebase* the times
    are shifted so the chapter begins at zero (a transcript of the clip alone).
    """
    last = end_ms if end_ms > start_ms else None
    kept = [c for c in cues if c.start_ms >= start_ms and (last is None or c.start_ms < last)]
    if not rebase:
        return kept
    return [
        TranscriptCue(c.start_ms - start_ms, c.end_ms - start_ms, c.text, c.speaker) for c in kept
    ]


def chapter_cache_key(episode_guid: str, start_ms: int) -> str:
    """The cache key for one chapter's transcript, beside the episode's own."""
    return f"{episode_guid}#chapter-{start_ms}"


@contextmanager
def chapter_recording(
    source: Path,
    start_ms: int,
    end_ms: int,
    *,
    ffmpeg: str | None = None,
    runner: Callable[..., Any] | None = None,
) -> Iterator[Path]:
    """Provide just the selected audio, with no inherited tags. Zero means to EOF."""
    if start_ms < 0 or (end_ms and end_ms <= start_ms):
        raise ChapterAudioError("Choose a chapter with an end after its start.")
    tool = ffmpeg or _find_ffmpeg()
    run = runner or _default_runner()
    with tempfile.TemporaryDirectory(prefix="quill-chapter-") as scratch:
        wav = Path(scratch) / "chapter.wav"
        args = [tool, "-y", "-hide_banner", "-loglevel", "error", "-i", str(source)]
        args += ["-ss", _seconds(start_ms)]
        if end_ms > start_ms:
            args += ["-to", _seconds(end_ms)]
        args += ["-map_metadata", "-1", "-vn", "-ac", "1", "-ar", "16000", str(wav)]
        _run(run, args)
        yield wav


def transcribe_chapter(
    source: Path,
    start_ms: int,
    end_ms: int,
    *,
    show_id: str,
    episode_guid: str,
    progress: Callable[[str], None],
    cancelled: Callable[[], bool],
    transcriber: Callable[..., Any] | None = None,
    ffmpeg: str | None = None,
    runner: Callable[..., Any] | None = None,
    language: str | None = None,
) -> list[TranscriptCue]:
    """Transcribe only this chapter of *source*; cached, cancellable, in words.

    The cut is a 16 kHz mono WAV in a scratch folder (deleted afterwards), the
    shape speech engines want. Times in the result are in the *episode's* time,
    so the cues sit where they were spoken. A cached result for the same chapter
    is returned without running anything.
    """
    key = chapter_cache_key(episode_guid, start_ms)
    cached = load_cached_transcript_vtt(show_id, key)
    if cached.strip():
        progress("Using the transcript already made for this chapter.")
        return parse_transcript_cues(cached.encode("utf-8"), "text/vtt")
    tool = ffmpeg or _find_ffmpeg()
    run = runner or _default_runner()
    engine: Callable[..., Any]
    if transcriber is None:
        from quill.core.speech.transcribe import transcribe_audio_file

        engine = transcribe_audio_file
    else:
        engine = transcriber
    progress("Cutting out the chapter's audio.")
    with chapter_recording(source, start_ms, end_ms, ffmpeg=tool, runner=run) as wav:
        if cancelled():
            raise ChapterAudioError("Cancelled.")
        progress("Turning the chapter into words. This can take a few minutes.")
        result = engine(wav, language=language, output_timestamps=True)
        if cancelled():
            raise ChapterAudioError("Cancelled.")
    cues = [
        TranscriptCue(
            start_ms + int(round(s.start_seconds * 1000)),
            start_ms + int(round(s.end_seconds * 1000)),
            str(s.text).strip(),
            str(getattr(s, "speaker", "") or ""),
        )
        for s in getattr(result, "segments", ())
        if str(s.text).strip()
    ]
    if not cues and str(getattr(result, "full_text", "")).strip():
        length = max(end_ms, start_ms + 1000)
        cues = [TranscriptCue(start_ms, length, str(result.full_text).strip())]
    if cues:
        save_cached_transcript_vtt(show_id, key, cues_to_vtt(cues))
    progress(f"Transcript ready: {sum(len(c.text.split()) for c in cues)} words.")
    return cues
