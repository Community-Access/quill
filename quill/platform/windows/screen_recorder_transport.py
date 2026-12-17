"""Recording transport and spoken status shared by Studio and Capture."""

from __future__ import annotations

import ctypes
import time
from typing import Any

from quill.core.demo_recording import DemoRecordingError, format_timestamp, minutes_left
from quill.platform.windows.demo_media import free_bytes


class RecorderTransport:
    def pause(self, *, require_picture_closed: bool = False) -> None:
        with self._lock:
            if self.state != "recording":
                raise DemoRecordingError("Nothing is recording to pause.")
            self._close_segment(
                require_screen_closed=require_picture_closed,
                require_camera_closed=require_picture_closed,
            )
            self.state = "paused"
            self.session.state = "paused"
            self._save()

    def resume(self, *, require_reviewed_target: bool = False) -> None:
        with self._lock:
            if self.state != "paused":
                raise DemoRecordingError("The recording is not paused.")
            # An app group may remain usable after the original anchor closes.
            # Its feed validates every approved window separately on open.
            if not (require_reviewed_target and self.plan.isolated_group):
                self._check_target_still_there()
            if (
                require_reviewed_target
                and self.plan.screen
                and not self.picture_hidden
                and not self._displays_unchanged(strict=True)
            ):
                raise DemoRecordingError(
                    "The reviewed display layout changed. Stop and save instead."
                )
            self._start_segment(strict=require_reviewed_target)
            self.state = "recording"
            self.session.state = "recording"
            self._save()

    def _check_target_still_there(self) -> None:
        # The pair's independently verified feeds will blank missing slots.
        if self.plan.screen and self.plan.target_kind == "window" and not self.plan.isolated_pair:
            if not ctypes.windll.user32.IsWindow(ctypes.c_void_p(self.plan.window_handle)):
                raise DemoRecordingError("The recorded window has closed. Stop and save instead.")

    def elapsed(self) -> float:
        with self._lock:
            if self._segment is not None:
                return self._closed_seconds + max(0.0, time.time() - self._segment_wall)
            return self._closed_seconds

    def mark(self, label: str, *, failure: bool = False, user: bool = False) -> float:
        """A marker at the recording's own time (pauses excluded); while paused,
        that is the point where recording resumes."""
        seconds = self.elapsed()
        with self._lock:
            self.markers.add(seconds, label, failure=failure, user=user)
            self.session.markers = [
                {"seconds": m.seconds, "label": m.label, "failure": m.failure, "user": m.user}
                for m in self.markers.markers
            ]
            self._save()
        return seconds

    def set_picture_hidden(self, hidden: bool, *, strict_restart: bool = False) -> None:
        """Close the screen grab before starting a segment of black frames."""
        with self._lock:
            if self.state != "recording" or not self.plan.screen:
                raise DemoRecordingError("No active screen recording to change.")
            if hidden == self.picture_hidden:
                return
            if not hidden and not self._displays_unchanged(strict=True):
                raise DemoRecordingError(
                    "The display layout changed. Stop and save; the screen stays hidden."
                )
            self._close_segment(require_screen_closed=True)
            self.picture_hidden = hidden
            try:
                self._start_segment(strict=strict_restart)
            except Exception:
                if not strict_restart:
                    self.state = "paused"
                elif self.state == "paused" or self._segment is None:
                    # Failed restore must not undo privacy on a later Resume.
                    # A failure before opening the segment also adds no media.
                    self.picture_hidden = True
                    self.state = self.session.state = "paused"
                raise
            self.mark("Screen hidden" if hidden else "Screen recording resumed")

    def set_microphone_muted(self, muted: bool) -> bool:
        mic = next((s for s in self.sources if s.source.kind == "microphone"), None)
        if mic is None:
            return False
        mic.set_muted(muted)
        self.mic_muted = muted
        self.mark("Microphone muted" if muted else "Microphone unmuted")
        return True

    def set_source_muted(self, source_id: str, muted: bool) -> bool:
        """Mute one source in the recording: silence holds its place (Capture PRD)."""
        source = next((s for s in self.sources if s.source.source_id == source_id), None)
        if source is None or source.source.kind == "microphone":
            return False  # the microphone has its own mute, with its own words
        source.set_muted(muted)
        self.mark(f"{source.label} {'muted' if muted else 'unmuted'}")
        return True

    def set_apps_muted(self, muted: bool) -> int:
        """Mute All App Audio: every app, never the microphone. How many changed."""
        apps = [s for s in self.sources if s.source.kind in ("application", "system")]
        for source in apps:
            source.set_muted(muted)
        if apps:
            self.mark("Every app muted" if muted else "Every app unmuted")
        return len(apps)

    def sound_parts(self) -> list[str]:
        """What goes into the recording, devices named (FUX-03): a lost source
        first, then "sound: A and B", microphone muted, the screen reader."""
        state = {"recording": "Recording", "paused": "Paused"}.get(self.state, self.state.title())
        heard = [
            s
            for s in self.sources
            if not (s.source.kind == "microphone" and self.mic_muted)
            and not getattr(s, "muted", False)
        ]
        lost = [_spoken_source(s) for s in heard if _is_lost(s)]
        live = [_spoken_source(s) for s in heard if not _is_lost(s)]
        reader = "in" if self.plan.source("screen_reader") is not None else "out"
        parts = [f"{name} disconnected, recording silence" for name in lost]
        parts.append(f"{state}, {format_timestamp(self.elapsed())[:-2]}")
        parts.append("sound: " + (" and ".join(live) if live else "none"))
        if self.mic_muted:
            parts.append("microphone muted")
        system = self.plan.source("system")
        if reader == "out" and system is not None and not system.exclude_process_id:
            reader = "may be heard in system audio"
        parts.append(f"screen reader {reader}")
        return parts

    def source_states(self) -> list[Any]:
        """Each recorded source and whether its sound reaches the file now."""
        from quill.core.capture_whats_recorded import SourceState

        states = []
        for source in self.sources:
            kind = source.source.kind
            if (kind == "microphone" and self.mic_muted) or getattr(source, "muted", False):
                state = "muted"
            elif _is_lost(source):
                state = "lost"
            else:
                try:
                    state = "contributing" if source.contributing() else "quiet"
                except Exception:  # noqa: BLE001 - a source that cannot say is quiet
                    state = "quiet"
            states.append(SourceState(_spoken_source(source), state))
        return states

    def sound_line(self) -> str:
        """Only where the sound comes from, for Where Is the Sound?."""
        return "; ".join(self.sound_parts()) + "."

    def status_line(self) -> str:
        parts = self.sound_parts()
        dropped = self._dropped + (
            self._screen.last_stats.dropped if self._screen and self._screen.last_stats else 0
        )
        parts.append(f"{dropped} dropped frames")
        free = free_bytes(self.output.parent)
        if free >= 0:
            parts.append(f"about {int(minutes_left(free, self.plan))} minutes of space left")
        return "; ".join(parts) + "."


def _spoken_source(source: Any) -> str:
    """A source and the device behind it (FUX-03): "Microphone, USB Mic", or the
    device's name alone when it already starts with the label ("Microphone
    (Realtek Audio)"), so nothing is said twice."""
    try:
        name = str(source.device_name() or "").strip()
    except Exception:  # noqa: BLE001 - the label alone is still an answer
        name = ""
    if not name:
        return str(source.label)
    if name.casefold().startswith(str(source.label).casefold()):
        return name
    return f"{source.label}, {name}"


def _is_lost(source: Any) -> bool:
    try:
        return bool(source.is_lost())
    except Exception:  # noqa: BLE001 - a source that cannot say is not reported lost
        return False
