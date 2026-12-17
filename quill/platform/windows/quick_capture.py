"""Reuse the shared Windows recording engine without importing Studio."""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from quill.core.demo_recording import (
    MICROPHONE_KEY,
    DemoRecordingError,
    SoundSource,
    can_start,
    preflight,
    summary,
)
from quill.core.dictation_owner import MicrophoneLock
from quill.core.quick_capture import QuickCaptureRequest, build_plan
from quill.core.speech.ffmpeg import find_ffmpeg
from quill.platform.windows.demo_media import probe_capabilities
from quill.platform.windows.screen_recorder import DemoRecorder
from quill.platform.windows.screen_recorder_check import CheckContext, gather_facts


class QuickCaptureSession:
    """Small runtime boundary shared by UI start, check, rehearsal and stop."""

    def __init__(self, request: QuickCaptureRequest):
        if sys.platform != "win32":
            raise DemoRecordingError("Capture needs Windows. No recording has started.")
        self.request = request
        self.plan = build_plan(request, recorder_pid=os.getpid())
        if self.plan.isolated_pair and not request.window_recording:
            raise DemoRecordingError(
                "Recording two windows is experimental. Turn on Offer recording one window "
                "or an app's windows in Preferences, Experimental."
            )
        self._pair_started = False
        self._retired_windows = set()
        self.ffmpeg = find_ffmpeg()
        if not self.ffmpeg:
            raise DemoRecordingError("This setup needs the QUILL FFmpeg component.")
        self.caps = probe_capabilities(self.ffmpeg)
        self._event = None
        self._lock = None
        self._recorder: DemoRecorder | None = None

    def _isolated_encoder(self, folder: Path, *, trial: bool = False):
        from quill.platform.windows.isolated_capture_encoder import IsolatedWindowEncoder

        if self.request.window is None:
            raise DemoRecordingError("Choose an exact window first.")
        feed = None
        if self.plan.isolated_pair and self.request.pair is not None:
            from quill.platform.windows.isolated_capture_pair import IsolatedPairFeed

            feed = IsolatedPairFeed(
                self.request.pair,
                require_both=trial or not self._pair_started,
                retired=None if trial else self._retired_windows,
                on_status=None if trial else self._event,
            )
        elif self.plan.isolated_group and self.request.group is not None:
            from quill.platform.windows.isolated_capture_group import IsolatedGroupFeed

            def on_switch(identity):
                if self._event:
                    try:
                        from quill.platform.windows.studio_capture import window_target

                        title = window_target(identity.hwnd).label
                    except Exception:
                        title = "an approved application window"
                    self._event(f"Now recording {title}.", False)

            feed = IsolatedGroupFeed(self.request.group, on_switch=on_switch)

        return IsolatedWindowEncoder(
            self.ffmpeg,
            self.plan,
            folder / "video.mkv",
            feed=feed,
            identity=self.request.window,
            encoder=self.caps.h264_encoder,
            log_path=folder / "ffmpeg-screen.log",
        )

    def _test_isolated_encoder(self, folder: Path) -> str:
        encoder = self._isolated_encoder(folder, trial=True)
        try:
            encoder.launch()
            time.sleep(0.25)
            if encoder.stop() != 0 or not encoder.output.is_file():
                return "The isolated window trial did not produce a video."
        except Exception as error:
            return f"Private window recording could not start: {error}"
        return ""

    def check(self) -> tuple[str, bool]:
        if self.plan.screen:
            from quill.platform.windows.studio_capture import physical_pixels, resolve_target

            with physical_pixels():
                resolve_target(self.request.target)
                if self.plan.isolated_pair and self.request.pair is not None:
                    from quill.platform.windows.isolated_capture import identify_window
                    from quill.platform.windows.studio_capture import window_target

                    for side, identity, title in (
                        ("left", self.request.pair.left, self.request.pair.left_label),
                        ("right", self.request.pair.right, self.request.pair.right_label),
                    ):
                        if (
                            identify_window(identity.hwnd) != identity
                            or window_target(identity.hwnd).label != title
                        ):
                            raise DemoRecordingError(
                                f"The {side} window changed. Refresh sources and select it again."
                            )
        holder = (
            MicrophoneLock("capture", key=MICROPHONE_KEY).busy()
            if self.plan.source("microphone")
            else ""
        )
        context = CheckContext(
            self.ffmpeg,
            self.caps,
            0,
            microphone_holder=holder,
            muted_source_ids=self.request.muted_source_ids,
            isolated_trial=self._test_isolated_encoder if self.plan.isolated_window else None,
        )
        with TemporaryDirectory(prefix="quill-capture-check-") as folder:
            facts = gather_facts(self.plan, context, Path(folder))
        findings = preflight(self.plan, facts)
        return summary(self.plan, findings), can_start(findings)

    def start(self, event: Any, auto_stop: Any) -> None:
        # Recheck immediately before recording, so a stale list or disconnected
        # display does not become permission to record a different source.
        message, okay = self.check()
        self._event = event
        if not okay:
            raise DemoRecordingError(message)
        if self.plan.source("microphone"):
            self._lock = MicrophoneLock("capture", key=MICROPHONE_KEY)
            if not self._lock.claim():
                self._lock = None
                raise DemoRecordingError("The microphone is busy.")
        recorder = None
        try:
            recorder = DemoRecorder(
                self.plan,
                ffmpeg=self.ffmpeg,
                caps=self.caps,
                on_event=event,
                isolated_screen=self._isolated_encoder if self.plan.isolated_window else None,
            )
            recorder.auto_stop = auto_stop
            # Set transport state before the first device callback. The same
            # source objects carry mute across pause and subsequent segments.
            for source in self.plan.enabled_sources():
                if source.source_id not in self.request.muted_source_ids:
                    continue
                applied = (
                    recorder.set_microphone_muted(True)
                    if source.kind == "microphone"
                    else recorder.set_source_muted(source.source_id, True)
                )
                if not applied:
                    raise DemoRecordingError("Could not mute a selected audio source.")
            recorder.open_sources()
            recorder.start()
            self._pair_started = self.plan.isolated_pair
        except BaseException:
            try:
                if recorder is not None:
                    recorder.stop_capture()  # preserve recovery data if start partially succeeded
            finally:
                self._release()
            raise
        self._recorder = recorder

    def _release(self) -> None:
        if self._lock:
            self._lock.release()
            self._lock = None

    @property
    def picture_hidden(self) -> bool:
        return self._recorder is not None and self._recorder.picture_hidden

    @property
    def paused(self) -> bool:
        return self._recorder is not None and self._recorder.state == "paused"

    def audio_status(self) -> str:
        return self._recorder.sound_line() if self._recorder is not None else ""

    def source_states(self) -> list[Any]:
        """What's Being Recorded?: each source's state, from the real signal."""
        return self._recorder.source_states() if self._recorder is not None else []

    def elapsed(self) -> float:
        """Seconds recorded so far, pauses left out."""
        return self._recorder.elapsed() if self._recorder is not None else 0.0

    def pause(self) -> None:
        if self._recorder is None:
            raise DemoRecordingError("No recording has started.")
        self._recorder.pause(require_picture_closed=True)

    def resume(self) -> None:
        if self._recorder is None:
            raise DemoRecordingError("No recording has started.")
        self._recorder.resume(require_reviewed_target=True)

    def finish(self, on_stopped: Callable[[], None] | None = None):
        if self._recorder is None:
            raise DemoRecordingError("No recording has started.")
        try:
            return self._recorder.finish(require_screen_closed=True, on_stopped=on_stopped)
        finally:
            self._release()

    def set_picture_hidden(self, hidden: bool) -> None:
        if self._recorder is None:
            raise DemoRecordingError("No recording has started.")
        self._recorder.set_picture_hidden(hidden, strict_restart=True)

    def mute_source(self, source_id: str, mute: bool) -> bool:
        """Mute or unmute one app in the recording."""
        return self._recorder is not None and self._recorder.set_source_muted(source_id, mute)

    def mute_apps(self, mute: bool) -> int:
        """Mute All App Audio; the microphone keeps recording."""
        return self._recorder.set_apps_muted(mute) if self._recorder is not None else 0

    def mute_microphone(self, mute: bool) -> bool:
        return self._recorder is not None and self._recorder.set_microphone_muted(mute)

    def mark(self) -> tuple[int, float]:
        """Mark this moment (drop.md G5): the mark's number and its time in the file."""
        if self._recorder is None:
            raise DemoRecordingError("No recording has started.")
        number = len(self._recorder.markers.user_marks) + 1
        return number, self._recorder.mark(f"Marker {number}", user=True)


def selectable_audio() -> tuple[list[SoundSource], list[SoundSource]]:
    """List verified WASAPI app sessions and separately opt-in screen readers."""
    import psutil

    from quill.platform.windows.app_names import friendly_app_name
    from quill.platform.windows.audio_sessions import list_sessions
    from quill.platform.windows.process_loopback import READER_PROCESSES

    apps: list[SoundSource] = []
    for row in list_sessions():
        pid = row.process_id
        if pid <= 0 or pid == os.getpid() or row.system_sounds:
            continue
        try:
            process = psutil.Process(pid)
            name = process.name().casefold()
            created = process.create_time()
        except psutil.Error:
            continue
        if name in _CAPTURE_PROCESSES:
            continue  # another copy of Capture: its sounds stay out, as ours do
        if name in _READER_HELPERS or _started_by_reader(process, READER_PROCESSES):
            # A reader's own voice (JAWS speaks through fsSynth32.exe). Its
            # reader is offered under screen-reader audio, with the warning;
            # as an ordinary app it would record speech without one.
            continue
        if name in READER_PROCESSES:
            continue  # every running reader is listed below, sound session or not
        else:
            # Refuse an app tree that already contains a screen reader. A
            # sibling reader stays out because we start no system-mix source.
            try:
                if any(
                    child.name().casefold() in READER_PROCESSES
                    for child in process.children(recursive=True)
                ):
                    continue
            except psutil.Error:
                continue
            apps.append(
                SoundSource(
                    "application",
                    friendly_app_name(process) or row.name,
                    f"app-{pid}",
                    True,
                    process_id=pid,
                    process_name=name,
                    process_created=created,
                    follow_restarts=False,
                )
            )
    return _number_twins(apps), running_readers()


#: What people call each screen reader, by its lower-case executable name.
_READER_NAMES = {"jfw.exe": "JAWS", "nvda.exe": "NVDA", "narrator.exe": "Narrator"}


def running_readers() -> list[SoundSource]:
    """Every screen reader running now, whether or not it has spoken yet.

    Readers used to be found only among the sound sessions, and a reader is
    rarely there: JAWS speaks through ``fsSynth32.exe`` (left out above, so
    jfw.exe never had a row), and NVDA or Narrator have no session until they
    first speak through it. So the list said only "Do not include
    screen-reader audio" while all three were running. The recording captures
    the reader's whole process tree, which includes a helper like fsSynth.
    """
    import psutil

    from quill.platform.windows.process_loopback import READER_PROCESSES

    readers: list[SoundSource] = []
    for process in psutil.process_iter(["pid", "name", "create_time"]):
        info = process.info
        name = str(info.get("name") or "").casefold()
        pid = int(info.get("pid") or 0)
        if name not in READER_PROCESSES or pid <= 0 or pid == os.getpid():
            continue
        readers.append(
            SoundSource(
                "screen_reader",
                _READER_NAMES.get(name, name),
                f"reader-{pid}",
                True,
                process_id=pid,
                process_name=name,
                process_created=info.get("create_time"),
                follow_restarts=False,
            )
        )
    readers.sort(key=lambda source: (source.label.casefold(), source.process_id))
    counts: dict[str, int] = {}
    for source in readers:
        counts[source.label] = counts.get(source.label, 0) + 1
    from dataclasses import replace

    return [
        replace(r, label=f"{r.label} (process {r.process_id})") if counts[r.label] > 1 else r
        for r in readers
    ]


def playing_process_ids() -> frozenset[int]:
    """Processes making sound right now, for the list's **Playing now**."""
    from quill.platform.windows.audio_sessions import list_sessions

    return frozenset(row.process_id for row in list_sessions() if row.peak > 0.001)


#: Every name a running QUILL Capture has (installed, portable or from source).
_CAPTURE_PROCESSES = frozenset({"quillcapture.exe"})
#: Processes that speak for a screen reader without being the reader itself.
_READER_HELPERS = frozenset({"fssynth32.exe", "fssynth64.exe"})


def _started_by_reader(process: Any, readers: frozenset[str]) -> bool:
    """True when a screen reader started ``process``, however deep."""
    try:
        return any(parent.name().casefold() in readers for parent in process.parents())
    except Exception:  # noqa: BLE001 - a parent that cannot be read is no reader
        return False


def _number_twins(apps: list[SoundSource]) -> list[SoundSource]:
    """Two copies of one program get their process numbers; one copy does not."""
    from collections import Counter
    from dataclasses import replace

    counts = Counter(app.label for app in apps)
    return [
        replace(app, label=f"{app.label} (process {app.process_id})")
        if counts[app.label] > 1
        else app
        for app in apps
    ]
