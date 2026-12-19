"""Silence detection: auto-chapter proposals and per-file silence trimming.

wx-free, strict-typed. Ported from ChapterForge (``s:\\code99\\forum``, MIT) and
re-based on QUILL's ffmpeg/safe_subprocess idioms. Two surfaces:

- :func:`detect_silence_chapters` — split one long recording into a proposed
  chapter list at detected silences (ffmpeg ``silencedetect``). The proposal is
  always reviewed by the user in the Chapter Workbench, never applied blind.
- :func:`build_silence_trim_command` / :func:`trim_silence` — remove leading
  and trailing silence from a file before it is merged into a book. The ends
  are found by a streaming ``silencedetect`` pass and cut with ``atrim``; the
  old ``areverse`` pair held the whole decoded file in memory (#3386).

The argv builders are pure and unit-tested; only the runners touch ffmpeg.
"""

from __future__ import annotations

import re
from pathlib import Path

from quill.core.speech.chapters import Chapter
from quill.core.speech.ffmpeg import INSTALL_HINT, TranscodeError, find_ffmpeg

_SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
_SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.]+)")
_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):([0-9.]+)")

#: How close to the start or the end a silence must reach to count as the
#: file's leading or trailing silence (seconds; covers rounding in the log).
_EDGE_TOLERANCE_S = 0.05


def build_silence_detect_command(
    ffmpeg: str, path: Path, *, noise_db: float, min_silence_s: float
) -> list[str]:
    """The ffmpeg argv that scans *path* for silences (output parsed from stderr)."""
    return [
        ffmpeg,
        "-hide_banner",
        "-nostdin",
        "-i",
        str(path),
        "-af",
        f"silencedetect=noise={noise_db}dB:d={min_silence_s}",
        "-f",
        "null",
        "-",
    ]


def parse_silence_log(text: str) -> list[tuple[float, float]]:
    """Pair each ``silence_start`` with its following ``silence_end`` (seconds).

    A trailing start with no end (silence running to EOF) pairs with itself so
    the midpoint lands at the silence start.
    """
    starts = [float(m) for m in _SILENCE_START_RE.findall(text)]
    ends = [float(m) for m in _SILENCE_END_RE.findall(text)]
    pairs: list[tuple[float, float]] = []
    ei = 0
    for s in starts:
        while ei < len(ends) and ends[ei] < s:
            ei += 1
        if ei < len(ends):
            pairs.append((s, ends[ei]))
            ei += 1
        else:
            pairs.append((s, s))
    return pairs


def propose_chapters_from_silences(
    silences: list[tuple[float, float]],
    total_ms: int,
    *,
    min_chapter_ms: int = 5000,
    title_prefix: str = "Chapter",
) -> list[Chapter]:
    """Turn silence pairs into a contiguous chapter proposal over ``[0, total_ms]``.

    A boundary is placed at the midpoint of each silence; boundaries that would
    create a chapter shorter than *min_chapter_ms* are merged into the previous
    one. Always returns at least one chapter spanning the whole file.
    """
    splits: list[int] = []
    for start_s, end_s in silences:
        mid_ms = int(round((start_s + end_s) / 2.0 * 1000))
        if 0 < mid_ms < total_ms:
            splits.append(mid_ms)

    boundaries = [0, *sorted(set(splits)), total_ms]
    merged = [boundaries[0]]
    for b in boundaries[1:-1]:
        if b - merged[-1] >= min_chapter_ms:
            merged.append(b)
    merged.append(total_ms)
    # A too-short final chapter folds back into the one before it.
    if len(merged) > 2 and merged[-1] - merged[-2] < min_chapter_ms:
        merged.pop(-2)

    return [
        Chapter(index=i, title=f"{title_prefix} {i + 1}", start_ms=merged[i], end_ms=merged[i + 1])
        for i in range(len(merged) - 1)
    ]


def detect_silence_chapters(
    path: Path,
    *,
    noise_db: float = -30.0,
    min_silence_s: float = 0.8,
    min_chapter_ms: int = 5000,
    title_prefix: str = "Chapter",
    timeout_seconds: float | None = None,
) -> list[Chapter]:
    """Scan *path* and propose chapters at its silences.

    *timeout_seconds* defaults to one that grows with the recording
    (:func:`quill.core.speech.chapter_proposals.scan_timeout_seconds`): the
    fixed ten minutes it used to be stopped a long lecture's scan part-way.

    Raises :class:`TranscodeError` when ffmpeg is unavailable, the file's
    duration cannot be read, or the scan fails.
    """
    from quill.core.media.ffmpeg_run import FfmpegRunError, run_ffmpeg
    from quill.core.speech.chapter_proposals import scan_timeout_seconds
    from quill.core.speech.ffmpeg import probe_duration_ms

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise TranscodeError(f"ffmpeg is not installed. {INSTALL_HINT}")
    total_ms = probe_duration_ms(path)
    if total_ms <= 0:
        raise TranscodeError("Could not read the audio file's duration.")
    try:
        completed = run_ffmpeg(
            build_silence_detect_command(
                ffmpeg, path, noise_db=noise_db, min_silence_s=min_silence_s
            ),
            timeout_seconds=(
                timeout_seconds if timeout_seconds is not None else scan_timeout_seconds(total_ms)
            ),
            # Every silence in a long book is a line of this log; keep them all.
            stderr_limit=32 * 1024 * 1024,
        )
    except FfmpegRunError as exc:
        raise TranscodeError(exc.reason) from exc
    silences = parse_silence_log(completed.stderr or "")
    return propose_chapters_from_silences(
        silences, total_ms, min_chapter_ms=min_chapter_ms, title_prefix=title_prefix
    )


def build_silence_trim_command(
    ffmpeg: str,
    source: Path,
    out_path: Path,
    *,
    start_s: float,
    end_s: float,
) -> list[str]:
    """The ffmpeg argv that keeps ``[start_s, end_s)`` of *source*, re-encoded.

    ``atrim`` streams, so nothing is buffered beyond the filter's own frames;
    the bounds come from :func:`silence_trim_bounds`.
    """
    return [
        ffmpeg,
        "-hide_banner",
        "-nostdin",
        "-i",
        str(source),
        "-af",
        f"atrim=start={start_s:.6f}:end={end_s:.6f},asetpts=PTS-STARTPTS",
        "-y",
        str(out_path),
    ]


def parse_log_duration_s(text: str) -> float:
    """The input duration ffmpeg printed (``Duration: HH:MM:SS.xx``), or 0.0."""
    found = _DURATION_RE.search(text)
    if found is None:
        return 0.0
    hours, minutes, seconds = found.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def silence_trim_bounds(
    silences: list[tuple[float, float]], total_s: float, *, keep_s: float
) -> tuple[float, float]:
    """The ``(start, end)`` to keep once head and tail silence are trimmed.

    Same effect as the old ``silenceremove`` / ``areverse`` pair: a leading or
    trailing silence longer than *keep_s* is cut down to *keep_s*; shorter ones,
    and every pause inside the speech, are left alone. A silence that runs to
    the end of the file may be logged with no end; :func:`parse_silence_log`
    pairs it with its own start.
    """
    start, end = 0.0, total_s
    if not silences or total_s <= 0:
        return start, end
    first_start, first_end = silences[0]
    if first_start <= _EDGE_TOLERANCE_S:
        start = max(0.0, first_end - keep_s)
    last_start, last_end = silences[-1]
    runs_to_eof = last_end <= last_start or last_end >= total_s - _EDGE_TOLERANCE_S
    if runs_to_eof:
        end = min(total_s, last_start + keep_s)
    if end <= start:  # nothing but silence: keep the allowance, as before
        return 0.0, min(total_s, keep_s)
    return start, end


def trim_silence(
    source: Path, out_path: Path, *, noise_db: float = -45.0, min_silence_s: float = 0.35
) -> Path:
    """Write a head/tail silence-trimmed copy of *source* to *out_path*.

    Two streaming passes: ``silencedetect`` finds the ends, then ``atrim``
    cuts them. Neither holds the decoded file in memory (#3386).
    """
    from quill.core.media.ffmpeg_run import FfmpegRunError, run_ffmpeg
    from quill.core.speech.ffmpeg import probe_duration_ms

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise TranscodeError(f"ffmpeg is not installed. {INSTALL_HINT}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        scan = run_ffmpeg(
            build_silence_detect_command(
                ffmpeg, source, noise_db=noise_db, min_silence_s=min_silence_s
            ),
            timeout_seconds=1800.0,
            stderr_limit=32 * 1024 * 1024,
        )
    except FfmpegRunError as exc:
        raise TranscodeError(exc.reason) from exc
    log = scan.stderr or ""
    if scan.returncode != 0:
        raise TranscodeError(f"ffmpeg could not trim silence. {log.strip()[-300:]}".strip())
    total_s = parse_log_duration_s(log) or probe_duration_ms(source) / 1000.0
    if total_s <= 0:
        raise TranscodeError("Could not read the audio file's duration to trim its silence.")
    start_s, end_s = silence_trim_bounds(parse_silence_log(log), total_s, keep_s=min_silence_s)
    try:
        completed = run_ffmpeg(
            build_silence_trim_command(ffmpeg, source, out_path, start_s=start_s, end_s=end_s),
            timeout_seconds=1800.0,
        )
    except FfmpegRunError as exc:
        raise TranscodeError(exc.reason) from exc
    if completed.returncode != 0 or not out_path.is_file():
        detail = (completed.stderr or "").strip()[:300]
        out_path.unlink(missing_ok=True)
        raise TranscodeError(f"ffmpeg could not trim silence. {detail}".strip())
    return out_path
