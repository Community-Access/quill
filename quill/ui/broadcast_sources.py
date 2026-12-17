"""Broadcast live: what the stream can carry, the microphone it uses, and the check's extras.

Split out of :mod:`quill.ui.broadcast_live` (2026-12-11) to keep that module
under the size cap. Shared by QUILL Studio and QUILL Capture.

* **Screen readers (drop.md B2).** Every running reader is found, not only the
  first. System sound leaves out the first; the stream's reader guard holds
  system sound back while any other runs, and no program row is ever a reader.
* **The microphone (drop.md B3).** The stream uses one microphone chosen by
  name in the Go Live window, remembered with the show. It starts as the app's
  own choice (``_broadcast_default_microphone``; Capture's main-window
  microphone), else the one Windows uses now, named in the window and the
  check. A remembered microphone that is not connected stops the check: the
  stream never quietly uses a different one.
* **The check (drop.md G8)** says whether listeners can hear a screen reader,
  and names the microphone.
"""

from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

from quill.core.demo_recording import Finding

__all__ = ["BroadcastSourcesMixin"]


class BroadcastSourcesMixin:
    """Sources, screen readers and the microphone for :class:`BroadcastLiveMixin`."""

    # -- hooks --------------------------------------------------------------------------

    def _broadcast_readers(self) -> list[tuple[str, int]]:
        """Running screen readers as ``(exe name, process id)``, most likely first."""
        from quill.platform.windows.live_stream_readers import running_readers

        return running_readers()

    def _broadcast_default_microphone(self) -> tuple[str, str]:
        """The app's own microphone as ``(name, endpoint id)``, or ``("", "")``."""
        return ("", "")

    def _broadcast_mic_options(self) -> dict[str, Any]:
        """More fields for the stream's microphone source (channels, processing)."""
        return {}

    def _broadcast_microphones(self) -> list[tuple[str, str]]:
        """Connected microphones as ``(name, endpoint id)``."""
        try:
            from quill.platform.windows.demo_devices import list_microphones

            return [(mic.name, mic.endpoint_id) for mic in list_microphones(with_ids=True)]
        except Exception:  # noqa: BLE001 - no list stops the check by name, never crashes
            return []

    def _broadcast_windows_microphone(self) -> str:
        """The microphone Windows uses now, by name, or ``""``."""
        try:
            from quill.platform.windows.demo_devices import resolve_microphone

            mic = resolve_microphone("")
        except Exception:  # noqa: BLE001 - no default is no starting choice
            return ""
        return mic.name if mic is not None else ""

    def _broadcast_outputs(self) -> list[str]:
        """Output devices by name, for Hear the broadcast."""
        try:
            from quill.platform.windows.live_stream_monitor import list_outputs

            return list_outputs()
        except Exception:  # noqa: BLE001 - nowhere to hear it is still a usable window
            return []

    # -- the microphone -------------------------------------------------------------------

    def _with_microphone(self, settings: Any) -> Any:
        """*settings* with a named microphone: remembered, the app's, or Windows' now."""
        if settings.microphone:
            return settings
        name, endpoint = self._broadcast_default_microphone()
        if not name:
            name, endpoint = self._broadcast_windows_microphone(), ""
        # The ID as the device list knows it, so finding it again is by identity.
        for mic, mic_id in self._broadcast_microphones():
            if (endpoint and mic_id == endpoint) or mic == name:
                name, endpoint = mic, mic_id
                break
        return replace(settings, microphone=name, microphone_id=endpoint)

    def _microphone_source(self, source: Any, settings: Any) -> Any:
        """The stream's microphone as one named device, never the Windows default.

        Found by its Windows identity first and its name second; with a name, the
        device resolver never picks a different device (MX-181).
        """
        return replace(
            source,
            device=settings.microphone,
            endpoint_id=settings.microphone_id,
            **self._broadcast_mic_options(),
        )

    def _microphone_findings(self, settings: Any) -> list[Finding]:
        if not any(s.source_id == "microphone" for s in settings.enabled()):
            return []
        name = settings.microphone
        connected = self._broadcast_microphones()
        if not name:
            if not connected:
                return [Finding("Stop", "No microphone is connected.")]
            return [Finding("Stop", "Choose the microphone for the stream.")]
        found = any(
            (settings.microphone_id and endpoint == settings.microphone_id) or mic == name
            for mic, endpoint in connected
        )
        if found:
            return []
        return [
            Finding(
                "Stop",
                f"The microphone {name} is not connected. Plug it in, or choose another "
                "microphone for the stream.",
            )
        ]

    @staticmethod
    def _reader_findings(settings: Any, readers: list[str]) -> list[Finding]:
        from quill.core.streaming_targets import reader_name

        on = settings.enabled()
        if len(readers) < 2 or not any(s.source_id == "system" for s in on):
            return []
        others = " and ".join(reader_name(r) for r in readers[1:])
        return [
            Finding(
                "Warn",
                f"System sound stays silent for listeners while {others} also "
                f"{'runs' if len(readers) == 2 else 'run'}: only one screen reader, "
                f"{reader_name(readers[0])}, can be left out of it.",
            )
        ]

    # -- sources the stream can carry ----------------------------------------------------

    def _stream_choices(self, saved) -> tuple[list, dict]:
        """``(StreamSource rows, source_id -> SoundSource)`` for this moment."""
        from quill.core.demo_recording import SoundSource
        from quill.core.streaming import StreamSource

        kept = {s.source_id: s for s in saved}
        sound: dict = {}
        rows = []

        def add(source: SoundSource, *, reader: bool = False) -> None:
            before = kept.get(source.source_id)
            rows.append(
                StreamSource(
                    source.source_id,
                    source.label,
                    on=bool(before and before.on and not reader),
                    level_db=before.level_db if before else 0.0,
                    is_screen_reader=reader,
                )
            )
            sound[source.source_id] = source

        add(SoundSource("microphone", "Microphone", "microphone", enabled=True))
        readers = self._broadcast_readers()
        reader_name, reader_pid = readers[0] if readers else ("", 0)
        add(
            SoundSource(
                "system",
                "System sound, without the screen reader" if reader_pid else "System sound",
                "system",
                enabled=True,
                exclude_process_id=reader_pid,
                exclude_name=reader_name,
            )
        )
        if reader_pid:
            add(
                SoundSource(
                    "screen_reader",
                    "Screen reader speech",
                    "screen-reader",
                    enabled=True,
                    process_id=reader_pid,
                    process_name=reader_name,
                ),
                reader=True,
            )
        every_reader = {name for name, _pid in readers}
        try:
            from quill.platform.windows.audio_sessions import list_sessions
            from quill.platform.windows.process_loopback import READER_PROCESSES

            for session in list_sessions():
                if session.process_id in (0, os.getpid(), reader_pid) or session.system_sounds:
                    continue
                if session.name.lower() in every_reader | READER_PROCESSES:
                    continue  # a screen reader is never a program row (drop.md B2)
                if f"app-{session.name.lower()}" in sound:
                    # One row per program: two processes of one exe (browser or
                    # chat helpers) shared an id, so one was captured twice and
                    # the other never.
                    continue
                add(
                    SoundSource(
                        "application",
                        f"{session.name.removesuffix('.exe')} sound",
                        f"app-{session.name.lower()}",
                        enabled=True,
                        process_id=session.process_id,
                        process_name=session.name,
                    )
                )
        except Exception:  # noqa: BLE001 - programs are optional; the basics remain
            pass
        return rows, sound
