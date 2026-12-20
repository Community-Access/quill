"""Precise, named live-audio marks and Studio handoff metadata."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True, slots=True)
class LiveMoment:
    identity: str
    name: str
    start_ms: int
    end_ms: int | None
    source: str
    source_name: str
    recording_path: str = ""
    captured_at: datetime | None = None

    @property
    def duration_ms(self) -> int:
        if self.end_ms is None:
            return max(0, 0)
        return max(0, self.end_ms - self.start_ms)


@dataclass(frozen=True, slots=True)
class MomentHandoff:
    moment: LiveMoment
    can_edit: bool
    reason: str = ""
    local_file: str = ""


def create_moment(
    identity: str,
    name: str,
    start_ms: int,
    source: str,
    source_name: str,
    *,
    recording_path: str = "",
    captured_at: datetime | None = None,
) -> LiveMoment:
    return LiveMoment(
        identity=identity,
        name=name.strip(),
        start_ms=max(0, int(start_ms)),
        end_ms=None,
        source=source,
        source_name=source_name,
        recording_path=recording_path,
        captured_at=captured_at or datetime.now(UTC),
    )


def close_moment(moment: LiveMoment, end_ms: int) -> LiveMoment:
    from dataclasses import replace

    end = max(moment.start_ms, int(end_ms))
    return replace(moment, end_ms=end)


def handoff_moment(
    moment: LiveMoment,
    *,
    studio_available: bool,
    recording_path: Path | None,
) -> MomentHandoff:
    if moment.end_ms is None:
        return MomentHandoff(moment, False, "The moment has no end position.")
    if recording_path is not None and recording_path.is_file():
        local = str(recording_path)
        if studio_available:
            return MomentHandoff(moment, True, "Ready for Studio.", local)
        return MomentHandoff(
            moment,
            False,
            "Studio is unavailable; a local-file handoff is available.",
            local,
        )
    if moment.recording_path:
        candidate = Path(moment.recording_path)
        if candidate.is_file():
            local = str(candidate)
            if studio_available:
                return MomentHandoff(moment, True, "Ready for Studio.", local)
            return MomentHandoff(
                moment,
                False,
                "Studio is unavailable; a local-file handoff is available.",
                local,
            )
    return MomentHandoff(moment, False, "The recording is unavailable or still being written.")
