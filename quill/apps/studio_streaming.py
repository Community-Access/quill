"""Studio's Broadcast live commands: set up, check, go live, mute, stop (roadmap section 6).

The commands themselves are shared with QUILL Capture
(:class:`quill.ui.broadcast_live.BroadcastLiveMixin`, 2026-12-10), so an
improvement to one is an improvement to both: several servers at once, a
password per server, the saved copy in parts, titles from a now-playing file.
What is Studio's own is here: its settings file, its words for a missing
FFmpeg, and the hooks that reach Studio's screen-reader list, microphone lock,
keep-awake and Do Not Disturb, folder and Stream a call guide.

Settings are remembered in ``studio-streams.json`` without any password; each
server's password lives in Windows Credential Manager.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.apps.studio_mic_sound import StudioMicSoundMixin
from quill.ui.broadcast_live import ON_AIR_JOB, BroadcastLiveMixin

_FILE = "studio-streams.json"
#: The protected-jobs key a live show holds, so closing Studio asks first.
_ON_AIR = ON_AIR_JOB


class StudioStreamingMixin(StudioMicSoundMixin, BroadcastLiveMixin):
    _broadcast_app_name = "Studio"
    _broadcast_file = _FILE
    _broadcast_needs_ffmpeg = "Broadcasting needs FFmpeg. Use Voices, Get FFmpeg."
    _broadcast_has_call = True

    def _broadcast_readers(self) -> list[tuple[str, int]]:
        return self._running_readers()  # type: ignore[attr-defined]

    def _broadcast_ffmpeg(self) -> str:
        return self._demo_ffmpeg() or ""  # type: ignore[attr-defined]

    def _broadcast_folder(self) -> Path:
        return self._demo_default_folder()  # type: ignore[attr-defined]

    def _broadcast_lifetime(self) -> Any:
        return self._demo_lifetime()  # type: ignore[attr-defined]

    def _broadcast_release(self, lock: Any) -> None:
        self._release_demo_microphone(lock)  # type: ignore[attr-defined]

    def _broadcast_quiet(self, on: bool) -> None:
        if on:
            self._demo_quiet_start(_QuietPlan())  # type: ignore[attr-defined]
        else:
            self._demo_quiet_stop()  # type: ignore[attr-defined]

    def _broadcast_status(self, text: str) -> None:
        self._set_status_quiet(text)  # type: ignore[attr-defined]

    def _broadcast_settled(self, sentence: str, *, status: str = "") -> None:
        self._announce_settled(sentence, status=status)  # type: ignore[attr-defined]

    def _broadcast_call(self, current: Any, sound: dict) -> Any:
        return self._stream_call(current, sound)  # type: ignore[attr-defined]


class _QuietPlan:
    """A live show always keeps the computer awake and notifications quiet."""

    keep_awake = True
    do_not_disturb = True
