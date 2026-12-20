"""What a demonstration recording saves: preferences, the crash-safe session file.

Split from :mod:`quill.core.demo_recording` (GATE-11). Two rules live here:
the microphone's *on* state is never written anywhere (MX-179), and
``session.json`` in a recording's hidden work folder holds enough to finish
the recording after a crash (REC-015).
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Literal

from quill.core.demo_pan import valid_pan
from quill.core.demo_recording import (
    LEVEL_RANGE_DB,
    SESSION_FILE,
    WORK_PREFIX,
    CameraSetup,
    DemoPlan,
    DemoRecordingError,
    MarkerLog,
    SoundSource,
)
from quill.core.mic_processing import MicProcessing
from quill.core.storage import read_json, write_json_atomic

#: Keys of a source that may be saved. ``enabled`` for the microphone is not
#: among them anywhere: MX-179 forbids remembering that a microphone was on.
_SAVED_SOURCE_KEYS = (
    "kind",
    "label",
    "source_id",
    "level_db",
    "device",
    "process_name",
    "endpoint_id",
    "channel_mode",
    "track",
)


def preferences_from_plan(plan: DemoPlan) -> dict[str, Any]:
    """What Studio remembers between recordings: settings, never open states."""
    sources = []
    for source in plan.sources:
        row: dict[str, Any] = {key: getattr(source, key) for key in _SAVED_SOURCE_KEYS}
        if source.kind == "application":
            row["enabled"] = source.enabled
        if source.kind == "microphone" and source.processing is not None:
            row["processing"] = source.processing.to_dict()  # drop.md G1
        sources.append(row)
    return {
        "folder": plan.folder,
        "fps": plan.fps,
        "screen": plan.screen,
        "sound_format": plan.sound_format,
        "silent_track": plan.silent_track,
        "keep_awake": plan.keep_awake,
        "do_not_disturb": plan.do_not_disturb,
        "show_status_window": plan.show_status_window,
        "pointer": plan.pointer,
        "size_ceiling": plan.size_ceiling,
        "keep_stems": plan.keep_stems,
        "tracks": plan.tracks,
        "countdown": plan.countdown,
        "screen_reader": plan.screen_reader,
        "sources": sources,
        "camera": {
            "device": plan.camera.device,
            "position": plan.camera.position,
            "size_percent": plan.camera.size_percent,
            "face_alerts": plan.camera.face_alerts,
            "mirrored": plan.camera.mirrored,
        },
    }


def saved_level(preferences: dict[str, Any], source_id: str, default: float = 0.0) -> float:
    for row in preferences.get("sources", []) or []:
        if isinstance(row, dict) and row.get("source_id") == source_id:
            try:
                value = float(row.get("level_db", default))
            except (TypeError, ValueError):
                return default
            low, high = LEVEL_RANGE_DB
            return min(high, max(low, value))
    return default


@dataclass
class SegmentRecord:
    """One stretch between Start/Resume and Pause/Stop."""

    index: int
    folder: str
    video_start: float = 0.0
    camera_start: float = 0.0
    #: source_id -> wall time of the first captured sample.
    audio_starts: dict[str, float] = field(default_factory=dict)
    #: source_id -> its measured sample count, drift against the monotonic span
    #: it covered (``drift_ratio``, for the mix to apply) and glitch counts
    #: (REC-022, REC-023).
    audio_timing: dict[str, dict[str, float]] = field(default_factory=dict)
    duration: float = 0.0
    closed: bool = False


@dataclass
class SessionRecord:
    """``session.json`` in the hidden work folder: enough to finish after a crash."""

    plan: dict[str, Any]
    output: str
    started: str
    segments: list[SegmentRecord] = field(default_factory=list)
    markers: list[dict[str, Any]] = field(default_factory=list)
    state: Literal["recording", "paused", "finalizing", "finished", "failed"] = "recording"
    #: REC-024: stream name ("Screen", "Camera", a sound source's label) -> the
    #: first failure it reported. The others kept recording; the check names it.
    stream_failures: dict[str, str] = field(default_factory=dict)
    #: The file a finish already wrote when its check failed and the pieces were
    #: kept, so a later recovery says so instead of saving a " (2)" copy (FUX-05).
    saved: str = ""

    def save(self, work: Path) -> None:
        data = asdict(self)
        # Defence in depth for MX-179: the plan snapshot never says the mic was on.
        for source in data["plan"].get("sources", []):
            source.pop("process_path", None)
            source.pop("process_file_id", None)
            if source.get("kind") == "microphone":
                source.pop("enabled", None)
        write_json_atomic(work / SESSION_FILE, data)

    @classmethod
    def load(cls, work: Path) -> SessionRecord:
        raw = read_json(work / SESSION_FILE, None)
        if not isinstance(raw, dict) or "output" not in raw:
            raise DemoRecordingError(f"{work.name} has no readable recording session.")
        try:
            return cls._from_raw(raw)
        except (AttributeError, KeyError, OverflowError, TypeError, ValueError) as exc:
            # A truncated or hand-edited session.json is named, never a crash
            # of the recovery offer, and its pieces stay on disk (#2643).
            raise DemoRecordingError(f"{work.name} has a damaged recording session.") from exc

    @classmethod
    def _from_raw(cls, raw: dict[str, Any]) -> SessionRecord:
        state = raw.get("state", "recording")
        plan = raw.get("plan", {})
        markers = raw.get("markers", [])
        rows = raw.get("segments", [])
        failures = raw.get("stream_failures", {})
        if (
            state not in ("recording", "paused", "finalizing", "finished", "failed")
            or not isinstance(plan, dict)
            or not isinstance(failures, dict)
            or not all(isinstance(reason, str) for reason in failures.values())
            or not all(isinstance(raw.get(key, ""), str) for key in ("output", "started", "saved"))
            or not isinstance(rows, list)
            or not isinstance(markers, list)
            or not all(isinstance(marker, dict) for marker in markers)
        ):
            raise ValueError("Invalid recording metadata")
        return cls(
            plan=plan,
            output=raw["output"],
            started=raw.get("started", ""),
            segments=[_segment(row) for row in rows],
            markers=markers,
            state=state,
            stream_failures=failures,
            saved=raw.get("saved", ""),
        )


def _segment(row: object) -> SegmentRecord:
    if not isinstance(row, dict):
        raise ValueError("Invalid recording segment")
    segment = SegmentRecord(**{k: v for k, v in row.items() if k in SegmentRecord.__annotations__})
    if (
        type(segment.index) is not int
        or not isinstance(segment.folder, str)
        or not isinstance(segment.closed, bool)
        or not isinstance(segment.audio_starts, dict)
        or not isinstance(segment.audio_timing, dict)
        or not all(isinstance(stats, dict) for stats in segment.audio_timing.values())
    ):
        raise ValueError("Invalid recording segment")
    times = [
        segment.duration,
        segment.video_start,
        segment.camera_start,
        *segment.audio_starts.values(),
    ]
    for stats in segment.audio_timing.values():
        times.extend(stats.values())
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in times):
        raise ValueError("Invalid recording time")
    return segment


def source_timing_summary(
    segments: list[SegmentRecord], labels: dict[str, str]
) -> list[dict[str, Any]]:
    """Each source's timing over the whole recording, for the report (REC-022, REC-023).

    Sample counts and spans add across segments; glitch counts are running
    totals, so the largest is the whole recording's.
    """
    rows: list[dict[str, Any]] = []
    for source_id, label in labels.items():
        stats = [s.audio_timing[source_id] for s in segments if source_id in s.audio_timing]
        if not stats:
            continue
        measured = sum(float(x.get("measured_frames", 0.0)) for x in stats)
        expected = sum(float(x.get("expected_frames", 0.0)) for x in stats)
        rate = float(stats[0].get("rate", 48_000.0)) or 48_000.0
        row: dict[str, Any] = {
            "source_id": source_id,
            "label": label,
            "measured_frames": int(measured),
            "expected_frames": round(expected, 1),
            "monotonic_seconds": round(
                sum(float(x.get("monotonic_seconds", 0.0)) for x in stats), 3
            ),
            "drift_ms": round((measured - expected) / rate * 1000, 3),
            "drift_ratio": round(measured / expected, 9) if expected > 0 and measured else 1.0,
            "filled_frames": int(sum(float(x.get("filled_frames", 0.0)) for x in stats)),
            "segment_drift_ratios": [float(x.get("drift_ratio", 1.0)) for x in stats],
        }
        for kind in ("discontinuity_count", "overflow_count", "stall_count"):
            row[kind] = int(max(float(x.get(kind, 0.0)) for x in stats))
        rows.append(row)
    return rows


def plan_to_dict(plan: DemoPlan) -> dict[str, Any]:
    return asdict(plan)


def _source_from_dict(row: dict[str, Any]) -> SoundSource:
    known: dict[str, Any] = {k: v for k, v in row.items() if k in SoundSource.__annotations__}
    if not valid_pan(known.get("pan")):
        known.pop("pan", None)
    if known.get("processing") is not None:
        known["processing"] = MicProcessing.from_dict(known["processing"])
    filters = known.get("filters")
    if filters is not None:
        if not isinstance(filters, (list, tuple)) or not all(isinstance(f, str) for f in filters):
            known.pop("filters")
        else:
            known["filters"] = tuple(filters)
    return SoundSource(**known)


def plan_from_dict(data: dict[str, Any]) -> DemoPlan:
    """The plan *data* describes; :class:`DemoRecordingError` when it is damaged."""
    try:
        return _plan_from_dict(data)
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise DemoRecordingError("The recording's saved plan is damaged.") from exc


def _plan_from_dict(data: dict[str, Any]) -> DemoPlan:
    sources = tuple(
        _source_from_dict(row) for row in data.get("sources", []) if isinstance(row, dict)
    )
    camera_raw = dict(data.get("camera", {}) or {})
    if camera_raw.get("position") == "camera only":
        camera_raw["position"] = "bottom right"
        data = {**data, "screen": False}
    camera = CameraSetup(**{
        k: v for k, v in camera_raw.items() if k in CameraSetup.__annotations__
    })
    fields = {k: v for k, v in data.items() if k in DemoPlan.__annotations__}
    for key in ("bounds", "display_bounds"):
        if key in fields:
            fields[key] = tuple(fields[key])
    fields["sources"] = sources
    fields["camera"] = camera
    return DemoPlan(**fields)


def work_folder(output: Path, recording_id: str) -> Path:
    return output.parent / f"{WORK_PREFIX}{recording_id}"


def find_unfinished(folders: Iterable[Path]) -> list[Path]:
    """Hidden work folders a crash left behind, oldest first."""
    found: list[tuple[float, Path]] = []
    for folder in folders:
        try:
            children = list(folder.iterdir())
        except OSError:
            continue
        for child in children:
            try:
                if child.name.startswith(WORK_PREFIX) and (child / SESSION_FILE).is_file():
                    found.append((child.stat().st_mtime, child))
            except OSError:
                # A recording may finish between listing the folder and reading its time.
                continue
    return [path for _, path in sorted(found, key=lambda entry: entry[0])]


def markers_from_session(session: SessionRecord) -> MarkerLog:
    log = MarkerLog()
    for row in session.markers:
        try:
            log.add(
                float(row["seconds"]),
                str(row["label"]),
                failure=bool(row.get("failure")),
                user=bool(row.get("user")),
            )
        except (KeyError, TypeError, ValueError):
            continue
    return log


def with_source(plan: DemoPlan, source_id: str, **changes: Any) -> DemoPlan:
    sources = tuple(
        replace(source, **changes) if source.source_id == source_id else source
        for source in plan.sources
    )
    return replace(plan, sources=sources)


def describe_sources_json(plan: DemoPlan) -> str:
    """A compact, human-readable list for the verification report."""
    return json.dumps(
        [
            {
                "source": source.label,
                "kind": source.kind,
                "level_db": source.level_db,
                "left_out_of_system_sound": source.exclude_name or None,
            }
            for source in plan.enabled_sources()
        ],
        indent=2,
    )
