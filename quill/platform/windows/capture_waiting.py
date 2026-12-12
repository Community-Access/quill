"""Process-only loopback for an executable explicitly chosen ahead of time."""

from __future__ import annotations

import threading
from typing import Any

from quill.core.capture_app_identity import pin_app, verified_instance
from quill.core.demo_recording import SoundSource
from quill.platform.windows.demo_audio import Event, _Source

_RECHECK = 0.5


def _find_root(source: SoundSource, avoid: int) -> tuple[Any, float] | None:
    """One matching process tree. Never guess between independent instances."""
    import psutil

    matches = {}
    children = set()
    for candidate in psutil.process_iter(["pid", "name"]):
        if str(candidate.info.get("name") or "").casefold() != source.process_name:
            continue
        try:
            # process_iter may return cached objects after PID reuse.
            process = psutil.Process(candidate.pid)
            created = process.create_time()
            verified = verified_instance(
                process, name=source.process_name, created=created, avoid=avoid
            )
            if verified.source_id == source.source_id:
                children.update(p.pid for p in process.children(recursive=True))
                matches[process.pid] = process, created
        except (OSError, psutil.Error, ValueError):
            continue
    roots = matches.keys() - children
    return matches[roots.pop()] if len(roots) == 1 else None


class WaitingAppSource(_Source):
    """Wait in silence, attaching only to verified instances of the chosen file."""

    def __init__(self, source: SoundSource, on_event: Event, *, studio_pid: int) -> None:
        super().__init__(source, on_event)
        self._avoid = studio_pid
        self._capture: Any = None

    def open(self, timeout: float = 5.0) -> str:
        from quill.core.capture_app_identity import is_waiting_app

        if not is_waiting_app(self.source):
            return "Invalid application selection. Choose the app file again."
        try:
            pin_app(self.source)
        except ValueError:
            return "The chosen app file changed or is unavailable. Choose it again."
        # Like LoopbackSource, one dedicated MTA worker owns the blocking
        # WASAPI pump. Keep that worker across restarts, including silent gaps.
        self._thread = threading.Thread(
            target=self._run, daemon=True, name=f"capture-wait-{self.source.source_id}"
        )
        self._thread.start()
        return ""

    def _run(self) -> None:
        import psutil

        reported = False
        while not self._stop.is_set():
            try:
                target = _find_root(self.source, self._avoid)
                if target and not self._stop.is_set():
                    failed = self._listen(*target)
                else:
                    failed = False
            except (ImportError, OSError, RuntimeError, psutil.Error):
                failed = True
            finally:
                self._capture = None
            if failed and not reported and not self._stop.is_set():
                self._fail(f"{self.label}: Capture could not open app audio. Retrying.")
                reported = True
            if self._stop.wait(_RECHECK):
                break

    def _listen(self, process: Any, created: float) -> bool:
        """Run until this exact instance leaves. Return True for a device failure."""
        import psutil

        from quill.platform.windows.process_loopback import PcmLoopback

        source = self.source

        def gone() -> bool:
            if self._stop.is_set():
                return True
            try:
                pinned = verified_instance(
                    process, name=source.process_name, created=created, avoid=self._avoid
                )
            except ValueError:
                return True
            return pinned.source_id != source.source_id

        class VerifiedLoopback(PcmLoopback):
            def _target_gone(self) -> bool:
                return gone()

        first = True
        invalid = False

        def receive(payload: bytes, timestamp: float) -> None:
            nonlocal first, invalid
            if invalid or self._stop.is_set() or self._capture is not capture:
                return
            # Recheck after asynchronous activation before accepting any PCM.
            # is_running also detects PID reuse between full tree checks.
            try:
                valid = not gone() if first else process.is_running()
            except (OSError, psutil.Error):
                valid = False
            if not valid:
                invalid = True
                capture.stop()
                return
            first = False
            self._sink(bytes(len(payload)) if self.muted else payload, timestamp)

        capture = VerifiedLoopback(
            process.pid,
            receive,
            exclude=False,
            device_id="",
            alive_every=_RECHECK,
            on_glitch=self.glitches.count,
        )
        self._capture = capture
        if self._stop.is_set():
            return False
        capture.run()
        return bool(capture.error and not gone())

    def close(self) -> None:
        self._stop.set()
        capture = self._capture
        if capture is not None:
            capture.stop()
