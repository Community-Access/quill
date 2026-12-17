"""QUILL Capture's private headphone monitor, dry excerpt and sample player.

Only live and capture modes attach input sinks. Only playback and live modes
open an output. Callers must stop and discard before Record and refuse the
take until discard returns True. All events are delivered on the worker.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass, replace
from typing import Any

from quill.core.demo_recording import LEVEL_RANGE_DB, SoundSource
from quill.platform.windows.capture_monitor_mix import (
    BLOCK,
    EXCERPT,
    RATE,
    DryInput,
    HeadphoneMix,
)

_IDLE_SECONDS = 300.0
_DRAIN_SECONDS = 0.25
_EXCLUSIVE = threading.Lock()
_STARTED = {
    "capture": "Capturing five seconds of rehearsal audio in memory.",
    "live": "Monitoring the selected sources on headphones.",
    "samples": "Playing rehearsal samples, not app audio.",
    "replay": "Playing the five-second rehearsal.",
}
Sources = tuple[SoundSource, ...]


@dataclass(frozen=True)
class _Settings:
    sources: Sources
    mono: bool
    volume: int

    def __post_init__(self) -> None:
        from quill.core.demo_pan import valid_pan

        if not 0 <= self.volume <= 100:
            raise ValueError("Choose a rehearsal volume from 0 to 100.")
        if not self.sources or len(self.routes) != len(self.sources):
            raise ValueError("Choose distinct sources to rehearse.")
        low, high = LEVEL_RANGE_DB
        for source in self.sources:
            if (
                not source.source_id
                or not low <= source.level_db <= high
                or not valid_pan(source.pan)
            ):
                raise ValueError("Check each rehearsal source, level and stereo position.")

    @property
    def routes(self) -> dict[str, SoundSource]:
        # The logical ID alone survives process restarts. Check the entire
        # approved identity, leaving only actual mix controls adjustable --
        # level, position, track and effects.
        return {
            s.source_id: replace(
                s, enabled=True, level_db=0.0, pan=0, track=0, processing=None, filters=()
            )
            for s in self.sources
        }


def _validate_inputs(sources: Sources) -> None:
    from quill.core.capture_app_identity import is_waiting_app

    pids: set[int] = set()
    kinds = [source.kind for source in sources]
    for source in sources:
        if source.process_path or source.process_file_id:
            if not is_waiting_app(replace(source, enabled=True)):
                raise ValueError("Choose the application file again.")
            continue
        if source.kind == "system":
            if (
                source.exclude_process_id
                or source.exclude_name
                or any(k not in ("system", "microphone") for k in kinds)
            ):
                raise ValueError("Use only Capture's self-excluding system audio route.")
        elif source.kind == "microphone":
            if not source.endpoint_id or not source.strict_endpoint:
                raise ValueError("Choose a specific microphone to rehearse.")
        elif (
            source.kind not in ("screen_reader", "application")
            or source.process_id <= 0
            or source.process_id == os.getpid()
            or source.process_id in pids
            or source.process_created is None
            or source.process_created <= 0
            or not source.process_name.strip()
            or source.follow_restarts
        ):
            raise ValueError("Choose an approved application or screen reader again.")
        else:
            pids.add(source.process_id)
    if kinds.count("system") > 1 or kinds.count("microphone") > 1:
        raise ValueError("Choose each input only once.")


def _default_output() -> tuple[str, int]:
    """Resolve one WASAPI output, failing closed on duplicate device names."""
    from quill.platform.windows.audio_routing import list_devices
    from quill.platform.windows.live_stream_monitor import find_output

    devices = list_devices()
    default = next((d for d in devices if d.is_default), None)
    if default is None or sum(d.name == default.name for d in devices) != 1:
        raise OSError("Choose a unique default headphone output.")
    matches = [i for i, api in find_output(default.name) if api == "Windows WASAPI"]
    if len(matches) != 1:
        raise OSError("Choose a unique default headphone output.")
    return default.device_id, matches[0]


def _headphones(index: int) -> Any:
    """Pin the confirmed Windows output. Never retry another device on failure."""
    import sounddevice as sd

    return sd.RawOutputStream(
        samplerate=RATE,
        blocksize=BLOCK,
        channels=2,
        dtype="int16",
        device=index,
        extra_settings=sd.WasapiSettings(auto_convert=True),
    )


def _open_inputs(sources: Sources, stack: ExitStack, cancel: threading.Event) -> dict[str, Any]:
    from quill.platform.windows.demo_audio import make_source

    inputs: dict[str, Any] = {}
    if any(s.process_id for s in sources):
        import psutil

        # Process loopback also includes children. Monitoring a parent of
        # Capture would feed our own output back into its input.
        parents = {p.pid for p in psutil.Process().parents()}
        if any(s.process_id in parents for s in sources):
            raise ValueError("Capture cannot monitor its own process tree.")
    for source in sources:
        if cancel.is_set():
            break
        if not source.enabled:
            continue
        # Dry: the headphone mix runs each source's effects, so they can change
        # while it plays (quill.platform.windows.capture_monitor_mix).
        dry = replace(source, processing=None, filters=())
        capture = make_source(dry, lambda *_: None, studio_pid=os.getpid())
        stack.callback(capture.close)
        if capture.open(timeout=5.0):
            raise OSError("An approved source did not open.")
        inputs[source.source_id] = capture
    return inputs


def _check_inputs(inputs: dict[str, Any]) -> None:
    if any(capture.is_lost() or capture.failed_once for capture in inputs.values()):
        raise OSError("A rehearsal input stopped.")


class CaptureMonitor:
    """One rehearsal at a time. Stop is bounded even if a driver hangs."""

    def __init__(self, on_event: Callable[[str, str], None]) -> None:
        self._event = on_event
        self._lock = threading.Lock()
        self._worker: threading.Thread | None = None
        self._cancel = threading.Event()
        self._restart = threading.Event()
        self._last_change = 0.0
        self._settings: _Settings
        self._discard = False
        self._sinks: dict[str, DryInput] = {}
        self._output: tuple[str, int] | None = None
        self._approved: set[str] = set()
        self._excerpt: dict[str, DryInput] = {}
        self._routes: dict[str, SoundSource] = {}

    @property
    def active(self) -> bool:
        with self._lock:
            return self._worker is not None

    @property
    def has_excerpt(self) -> bool:
        with self._lock:
            return bool(self._excerpt)

    def start(
        self,
        mode: str,
        sources: Sources,
        *,
        headphones_confirmed: bool,
        loop: bool = False,
        mono: bool = False,
        volume: int = 50,
        samples: dict[str, str] | None = None,
    ) -> None:
        if not headphones_confirmed or mode not in _STARTED:
            raise ValueError("Confirm headphone use and select a rehearsal mode.")
        settings = _Settings(tuple(sources), mono, volume)
        labels = dict(samples or {})
        if mode == "samples":
            if labels.keys() != settings.routes.keys() or any(
                kind not in ("music", "speech", "test") for kind in labels.values()
            ):
                raise ValueError("Choose a rehearsal sample for each source.")
        elif labels:
            raise ValueError("Test sounds play only in sample mode.")
        if mode in ("capture", "live"):
            _validate_inputs(settings.sources)
        approved = {s.source_id for s in settings.sources if s.enabled}
        if not approved:
            raise ValueError("Select at least one unmuted source.")
        with self._lock:
            if mode == "replay":
                if settings.routes != self._routes or not approved <= self._excerpt.keys():
                    raise ValueError("Capture a new rehearsal for these sources.")
                approved = set(self._excerpt)
            if self._worker or not _EXCLUSIVE.acquire(blocking=False):
                raise RuntimeError("Wait for the previous rehearsal to stop.")
            try:
                if mode == "capture":
                    self._clear()
                self._discard = False
                self._cancel.clear()
                self._restart.clear()
                self._settings = settings
                self._approved = approved
                self._last_change = time.monotonic()
                self._worker = threading.Thread(
                    target=self._run,
                    args=(mode, loop, labels),
                    daemon=True,
                    name="capture-rehearsal",
                )
                self._worker.start()
            except Exception:
                self._worker = None
                _EXCLUSIVE.release()
                raise

    def update(self, sources: Sources, *, mono: bool = False, volume: int = 50) -> None:
        settings = _Settings(tuple(sources), mono, volume)
        with self._lock:
            if not self._worker:
                return
            if settings.routes != self._settings.routes or any(
                s.enabled and s.source_id not in self._approved for s in settings.sources
            ):
                raise ValueError("Stop and rehearse again after changing approved sources.")
            self._settings = settings
            self._mute()
            self._last_change = time.monotonic()

    def restart(self) -> None:
        """Request a fade and rewind on the output thread, never on live inputs."""
        with self._lock:
            self._restart.set()
            self._last_change = time.monotonic()

    def stop(self) -> bool:
        return self._stop(discard=False)

    def discard(self) -> bool:
        return self._stop(discard=True)

    def _stop(self, *, discard: bool) -> bool:
        with self._lock:
            self._discard |= discard
            if discard and self._worker is None:
                self._clear()
            self._cancel.set()
            worker = self._worker
        if worker and worker is not threading.current_thread():
            worker.join(_DRAIN_SECONDS)
        return not self.active

    def _clear(self) -> None:
        for sink in self._excerpt.values():
            sink.clear()
        self._excerpt.clear()
        self._routes.clear()
        self._output = None

    def _run(self, mode: str, loop: bool, labels: dict[str, str]) -> None:
        event, message = "stopped", "Rehearsal stopped."
        sinks: dict[str, DryInput] = {}
        try:
            from quill.platform.windows.com_apartment import mta

            with ExitStack() as stack:
                stack.enter_context(mta())
                # Never let automatic playback or an A/B replay migrate to
                # speakers if headphones vanish after confirmation.
                if self._output is None:
                    self._output = _default_output()
                inputs = {}
                if mode in ("capture", "live"):
                    inputs = _open_inputs(self._settings.sources, stack, self._cancel)
                if not self._cancel.is_set():
                    if mode == "capture":
                        self._capture(inputs, sinks)
                        event, message = "captured", "Five-second rehearsal ready to replay."
                    else:
                        self._play(mode, inputs, sinks, labels, loop, stack)
        except Exception:
            # Driver messages can include app or endpoint names.
            event, message = "error", "Rehearsal failed. Check the selected sources and headphones."
        finally:
            with self._lock:
                if self._cancel.is_set():
                    event, message = "stopped", "Rehearsal stopped."
                    if self._discard:
                        self._clear()
                if event == "captured":
                    self._excerpt = sinks
                    self._routes = self._settings.routes
                else:
                    for sink in sinks.values():
                        sink.clear()
                self._sinks = {}
                self._worker = None
                _EXCLUSIVE.release()
            self._event(event, message)

    def _capture(self, inputs: dict[str, Any], sinks: dict[str, DryInput]) -> None:
        origin = time.time()
        end = time.monotonic() + EXCERPT / RATE
        self._attach(inputs, sinks, origin)
        try:
            self._event("started", _STARTED["capture"])
            # Let the last audio packet arrive. DryInput clips to the exact window.
            while not self._cancel.wait(0.02):
                _check_inputs(inputs)
                if time.monotonic() >= end + 0.06:
                    break
        finally:
            for key, sink in sinks.items():
                inputs[key].stream = None
                sink.finish()

    def _attach(
        self, inputs: dict[str, Any], sinks: dict[str, DryInput], origin: float | None
    ) -> None:
        for key, capture in inputs.items():
            sinks[key] = DryInput(getattr(capture, "channels", 2), origin)
        with self._lock:
            self._sinks = sinks
            self._mute()
            for key, capture in inputs.items():
                capture.stream = sinks[key]

    def _mute(self) -> None:
        for source in self._settings.sources:
            if source.source_id in self._sinks:
                self._sinks[source.source_id].muted = not source.enabled

    def _play(
        self,
        mode: str,
        inputs: dict[str, Any],
        sinks: dict[str, DryInput],
        labels: dict[str, str],
        loop: bool,
        stack: ExitStack,
    ) -> None:
        mix = HeadphoneMix()
        samples: dict[str, Any] = {}
        length = 0
        if mode == "samples":
            from quill.core.capture_rehearsal_samples import SampleLoop

            samples = {kind: SampleLoop(kind) for kind in set(labels.values())}
            length = max(sample.frames for sample in samples.values())
        elif mode == "replay":
            length = EXCERPT
        else:
            self._attach(inputs, sinks, None)
            for capture in inputs.values():
                stack.callback(setattr, capture, "stream", None)
        if self._cancel.is_set():
            return
        output = _default_output()
        if output != self._output:
            raise OSError("The headphone output changed.")
        if self._cancel.is_set():
            return
        stream = _headphones(output[1])
        stack.callback(stream.close)
        if self._cancel.is_set():
            return
        stream.start()
        if self._cancel.is_set():
            return
        self._event("started", _STARTED[mode])
        offset = 0
        while True:
            _check_inputs(inputs)
            if not stream.active:
                raise OSError("Headphones disconnected.")
            settings = self._settings
            stop = self._cancel.is_set() or time.monotonic() - self._last_change >= _IDLE_SECONDS
            rewind = bool(length and self._restart.is_set())
            if rewind:
                self._restart.clear()
            bounded = mode == "replay" or (mode == "samples" and not loop)
            frames = min(BLOCK, length - offset) if bounded else BLOCK
            end = bounded and offset + frames == length
            if samples:
                shared = {
                    kind: sample.render(offset, frames, loop=loop)
                    for kind, sample in samples.items()
                }
                blocks = {key: shared[kind] for key, kind in labels.items()}
            else:
                buffers = sinks if mode == "live" else self._excerpt
                blocks = {key: buf.read(offset, frames) for key, buf in buffers.items()}
            block = mix.render(
                settings.sources,
                blocks,
                frames,
                volume=settings.volume,
                mono=settings.mono,
                ending=stop or rewind or end,
            )
            stream.write(block)
            if stop or (end and not loop and not rewind):
                stream.stop()
                return
            offset = 0 if rewind or (end and mode == "replay") else offset + frames
