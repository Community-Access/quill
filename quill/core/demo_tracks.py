"""Sound tracks for multitrack editing: one mixed track, separate tracks, or both.

Shared by QUILL Capture and QUILL Studio. Each source carries a track number;
sources with the same number are mixed into one track, and a source left at 0
gets a track of its own after the numbered ones. Separate tracks are WAV files
beside the recording, each exactly as long as it and starting at the same
moment, so they line up in any editor (see ``screen_recorder_finish``).

wx-free and platform-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from quill.core.demo_recording import SoundSource
from quill.core.demo_recording_ffmpeg import SAMPLE_RATE, AudioInput, _mix_graph

__all__ = [
    "TRACK_CHOICES",
    "TRACK_MAX",
    "TrackMode",
    "assign_tracks",
    "describe_tracks",
    "silence_command",
    "track_segment_command",
    "track_file_name",
    "tracks_wanted",
]

TrackMode = Literal["mix", "separate", "both"]

#: The modes and how a chooser names them, in order.
TRACK_CHOICES: tuple[tuple[TrackMode, str], ...] = (
    ("mix", "One mixed track"),
    ("separate", "Separate tracks"),
    ("both", "Both: one mixed track and separate tracks"),
)

#: The highest track number a person can give a source.
TRACK_MAX = 16


def tracks_wanted(mode: str, keep_stems: bool = False) -> bool:
    """Whether separate track files are written (Studio's Keep stems means both)."""
    return keep_stems or mode in ("separate", "both")


def assign_tracks(sources: Sequence[SoundSource]) -> list[tuple[int, list[SoundSource]]]:
    """Each track number and the sources on it, lowest number first.

    A numbered source joins that track; an unnumbered one (0) gets a new track
    after the highest number in use, in list order.
    """
    tracks: dict[int, list[SoundSource]] = {}
    for source in sources:
        if 0 < source.track <= TRACK_MAX:
            tracks.setdefault(source.track, []).append(source)
    following = max(tracks, default=0)
    for source in sources:
        if not 0 < source.track <= TRACK_MAX:
            following += 1
            tracks[following] = [source]
    return sorted(tracks.items())


def describe_tracks(sources: Sequence[SoundSource]) -> str:
    """``Track 1, Microphone; track 2, Music and Browser``, for Recording details."""
    text = "; ".join(
        f"track {number}, " + " and ".join(source.label for source in members)
        for number, members in assign_tracks(sources)
    )
    return text[:1].upper() + text[1:]


def track_file_name(recording: Path, number: int, sources: Sequence[SoundSource]) -> str:
    """``Talk - Track 2 - Music and Browser.wav``: number first, so they sort."""
    from quill.core.demo_recording import short_target_name

    names = " and ".join(short_target_name(source.label) for source in sources)
    return f"{recording.stem} - Track {number} - {names}.wav"


def track_segment_command(
    ffmpeg: str, output: Path, *, sources: Sequence[AudioInput], duration: float
) -> list[str]:
    """One track's share of a segment, padded to the segment's whole length.

    The same graph as the mixed sound (offsets, drift correction, levels), so
    a track lines up with the recording sample for sample; ``apad`` makes a
    track whose source stopped early still last the segment.
    """
    command = [ffmpeg, "-hide_banner", "-y", "-loglevel", "error"]
    for source in sources:
        command += ["-i", str(source.path)]
    filters, label = _mix_graph(sources, 0)
    filters.append(f"{label}apad[tout]")
    command += ["-filter_complex", ";".join(filters), "-map", "[tout]"]
    command += ["-c:a", "pcm_s16le", "-ar", str(SAMPLE_RATE), "-ac", "2"]
    command += ["-t", f"{max(duration, 0.1):.3f}", str(output)]
    return command


def silence_command(ffmpeg: str, output: Path, *, duration: float) -> list[str]:
    """A segment of silence, for a track with nothing in that segment."""
    return [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"anullsrc=r={SAMPLE_RATE}:cl=stereo",
        "-c:a",
        "pcm_s16le",
        "-t",
        f"{max(duration, 0.1):.3f}",
        str(output),
    ]
