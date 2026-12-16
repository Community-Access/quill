"""Make a new clip of the selected audio track. Never open the source for writing."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from quill.core.audio.sections import Section
from quill.core.media.clips import MIN_CLIP_MS, Clip
from quill.core.media.ffmpeg_run import run_ffmpeg
from quill.core.media.player_clip_probe import (
    ClipAudio,
    ClipCut,
    audio_info,
    input_options,
    inspect_cut,
)
from quill.core.media.player_clips import PlayerClips, PlayerMarks
from quill.core.media.player_edits import place_new_file
from quill.core.speech.ffmpeg import find_ffmpeg


@dataclass(frozen=True, slots=True)
class ClipResult:
    path: Path
    copied: bool
    indexed: bool

    def message(self) -> str:
        detail = "Audio copied." if self.copied else "Audio encoded for the marked start."
        if not self.indexed:
            detail += " Could not add this file to Clips. Open the saved file to play it."
        return f"Saved {self.path.name} in {self.path.parent}. {detail}"


# Only known audio encoders are offered. A source codec name is never a command.
_ENCODERS = {
    "aac": "aac",
    "mp2": "mp2",
    "mp3": "libmp3lame",
    "opus": "libopus",
    "vorbis": "libvorbis",
    "ac3": "ac3",
    "eac3": "eac3",
    "wmav1": "wmav1",
    "wmav2": "wmav2",
    "speex": "libspeex",
    "amr_nb": "libopencore_amrnb",
}
_LOSSLESS = {
    "alac",
    "flac",
    "tta",
    "wavpack",
    "pcm_s16le",
    "pcm_s16be",
    "pcm_s24le",
    "pcm_s24be",
    "pcm_s32le",
    "pcm_s32be",
    "pcm_f32le",
    "pcm_f32be",
    "pcm_f64le",
    "pcm_f64be",
    "pcm_u8",
    "pcm_s8",
    "pcm_alaw",
    "pcm_mulaw",
}
_MUX = {
    ".m4a": "ipod",
    ".m4b": "ipod",
    ".m4v": "mp4",
    ".mp4": "mp4",
    ".mka": "matroska",
    ".mkv": "matroska",
    ".wma": "asf",
    ".wmv": "asf",
    ".oga": "ogg",
    ".spx": "ogg",
    ".aif": "aiff",
    ".aac": "adts",
    ".ts": "mpegts",
}


def _encoding(info: ClipAudio, cut: ClipCut) -> list[str]:
    if cut.copy:
        return ["-c:a", "copy"]
    if info.codec in _LOSSLESS:
        return ["-c:a", info.codec]
    encoder = _ENCODERS.get(info.codec)
    if not encoder:
        raise ValueError("No matching encoder is available for this audio. Try a frame boundary.")
    if cut.bitrate <= 0:
        raise ValueError("The source bit rate is unavailable. Try a frame boundary.")
    return ["-c:a", encoder, "-b:a", str(cut.bitrate)]


def clip_command(
    tool: str, part: Section, output: Path, audio: int, info: ClipAudio, cut: ClipCut
) -> list[str]:
    """A packet-aligned cut is a stream copy. Trim decoded samples at other positions."""
    args = [tool, "-nostdin", "-v", "error", "-xerror", *input_options()]
    seek = ["-ss", f"{cut.seek:.6f}"]
    if not cut.copy:
        args += seek
    args += ["-i", str(part.source.absolute())]
    if cut.copy:
        args += seek
    args += [
        "-t",
        f"{part.duration_ms / 1000:.3f}",
        "-map",
        f"0:a:{audio}",
        "-map_metadata",
        "-1",
        "-map_metadata:s:a",
        "-1",
        "-map_chapters",
        "-1",
        "-vn",
        "-sn",
        "-dn",
        *_encoding(info, cut),
    ]
    fmt = _MUX.get(output.suffix.lower())
    if fmt:
        args += ["-f", fmt]
    args += ["-n", str(output.absolute())]
    return args


def _identity(path: Path) -> tuple[int, int, int, int]:
    info = path.stat()
    if not path.is_file():
        raise ValueError("Choose a local recording.")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _fix_flac_header(tool: str, path: Path, *, interior: bool) -> None:
    """A stream copy inherits the original STREAMINFO count and checksum.

    Decode to a checksum sink to measure the actual copied samples. Mutagen
    replaces STREAMINFO after rebasing. Encoded audio subframes stay intact.
    """
    from mutagen.flac import FLAC

    from quill.core.media.player_flac import rebase_flac

    sizes = rebase_flac(path) if interior else None
    stream = FLAC(str(path))
    if sizes:
        stream.info.min_framesize, stream.info.max_framesize = sizes
    bits = stream.info.bits_per_sample
    pcm = {8: "pcm_s8", 16: "pcm_s16le", 24: "pcm_s24le", 32: "pcm_s32le"}
    args = [
        tool,
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-progress",
        "pipe:1",
        "-nostats",
        *input_options(),
        "-i",
        str(path.absolute()),
        "-map",
        "0:a:0",
        "-af",
        "asetpts=N/SR/TB",
        "-c:a",
        pcm.get(bits, "pcm_s32le"),
        "-f",
        "hash",
        "-hash",
        "md5",
        "-",
    ]
    result = run_ffmpeg(args, timeout_seconds=3600)
    fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if not result.ok or fields.get("progress") != "end" or "MD5" not in fields:
        raise OSError("Could not verify the samples in the FLAC clip.")
    length = round(int(fields["out_time_us"]) * stream.info.sample_rate / 1_000_000)
    if not 0 < length < (1 << 36):
        raise OSError("Could not verify the FLAC clip length.")
    stream.info.total_samples = length
    # FLAC uses zero for an unset signature. Avoid a false digest on non-byte depths.
    stream.info.md5_signature = int(fields["MD5"], 16) if bits in pcm else 0
    stream.save()


def _verify(temp: Path, info: ClipAudio, cut: ClipCut, millis: int) -> None:
    output = audio_info(temp)
    if (info.codec, info.channels, info.rate) != (output.codec, output.channels, output.rate):
        raise OSError("The working copy changed the audio format. No clip was saved.")
    # A compressed stream can have a partial final packet and encoder priming.
    allowance = max(0.01, cut.packet * (2 if cut.copy else 3))
    if output.duration <= 0 or abs(output.duration - millis / 1000) > allowance:
        raise OSError("The working copy did not match the marked length. No clip was saved.")


def make_clip(
    marks: PlayerMarks, clip: Clip, destination: Path, library: PlayerClips, *, audio: int = 0
) -> ClipResult:
    """Publish only a checked, new file, even if a second writer wins the race."""
    part = marks.range_for(clip)
    source = part.source
    before = _identity(source)
    if destination.suffix.lower() != source.suffix.lower():
        raise ValueError(f"Use the source's {source.suffix} extension.")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new file name. Existing files are never replaced.")
    tool = find_ffmpeg()
    if not tool:
        raise OSError("Making a clip needs FFmpeg.")
    info = audio_info(source, audio)
    if (
        part.duration_ms < MIN_CLIP_MS
        or info.duration
        and part.start_ms >= round(info.duration * 1000)
    ):
        raise ValueError("Mark a clip inside the selected track.")
    cut = inspect_cut(source, audio, info, part.start_ms)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".quill-clip-") as folder:
        temp = Path(folder) / ("audio" + destination.suffix.lower())
        args = clip_command(tool, part, temp, audio, info, cut)
        result = run_ffmpeg(args, timeout_seconds=3600)
        if not result.ok or not temp.is_file() or not temp.stat().st_size:
            raise OSError("FFmpeg could not save this range in the source format.")
        if cut.copy and temp.suffix == ".flac" and info.codec == "flac":
            _fix_flac_header(tool, temp, interior=part.start_ms != 0)
        _verify(temp, info, cut, part.duration_ms)
        with temp.open("rb+") as stream:
            os.fsync(stream.fileno())
        if _identity(source) != before:
            raise OSError("The source changed while making the clip. Mark it again.")
        place_new_file(temp, destination)
    try:
        library.remember(clip)
    except (OSError, ValueError):
        return ClipResult(destination, cut.copy, False)
    return ClipResult(destination, cut.copy, True)
