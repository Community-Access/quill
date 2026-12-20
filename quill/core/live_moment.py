"""Precise, named live-audio marks and Studio handoff metadata."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from quill.core.storage import read_json, write_json_atomic

LIVE_MOMENTS_FILE = "live_moments.json"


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


def live_moments_path(data_dir: Path) -> Path:
    return data_dir / LIVE_MOMENTS_FILE


def load_live_moments(data_dir: Path) -> tuple[LiveMoment, ...]:
    raw = read_json(live_moments_path(data_dir), [])
    if not isinstance(raw, list):
        return ()
    moments: list[LiveMoment] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        try:
            captured = str(row.get("captured_at") or "")
            captured_at = datetime.fromisoformat(captured) if captured else None
            end = row.get("end_ms")
            moments.append(
                LiveMoment(
                    identity=str(row["identity"]),
                    name=str(row.get("name") or ""),
                    start_ms=max(0, int(row["start_ms"])),
                    end_ms=None if end is None else max(0, int(end)),
                    source=str(row.get("source") or ""),
                    source_name=str(row.get("source_name") or ""),
                    recording_path=str(row.get("recording_path") or ""),
                    captured_at=captured_at,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(moments)


def save_live_moment(data_dir: Path, moment: LiveMoment) -> bool:
    moments = list(load_live_moments(data_dir))
    moments = [item for item in moments if item.identity != moment.identity]
    moments.append(moment)
    payload = [
        {
            "identity": item.identity,
            "name": item.name,
            "start_ms": item.start_ms,
            "end_ms": item.end_ms,
            "source": item.source,
            "source_name": item.source_name,
            "recording_path": item.recording_path,
            "captured_at": item.captured_at.isoformat() if item.captured_at else None,
        }
        for item in moments
    ]
    try:
        write_json_atomic(live_moments_path(data_dir), payload)
    except (OSError, TypeError, ValueError):
        return False
    return True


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
