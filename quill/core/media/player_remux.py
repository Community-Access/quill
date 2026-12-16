"""Replace book chapters with stream copy. Keep audio, video, captions and cover art."""

from __future__ import annotations

import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from quill.core.media.ffmpeg_run import run_ffmpeg
from quill.core.speech.chapters import Chapter
from quill.core.speech.ffmpeg import build_ffmetadata, find_ffmpeg, find_ffprobe

MUXED = {".m4a": "ipod", ".m4b": "ipod", ".mp4": "mp4", ".mka": "matroska"}


def _input(path: Path) -> list[str]:
    kind = "matroska" if path.suffix.lower() == ".mka" else "mov"
    return ["-protocol_whitelist", "file", "-f", kind, "-i", str(path.absolute())]


def _inspect(path: Path) -> dict[str, Any]:
    tool = find_ffprobe()
    if not tool:
        raise OSError("Reading chapters needs FFprobe.")
    result = run_ffmpeg(
        [tool, "-v", "error", "-show_streams", "-show_chapters", "-of", "json", *_input(path)],
        timeout_seconds=120,
    )
    if not result.ok:
        raise OSError("FFprobe could not verify the recording.")
    report: dict[str, Any] = json.loads(result.stdout)
    if not any(s["codec_type"] == "audio" for s in report.get("streams", [])):
        raise ValueError("The recording has no audio track.")
    return report


def _streams(report: dict[str, Any]) -> list[dict[str, Any]]:
    # FFmpeg generates a QuickTime text data stream for the new chapter table.
    # Exclude just that old table, never timed text subtitles or arbitrary data.
    streams = []
    for s in report["streams"]:
        if (
            report.get("chapters")
            and s["codec_type"] == "data"
            and s.get("codec_tag_string") == "text"
            and s.get("tags", {}).get("handler_name") in {"SubtitleHandler", "ChapterHandler"}
        ):
            continue
        streams.append(s)
    return streams


def _inventory(report: dict[str, Any]) -> Counter[tuple[Any, ...]]:
    fields = ("codec_type", "codec_name", "sample_rate", "channels", "width", "height")
    return Counter(
        (
            *(s.get(key) for key in fields),
            *(s.get("tags", {}).get(tag, "") for tag in ("language", "title", "filename")),
            *(
                s.get("disposition", {}).get(key, 0)
                for key in ("attached_pic", "forced", "visual_impaired")
            ),
        )
        for s in _streams(report)
    )


def _restore_atoms(source: Path, target: Path) -> None:
    """MP4 tags such as freeform fields and multiple covers may be unknown to FFmpeg."""
    from mutagen.mp4 import MP4

    existing = MP4(str(source)).tags
    if existing is None:
        return
    updated = MP4(str(target))
    if updated.tags is None:
        updated.add_tags()
    updated.tags.clear()
    updated.tags.update(existing)
    updated.save()
    if dict(MP4(str(target)).tags or {}) != dict(existing):
        raise OSError("The copied recording did not retain all MP4 tags.")


def remux_chapters(path: Path, rows: list[Chapter]) -> list[Chapter]:
    """Edit only a private working file. Verify the muxer kept all media streams."""
    tool = find_ffmpeg()
    if not tool:
        raise OSError("Saving chapters here needs FFmpeg.")
    suffix = path.suffix.lower()
    before = _inspect(path)
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".quill-chapters-") as folder:
        out = Path(folder) / ("output" + suffix)
        meta = Path(folder) / "marks.txt"
        meta.write_text(
            build_ffmetadata([(c.title, c.start_ms, c.end_ms) for c in rows]),
            encoding="utf-8",
            newline="\n",
        )
        args = [tool, "-nostdin", "-v", "error", "-xerror", *_input(path)]
        if rows:
            args += ["-protocol_whitelist", "file", "-f", "ffmetadata", "-i", str(meta)]
        for stream in _streams(before):
            args += ["-map", "0:" + str(stream["index"])]
        args += [
            "-c",
            "copy",
            "-map_metadata",
            "0",
            "-map_chapters",
            "1" if rows else "-1",
            "-f",
            MUXED[suffix],
            "-n",
            str(out),
        ]
        done = run_ffmpeg(args, timeout_seconds=3600)
        if not done.ok:
            raise OSError("FFmpeg could not copy the recording with the new chapters.")
        if suffix != ".mka":
            _restore_atoms(path, out)
        after = _inspect(out)
        if _inventory(before) != _inventory(after):
            raise OSError("The working copy would change the recording's tracks.")
        checked = [
            Chapter(
                i,
                entry.get("tags", {}).get("title", ""),
                round(float(entry["start_time"]) * 1000),
                round(float(entry["end_time"]) * 1000),
            )
            for i, entry in enumerate(after.get("chapters", []))
        ]
        os.replace(out, path)
    return checked
