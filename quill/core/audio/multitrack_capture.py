"""Studio and Capture takes as the track list of a local multitrack mix (#2200).

QUILL Capture and QUILL Studio write one WAV per track beside a take, named
``<take> - Track <n> - <sources>.wav`` (:mod:`quill.core.demo_tracks`,
:mod:`quill.core.capture_save`). Every one is as long as the take and starts at
the same moment, which is exactly what a multitrack mix needs and what Auphonic
only learns by listening (Sync Tracks). This adapter hands such a folder, or one
take, to the local mixdown as a ready :class:`~quill.core.publish.auphonic_tracks.MultitrackPlan`
with the tracks already marked as starting together, so nothing is realigned.

wx-free and read-only: it lists files, it never writes any.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from quill.core.capture_save import track_files
from quill.core.publish.auphonic_tracks import MasterSettings, MultitrackPlan, TrackPlan

_TRACK_FILE = re.compile(r"^(?P<take>.+) - Track \d+ - .+\.wav$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class CaptureTracks:
    """One take's tracks: names, files and the plan that mixes them."""

    take: str
    paths: tuple[Path, ...]
    plan: MultitrackPlan
    #: Capture writes every track at the same start and length: nothing needs aligning.
    aligned: bool = True


def takes_in(folder: Path) -> list[str]:
    """The names of the takes in *folder* that have separate tracks, oldest first."""
    found: dict[str, float] = {}
    if not folder.is_dir():
        return []
    for item in folder.iterdir():
        match = _TRACK_FILE.match(item.name)
        if match and item.is_file():
            take = match.group("take")
            found[take] = max(found.get(take, 0.0), item.stat().st_mtime)
    return [take for take, _when in sorted(found.items(), key=lambda pair: (pair[1], pair[0]))]


def capture_tracks(location: Path, *, take: str | None = None) -> CaptureTracks | None:
    """The tracks of a take, from the take's file or a folder of takes.

    *location* is a take's recording (``interview.wav``) or a folder; for a
    folder with several takes, *take* picks one and the newest is used when it is
    ``None``. ``None`` comes back when there are no separate tracks to mix, or
    fewer than two (a mix needs at least two).
    """
    if location.is_dir():
        takes = takes_in(location)
        if not takes:
            return None
        name = take if take in takes else takes[-1]
        recording = location / f"{name}.wav"
    else:
        recording = location
        name = recording.stem
    found = track_files(recording)
    if len(found) < 2:
        return None
    paths = tuple(path for _n, _sources, path in found)
    plan = MultitrackPlan(
        tuple(TrackPlan(f"Track {number} - {sources}") for number, sources, _p in found),
        MasterSettings(sync_tracks=False),
    )
    return CaptureTracks(name, paths, plan)
