"""Prepare local copies before calculating card space. Never retag a library file."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from importlib.util import find_spec
from pathlib import Path

from quill.core.audio.convert import Channels, ConversionJob, ConversionSpec, build_convert_command
from quill.core.audio.ffmpeg_live import LiveHooks, run_ffmpeg_live
from quill.core.audio.media_probe import probe
from quill.core.devices.vr_stream import AUDIO, SendItem, StreamError
from quill.core.podcasts.episode_audio_copy import save_copy
from quill.core.speech.ffmpeg import find_ffmpeg


@dataclass
class Stop:
    is_cancelled: Callable[[], bool]

    def check(self) -> None:
        if self.is_cancelled():
            raise StreamError("Transfer cancelled.")


def prepare(item: SendItem, scratch: Path, stop: Stop) -> tuple[SendItem, str]:
    stop.check()
    source = item.source
    if item.category:
        # Freeze the selected recording before probing, including pass-through formats.
        if source.is_symlink() or not source.is_file():
            raise StreamError("Choose a finished recording saved as a regular file.")
        snapshot = scratch.parent / ("recording-" + scratch.name + source.suffix.lower())
        save_copy(source, snapshot, approved=None, check_cancelled=stop.check)
        source = snapshot
        item = replace(item, source=source)
    info = probe(source)
    if not info.audio:
        raise StreamError(f"No readable audio in {item.title}. Check FFprobe and the download.")
    codec = info.audio[0].codec_name.lower() or "unknown"
    convert = AUDIO.get(source.suffix.lower()) != codec
    if convert:
        tool = find_ffmpeg()
        if not tool:
            raise StreamError("FFmpeg is required to make an MP3 copy.")
        source = scratch.with_suffix(".mp3")
        spec = ConversionSpec(bitrate_kbps=64, sample_rate=44100, channels=Channels.MONO)
        command = build_convert_command(tool, ConversionJob(item.source, source, spec))
        result = run_ffmpeg_live(
            command, duration_s=info.duration_s, hooks=LiveHooks(cancel=stop), timeout_seconds=7200
        )
        stop.check()
        if result.returncode or not source.is_file():
            raise StreamError(f"Could not convert {item.title} to MP3.")
    if source.suffix.lower() in {".mp3", ".m4a", ".m4b"} and find_spec("mutagen"):
        from quill.core.speech.audio_tags_core import read_tags, write_tags

        if not convert:
            source = scratch.with_suffix(source.suffix.lower())
            save_copy(item.source, source, approved=None, check_cancelled=stop.check)
        tags = read_tags(source)
        tags.set("title", item.title)
        tags.set("album", item.show)
        if item.published:
            tags.set("year", item.published.date().isoformat())
        write_tags(source, tags)
    return replace(item, source=source), codec if convert else ""
