"""The field check's optional checks (podcastfix.md item 12): extras and streaming.

Paths nobody had checked against real feeds, each through **Cast's own code**:

* **Chapters and transcripts**: ``chapters.fetch_and_parse_chapters`` and
  ``transcripts.fetch_and_parse_transcript``, the fetches Cast makes when a
  listener opens them. Every redirect they follow is recorded, so a file
  behind a measurement prefix (podtrac, chartable, pdst.fm) shows up as hops.
* **Artwork**: ``picture_fetch.fetch_picture``, the one place Cast fetches a
  picture (Ask About an Image).
* **Streaming**: the player plays an episode it has not downloaded through
  libmpv (``mpv_engine``, with Cast's own options) when libmpv is installed,
  and through FFmpeg when Sound Enhancements are on. ``ffprobe`` is asked for
  the duration with ``audio_enhance.probe_source_duration_ms``, the player's
  own call; ``ffmpeg`` decodes three seconds with the relay's input flags;
  libmpv loads the episode with audio and video switched off and waits for
  "file loaded". Nothing is played aloud and no file is kept.

A check that cannot run here says so ("not run: ffprobe is not installed")
instead of passing.
"""

from __future__ import annotations

import ctypes
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.tools.podcast_field_check_report import PathResult

__all__ = ["extras_probe", "ffmpeg_decode", "ffprobe_duration", "libmpv_open"]

#: Newest episodes looked through for one with chapters or a transcript.
_LOOK_BACK = 5
_MPV_EVENT_END_FILE = 7
_MPV_EVENT_FILE_LOADED = 8


class _Event(ctypes.Structure):
    _fields_ = [
        ("event_id", ctypes.c_int),
        ("error", ctypes.c_int),
        ("reply_userdata", ctypes.c_uint64),
        ("data", ctypes.c_void_p),
    ]


class _EndFile(ctypes.Structure):
    _fields_ = [("reason", ctypes.c_int), ("error", ctypes.c_int)]


def _hops(hops: list[tuple[int, str]]) -> str:
    import urllib.parse

    if not hops:
        return "no redirects"
    hosts = [(urllib.parse.urlsplit(url).hostname or "?").lower() for _code, url in hops]
    return f"{len(hops)} redirect(s): " + " > ".join(hosts)


def _fetch(call: Callable[[], Any]) -> tuple[Any, str, list[tuple[int, str]]]:
    from quill.core.podcasts import feed_auth

    with feed_auth.recording_redirects() as hops:
        try:
            return call(), "", list(hops)
        except Exception as error:  # noqa: BLE001 - every failure is a finding
            return None, (str(error) or type(error).__name__).split("] ", 1)[-1], list(hops)


def _chapters(info: Any) -> PathResult | None:
    from quill.core.podcasts.chapters import fetch_and_parse_chapters

    episode = next((e for e in info.episodes[:_LOOK_BACK] if getattr(e, "chapters_url", "")), None)
    if episode is None:
        return None
    found, problem, hops = _fetch(lambda: fetch_and_parse_chapters(episode.chapters_url))
    if problem:
        return PathResult(False, problem, detail=_hops(hops))
    return PathResult(True, "", detail=f"{len(found)} chapter(s), {_hops(hops)}")


def _transcript(info: Any) -> PathResult | None:
    from quill.core.podcasts.transcripts import fetch_and_parse_transcript

    episode = next(
        (e for e in info.episodes[:_LOOK_BACK] if getattr(e, "transcript_url", "")), None
    )
    if episode is None:
        return None
    found, problem, hops = _fetch(
        lambda: fetch_and_parse_transcript(episode.transcript_url, episode.transcript_type)
    )
    if problem:
        return PathResult(False, problem, detail=_hops(hops))
    return PathResult(True, "", detail=f"{len(found or '')} characters, {_hops(hops)}")


def _artwork(info: Any) -> PathResult | None:
    from quill.core.podcasts.picture_fetch import fetch_picture

    url = str(getattr(info, "artwork_url", "") or "")
    if not url:
        return None
    found, problem, _hops_seen = _fetch(lambda: fetch_picture(url))
    if problem:
        return PathResult(False, problem)
    return PathResult(True, "", detail=f"{len(found)} bytes")


def ffprobe_duration(url: str) -> PathResult:
    """The player's own duration probe (``audio_enhance.probe_source_duration_ms``)."""
    from quill.core.audio_enhance import probe_source_duration_ms
    from quill.core.speech.ffmpeg import find_ffprobe

    if find_ffprobe() is None:
        return PathResult(None, "not run: ffprobe is not installed")
    started = time.monotonic()
    duration = probe_source_duration_ms(url, timeout_seconds=30.0)
    seconds = time.monotonic() - started
    if duration > 0:
        return PathResult(True, "", seconds, f"{duration // 1000} s long")
    return PathResult(False, "ffprobe could not read a duration", seconds)


def ffmpeg_decode(url: str) -> PathResult:
    """Three seconds decoded with the Sound Enhancements relay's input flags."""
    import subprocess

    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.stability.safe_subprocess import run_subprocess_safely

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        return PathResult(None, "not run: ffmpeg is not installed")
    args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin"]
    args += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "10"]
    args += ["-i", url, "-vn", "-t", "3", "-f", "null", "-"]
    started = time.monotonic()
    try:
        done = run_subprocess_safely(args, timeout_seconds=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return PathResult(False, f"ffmpeg did not finish: {error}", time.monotonic() - started)
    seconds = time.monotonic() - started
    if done.returncode == 0:
        return PathResult(True, "", seconds)
    said = (done.stderr or "").strip().splitlines()
    return PathResult(False, said[-1] if said else f"ffmpeg exit {done.returncode}", seconds)


def libmpv_open(url: str, dll: str) -> PathResult:
    """Load the episode in libmpv with Cast's options, silently, until it loads."""
    if not dll:
        from quill.ui.audio.mpv_engine import find_libmpv

        found = find_libmpv()
        dll = str(found) if found is not None else ""
    if not dll or not Path(dll).is_file():
        return PathResult(None, "not run: libmpv is not installed")
    from quill.ui.audio.mpv_engine import _MpvClient

    client = _MpvClient(Path(dll))
    lib = client._lib
    lib.mpv_wait_event.restype = ctypes.POINTER(_Event)
    lib.mpv_wait_event.argtypes = [ctypes.c_void_p, ctypes.c_double]
    lib.mpv_error_string.restype = ctypes.c_char_p
    lib.mpv_error_string.argtypes = [ctypes.c_int]
    started = time.monotonic()
    try:
        for name, value in (("ao", "null"), ("volume", "0"), ("pause", "yes")):
            client.set_str(name, value)
        client.command("loadfile", url, "replace")
        while time.monotonic() - started < 45:
            event = lib.mpv_wait_event(client._handle, 1.0).contents
            if event.event_id == _MPV_EVENT_FILE_LOADED:
                return PathResult(True, "", time.monotonic() - started, "file loaded")
            if event.event_id == _MPV_EVENT_END_FILE and event.data:
                end = ctypes.cast(event.data, ctypes.POINTER(_EndFile)).contents
                said = lib.mpv_error_string(end.error) or b"failed"
                return PathResult(
                    False, f"libmpv: {said.decode(errors='replace')}", time.monotonic() - started
                )
        return PathResult(False, "libmpv: no answer in 45 seconds", time.monotonic() - started)
    finally:
        client.close()


def extras_probe(
    *, stream: bool = False, libmpv: str = ""
) -> Callable[[Any, Any, str], dict[str, PathResult]]:
    """The ``Probes.extras`` answer for the live network."""

    def probe(_feed: Any, info: Any, _episode_host: str) -> dict[str, PathResult]:
        found: dict[str, PathResult] = {}
        for name, check in (
            ("chapters", _chapters),
            ("transcript", _transcript),
            ("artwork", _artwork),
        ):
            step = check(info)
            if step is not None:
                found[name] = step
        if stream:
            episode = next((e for e in info.episodes if getattr(e, "audio_url", "")), None)
            if episode is not None:
                found["stream: ffprobe"] = ffprobe_duration(episode.audio_url)
                found["stream: ffmpeg relay"] = ffmpeg_decode(episode.audio_url)
                found["stream: libmpv"] = libmpv_open(episode.audio_url, libmpv)
        return found

    return probe
