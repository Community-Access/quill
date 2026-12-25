"""Player's side of the helper: start it, talk to it, notice when it dies.

The helper is started with :func:`quill.stability.safe_subprocess.spawn_subprocess_safely`
(argv only, no shell, no console window) and put in a kill-on-close job, so it
cannot outlive Player even if Player itself is killed. Its stdout is read on
one daemon thread; when that read hits end-of-file without :meth:`close`
having been asked for, the helper is gone -- crashed, killed, or a plugin took
it down -- and ``on_lost`` is called **once**, on that reader thread. The
caller marshals to its UI thread (Player passes ``wx.CallAfter``).

**The watchdog.** A plugin that *hangs* does not close the pipe: the audio
callback simply stops. The helper's position thread keeps sending how many
callbacks have run (``cb``), and the WASAPI callback runs even while paused, so
a count that stops moving for :data:`STALL_SECONDS` means the audio is stuck --
or the whole helper is (no ``pos`` at all). The watchdog then kills the helper;
the pipe closes, and the loss is reported exactly as a crash is, with
:attr:`PluginHostSession.stalled` set so the sentence can say "stopped
responding". While a chain is loading (:meth:`PluginHostSession.loading`) the
watchdog waits: a slow plugin load is answered by the request's own timeout.
"""

from __future__ import annotations

import itertools
import logging
import os
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import IO, Any, Protocol

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.errors import PluginHostError, ProtocolError
from quill.core.media.plugin_host.launch import helper_python

_log = logging.getLogger(__name__)

HELPER_MODULE = "quill.core.media.plugin_host.helper"
#: No audio callback for this long means a plugin (or the helper) has hung.
STALL_SECONDS = 2.0
#: How long a sound card may take to reopen before the watchdog counts again.
SWITCH_SECONDS = 6.0


class HelperProcess(Protocol):
    """The slice of ``subprocess.Popen`` the session uses (a fake in tests)."""

    stdin: IO[bytes] | None
    stdout: IO[bytes] | None
    pid: int

    def poll(self) -> int | None: ...

    def kill(self) -> None: ...

    def wait(self, timeout: float | None = None) -> int: ...


Spawn = Callable[[Sequence[str]], HelperProcess]


def helper_argv(
    *,
    python: str | None = None,
    blocksize: int = 480,
    queue_ms: float = 200.0,
    extra: Sequence[str] = (),
) -> list[str]:
    """The helper's command line: this interpreter, ``-m``, the helper module.

    The interpreter is :func:`quill.core.media.plugin_host.launch.helper_python`
    unless *python* names one: ``sys.executable`` from source, a portable
    bundle or ``quill.exe``, and ``QuillVilleRuntime.exe`` (whose launcher
    implements ``-m``) in the installed runtime.
    """
    return [
        python or helper_python(),
        "-m",
        HELPER_MODULE,
        "--blocksize",
        str(blocksize),
        "--queue-ms",
        str(queue_ms),
        *extra,
    ]


def _default_spawn(argv: Sequence[str]) -> HelperProcess:
    from quill.stability.safe_subprocess import spawn_subprocess_safely

    process = spawn_subprocess_safely(argv)
    if os.name == "nt":
        try:
            from quill.stability.process_tree import _make_kill_on_close_job

            # Held on the process object: the job (and so the helper) dies with Player.
            process._quill_job = _make_kill_on_close_job(int(process._handle))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - the pipe still ends it when Player exits
            _log.warning("The plugin helper could not be put in a job object.")
    return process


class PluginHostSession:
    """One running helper."""

    def __init__(
        self,
        *,
        argv: Sequence[str],
        on_event: Callable[[protocol.Message], None] | None = None,
        on_lost: Callable[[str], None] | None = None,
        spawn: Spawn | None = None,
        stall_seconds: float = STALL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._argv = list(argv)
        self._stall_seconds = stall_seconds
        self._clock = clock
        self._on_event = on_event
        self._on_lost = on_lost
        self._spawn = spawn or _default_spawn
        self._process: HelperProcess | None = None
        self._ids = itertools.count(1)
        self._write_lock = threading.Lock()
        self._waiters: dict[int, tuple[threading.Event, list[protocol.Message]]] = {}
        self._ready = threading.Event()
        self._closing = False
        self._lost = False
        self.ready_info: protocol.Message = {}
        self.position = 0.0
        self.paused = True
        #: When the last ``pos`` arrived, and the id of the open or seek it reflects.
        self.position_at = 0.0
        self.position_since = 0
        #: The open or cue id of the file that position is in (0: not said).
        self.position_track = 0
        self.stalled = False
        self._callbacks = -1
        self._progress_at = 0.0
        self._loading = 0
        #: The helper is reopening its sound card (it said "switching"); the
        #: watchdog waits for "device" or an error, up to SWITCH_SECONDS.
        self._switching_until = 0.0
        #: The card the helper plays on, from "ready" and each "device".
        self.device_name = ""

    # -- lifecycle ------------------------------------------------------
    def start(self, *, timeout: float = 10.0) -> protocol.Message:
        """Start the helper and wait for its ``ready``; raise if it never comes."""
        self._process = self._spawn(self._argv)
        threading.Thread(target=self._read, name="plugin-host-reader", daemon=True).start()
        if not self._ready.wait(timeout):
            self.close()
            raise PluginHostError("The plugin helper did not start.")
        self._progress_at = self._clock()
        threading.Thread(target=self._watch, name="plugin-host-watchdog", daemon=True).start()
        return self.ready_info

    @contextmanager
    def loading(self) -> Iterator[None]:
        """Hold the watchdog off while a chain loads (its request has a timeout)."""
        self._loading += 1
        try:
            yield
        finally:
            self._loading -= 1
            self._progress_at = self._clock()

    def kill(self) -> None:
        """End the helper at once; the loss is reported as usual."""
        process = self._process
        if process is not None:
            try:
                process.kill()
            except Exception:  # noqa: BLE001 - already gone
                pass

    def _watch(self) -> None:
        while not self._closing and not self._lost:
            time.sleep(min(0.25, self._stall_seconds / 4))
            if self._closing or self._lost or self._loading:
                continue
            if self._clock() < self._switching_until:
                continue
            if self._clock() - self._progress_at > self._stall_seconds:
                _log.warning("The plugin helper stopped responding; ending it.")
                self.stalled = True
                self.kill()
                return

    @property
    def alive(self) -> bool:
        return self._process is not None and not self._lost and self._process.poll() is None

    @property
    def pid(self) -> int | None:
        return self._process.pid if self._process is not None else None

    def close(self) -> None:
        """Ask the helper to quit; kill it if it does not."""
        self._closing = True
        process = self._process
        if process is None:
            return
        try:
            self.send("quit")
        except PluginHostError:
            pass
        try:
            process.wait(timeout=2.0)
        except Exception:  # noqa: BLE001 - any failure to exit ends in a kill
            process.kill()

    # -- talking ----------------------------------------------------------
    def next_id(self) -> int:
        """An id for a command about to be sent (:meth:`send` with ``ident``).

        For a caller that must know the id *before* the answer can arrive: the
        helper may answer on the reader thread before :meth:`send` has returned.
        """
        return next(self._ids)

    def send(self, cmd: str, *, ident: int | None = None, **fields: object) -> int:
        """Send *cmd*; return its id (acks and replies carry it)."""
        if ident is None:
            ident = next(self._ids)
        self._write(ident, cmd, fields)
        return ident

    def _write(self, ident: int, cmd: str, fields: dict[str, object]) -> None:
        process = self._process
        if process is None or process.stdin is None or self._lost:
            raise PluginHostError("The plugin helper is not running.")
        line = protocol.encode({"cmd": cmd, "id": ident, **fields})
        with self._write_lock:
            try:
                process.stdin.write(line)
                process.stdin.flush()
            except (OSError, ValueError) as error:
                raise PluginHostError("The plugin helper stopped answering.") from error

    def request(self, cmd: str, *, timeout: float = 5.0, **fields: object) -> protocol.Message:
        """Send *cmd* and wait for the first reply that names its id."""
        event = threading.Event()
        box: list[protocol.Message] = []
        ident = next(self._ids)
        self._waiters[ident] = (event, box)
        try:
            self._write(ident, cmd, fields)
            if not event.wait(timeout) or not box:
                raise PluginHostError(f"The plugin helper did not answer {cmd!r}.")
            return box[0]
        finally:
            self._waiters.pop(ident, None)

    # -- reader thread ----------------------------------------------------
    def _read(self) -> None:
        process = self._process
        stream: Any = process.stdout if process is not None else None
        reason = "The plugin helper stopped."
        if stream is not None:
            for raw in stream:
                try:
                    message = protocol.decode(raw)
                except ProtocolError:
                    continue
                self._dispatch(message)
        exit_code: int | None = None
        if process is not None:
            try:  # the pipe closes a moment before the exit code is there
                exit_code = process.wait(timeout=1.0)
            except Exception:  # noqa: BLE001 - still running with its pipe closed
                exit_code = process.poll()
        if self.stalled:
            reason = "The plugin helper stopped responding."
        elif exit_code not in (None, 0):
            reason = f"The plugin helper stopped (exit code {exit_code})."
        self._lost = True
        for event, _box in list(self._waiters.values()):
            event.set()
        if not self._closing and self._on_lost is not None:
            self._on_lost(reason)

    def _dispatch(self, message: protocol.Message) -> None:
        kind = message.get("ev")
        if kind == "ready":
            self.ready_info = message
            self.device_name = str(message.get("device", "") or "")
            self._ready.set()
        elif kind == "switching":
            self._switching_until = self._clock() + SWITCH_SECONDS
        elif kind == "device":
            self.device_name = str(message.get("device", "") or "")
            self._switching_until = 0.0
            self._progress_at = self._clock()
        elif kind == "error" and message.get("cmd") == "device":
            self._switching_until = 0.0
            self._progress_at = self._clock()
        elif kind == "pos":
            value = message.get("t")
            if isinstance(value, (int, float)):
                self.position = float(value)
            self.paused = bool(message.get("paused", self.paused))
            self.position_at = self._clock()
            since = message.get("since")
            if isinstance(since, int):
                self.position_since = since
            track = message.get("track")
            if isinstance(track, int):
                self.position_track = track
            count = message.get("cb")
            if not isinstance(count, int) or count != self._callbacks:
                # Moving callbacks (or a helper too old to count them) is progress.
                self._callbacks = count if isinstance(count, int) else -1
                self._progress_at = self.position_at
        ident = message.get("id")
        if isinstance(ident, int) and ident in self._waiters:
            event, box = self._waiters[ident]
            box.append(message)
            event.set()
        if self._on_event is not None:
            self._on_event(message)


__all__ = [
    "HELPER_MODULE",
    "STALL_SECONDS",
    "SWITCH_SECONDS",
    "HelperProcess",
    "PluginHostSession",
    "helper_argv",
]
