"""Local packet boundaries and audio stream identity for Player's clip writer."""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any

from quill.core.media.ffmpeg_run import run_ffmpeg
from quill.core.media.playable_formats import PLAYABLE_SUFFIXES
from quill.core.speech.ffmpeg import find_ffprobe

# A recording cannot cause a second input, a playlist or a network fetch.
_DEMUXERS = (
    "mp3,aac,mov,mp4,m4a,3gp,3g2,mj2,ogg,flac,wav,asf,aiff,ape,wv,matroska,webm,"
    "ac3,eac3,dts,amr,au,caf,mpc,mpc8,tta,avi,flv,mpeg,mpegts"
)


def input_options() -> list[str]:
    return ["-protocol_whitelist", "file", "-format_whitelist", _DEMUXERS]


def _inspect(path: Path, audio: int, options: list[str]) -> dict[str, Any]:
    tool = find_ffprobe()
    if not tool:
        raise OSError("Making a clip needs FFprobe.")
    if not path.is_file() or path.suffix.lower() not in PLAYABLE_SUFFIXES or audio < 0:
        raise ValueError("Choose a local recording and an audio track.")
    args = [
        tool,
        "-v",
        "error",
        *input_options(),
        "-select_streams",
        f"a:{audio}",
        *options,
        "-of",
        "json",
        str(path.absolute()),
    ]
    result = run_ffmpeg(args, timeout_seconds=120)
    if not result.ok:
        raise OSError("FFprobe could not read that recording.")
    data: dict[str, Any] = json.loads(result.stdout)
    return data


def _number(value: Any) -> float:
    try:
        n = float(value)
    except (ValueError, TypeError, OverflowError):
        return 0
    return n if isfinite(n) else 0


@dataclass(frozen=True, slots=True)
class ClipAudio:
    codec: str
    rate: int
    channels: int
    bitrate: int
    duration: float
    start: float
    sample_format: str = ""


def audio_info(path: Path, audio: int = 0) -> ClipAudio:
    data = _inspect(
        path,
        audio,
        [
            "-show_entries",
            "stream=codec_name,channels,sample_rate,sample_fmt,bit_rate,duration,start_time:format=duration",
        ],
    )
    tracks = data.get("streams", [])
    if not tracks:
        raise ValueError("This file does not have that audio track.")
    track = tracks[0]
    return ClipAudio(
        str(track["codec_name"]),
        int(_number(track.get("sample_rate"))),
        int(_number(track.get("channels"))),
        int(_number(track.get("bit_rate"))),
        _number(track.get("duration")) or _number(data.get("format", {}).get("duration")),
        _number(track.get("start_time")),
        str(track.get("sample_fmt", "")),
    )


@dataclass(frozen=True, slots=True)
class ClipCut:
    copy: bool
    seek: float
    bitrate: int
    packet: float


def choose_cut(info: ClipAudio, start_ms: int, packets: list[dict[str, Any]]) -> ClipCut:
    """Round reported packet boundaries to the same millisecond scale as the Deck."""
    boundary = 0.0 if start_ms == 0 else None
    total_seconds = 0.0
    total_bytes = 0
    longest = 0.0
    for record in packets:
        duration = _number(record.get("duration_time"))
        if duration > 0:
            total_seconds += duration
            longest = max(longest, duration)
            total_bytes += int(_number(record.get("size")))
        if start_ms and record.get("pts_time") not in (None, "N/A"):
            at = _number(record["pts_time"]) - info.start
            if round(at * 1000) == start_ms:
                boundary = at
    estimate = round(total_bytes * 8 / total_seconds) if total_seconds else 0
    return ClipCut(
        boundary is not None,
        boundary if boundary is not None else start_ms / 1000,
        info.bitrate or estimate,
        longest,
    )


def inspect_cut(path: Path, audio: int, info: ClipAudio, start_ms: int) -> ClipCut:
    start = max(0, start_ms / 1000 + info.start - 1.5)
    end = start_ms / 1000 + info.start + 1.5
    result = _inspect(
        path,
        audio,
        [
            "-read_intervals",
            f"{start:.6f}%{end:.6f}",
            "-show_entries",
            "packet=pts_time,duration_time,size",
        ],
    )
    return choose_cut(info, start_ms, result.get("packets", []))
