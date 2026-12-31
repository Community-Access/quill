"""Radio live-moment mark and review commands."""

from __future__ import annotations

from typing import Any

from quill.core.live_moment import close_moment, create_moment, save_live_moment
from quill.core.paths import app_data_dir
from quill.core.radio.public_audio_session import is_capability_url


def mark_live_moment(host: Any) -> bool:
    """Create or close a named live recording moment."""
    draft = getattr(host, "_live_moment_draft", None)
    if draft is None:
        recorder = getattr(host, "_radio_recorder", None)
        jobs = recorder.active_jobs() if recorder is not None else []
        snap = jobs[0] if jobs else None  # the oldest recording still running
        source_name = str(getattr(snap, "station_name", "") or "")
        stream_url = str(getattr(snap, "stream_url", "") or "")
        recording_path = str(getattr(snap, "destination", "") or "")
        if snap is None:
            controller = getattr(host, "_radio_controller", None)
            state = getattr(controller, "state", None)
            source_name = str(
                getattr(state, "station", None).name if getattr(state, "station", None) else ""
            )
            stream_url = str(getattr(getattr(state, "station", None), "stream_url", "") or "")
        if is_capability_url(stream_url):
            host._announce("Live moments are unavailable for guarded playlist playback.")
            return False
        controller = getattr(host, "_radio_controller", None)
        position = 0
        try:
            position = int(controller.position_ms()) if controller is not None else 0
        except (AttributeError, OSError, RuntimeError, ValueError):
            position = 0
        name = f"{source_name or 'Live broadcast'}"
        draft = create_moment(
            f"moment:{stream_url}:{position}",
            name,
            max(0, position),
            "radio",
            source_name or "Live broadcast",
            recording_path=recording_path,
        )
        host._live_moment_draft = draft
        host._announce(f"Marked moment {name}. Mark again to mark the end.")
        return True
    end_ms = getattr(draft, "start_ms", 0)
    controller = getattr(host, "_radio_controller", None)
    try:
        end_ms = max(
            draft.start_ms,
            int(controller.position_ms()) if controller is not None else draft.start_ms + 1000,
        )
    except (AttributeError, OSError, RuntimeError, ValueError):
        end_ms = draft.start_ms + 1000
    finished = close_moment(draft, end_ms)
    if save_live_moment(app_data_dir(), finished):
        end_seconds = finished.end_ms // 1000 if finished.end_ms is not None else 0
        host._announce(
            f"Moment {finished.name} marked from "
            f"{finished.start_ms // 1000} to {end_seconds} seconds."
        )
    else:
        host._announce("Could not save the live moment.")
    host._live_moment_draft = None
    return True
