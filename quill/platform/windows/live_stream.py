"""Going live: the stream mix, every server, the saved copy and titles (roadmap S1 to S15).

The **stream mix** is built here, live: each source the presenter turned on
for the stream is captured with the recording sources' own classes, and a
mixing thread sums 20-millisecond blocks at each source's stream level into
48 kHz stereo PCM (``live_stream_mix``). Only those sources can reach
listeners; the app's own cues come from its own process, which is never a
source. *Mute everything public* sends silence without disconnecting.

**Every server at once (2026-12-10).** The mix goes to each server the
presenter turned on through its own :class:`StreamConnection` -- its own
encoder, its own bounded queue, its own reconnect loop
(``live_stream_connection``) -- so a server that drops or crawls costs only
its own listeners. With one server everything is said exactly as before; with
several, each sentence starts with the server's name and the status line says
how many are on air.

A saved copy, when chosen, is one more FFmpeg fed the same mix through its
**own** queue and writer thread, so it keeps recording through a dropped
connection *and* through a slow one: only a stream's queue can overflow
(BCAST-026). It can be split into parts (FFmpeg's segment muxer), and every
title sent is written with its time in the show to a list beside it. "On air"
is said only once a server has taken two seconds of encoded audio, and a
refused password stops that server's retries at any attempt (BCAST-027,
``live_stream_air``).

Titles come from the live window, or from a text file another program keeps
current (its first line), checked every two seconds and sent when it changes.
"""

from __future__ import annotations

import logging
import subprocess
import threading
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from quill.core.demo_recording import SoundSource
from quill.core.streaming import (
    StreamingError,
    StreamSettings,
    credential_name,
    loudness_filter,
)
from quill.core.streaming_targets import (
    archive_codec,
    describe_target,
    read_title_file,
    targets,
    title_log_line,
)
from quill.platform.windows.live_stream_air import (
    REFUSED,
    SILENT_CONNECTION_SECONDS,
    STALLED_SECONDS,
    StreamRefused,
    is_auth_refusal,
)
from quill.platform.windows.live_stream_connection import StreamConnection, shoutcast_login
from quill.platform.windows.live_stream_mix import BLOCK, RATE, BlockWriter, StreamMixer
from quill.platform.windows.live_stream_readers import ReaderGuard

logger = logging.getLogger(__name__)

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_BLOCK_SECONDS = BLOCK / RATE
Event = Callable[[str, bool], None]

__all__ = ["LiveStream", "StreamConnection", "StreamMixer", "test_connection"]


class _MixerInput:
    """Stands where a recording source's WAV stream would, feeding the mixer."""

    def __init__(self, mixer: StreamMixer, source_id: str, channels: int) -> None:
        self.mixer = mixer
        self.source_id = source_id
        self.channels = channels
        self.muted = False
        self.first_time: float | None = None

    def write(self, payload: bytes, captured_at: float) -> None:
        if self.first_time is None:
            self.first_time = captured_at
        if not self.muted:
            self.mixer.push(self.source_id, payload, self.channels)

    def finish(self, _end_time: float | None = None) -> None:
        return None


def _release_resource(label: str, release: Callable[[], object]) -> None:
    """One failed device must not strand another device or the archive."""
    try:
        release()
    except Exception:  # noqa: BLE001 - independent device and encoder cleanup
        logger.warning("Could not close a broadcast %s", label)


class LiveStream:
    """One live show: sources, mixer, every server, the saved copy, titles."""

    #: The first pause before a reconnect; it doubles up to 30 seconds.
    _first_wait = 2.0
    #: How often each connection is looked at.
    _tick = 1.0
    #: A half-speed link drops nothing for this long, while listeners fall behind.
    _stream_queue_seconds = 30.0
    #: Listeners this far behind are told about, once.
    _lag_after_seconds = 5.0
    #: The saved copy's queue: only a stalled disk could fill it.
    _archive_queue_seconds = 120.0
    #: How often the now-playing file is read.
    _title_poll_seconds = 2.0

    def __init__(
        self,
        settings: StreamSettings,
        password: str,
        *,
        ffmpeg: str,
        sources: list[SoundSource],
        on_event: Event,
        archive_path: str = "",
        studio_pid: int = 0,
        passwords: Mapping[str, str] | None = None,
    ) -> None:
        self.settings = settings
        self._password = password
        # Every server's password, not only the main one: each backup server's
        # encoder carries its own on the command line too.
        for secret in (password, *(passwords or {}).values()):
            _keep_out_of_reports(secret)
        self.ffmpeg = ffmpeg
        self.on_event = on_event
        self.archive_path = archive_path
        self.studio_pid = studio_pid
        self.sources = sources
        self.started = 0.0
        self._captures: list[Any] = []
        self._archive: subprocess.Popen[bytes] | None = None
        self._archive_out: BlockWriter | None = None
        self._stop = threading.Event()
        self._title = ""
        self._titles: list[str] = []
        #: Hear the broadcast (drop.md G3): a public output while it plays.
        self._monitor: Any = None
        #: Listeners never hear a screen reader through system sound (drop.md B2).
        self.reader_guard = ReaderGuard(self)
        levels = {source.source_id: source.level_db for source in sources}
        # The microphone clocks the mix when it is in the stream (live_stream_mix).
        reference = next((s.source_id for s in sources if s.kind == "microphone"), "")
        self.mixer = StreamMixer(levels, [], reference=reference)
        every = targets(settings)
        keys = dict(passwords or {})
        for secret in keys.values():
            if secret:
                _keep_out_of_reports(str(secret))
        several = len(every) > 1
        self.connections: list[StreamConnection] = []
        for index, target in enumerate(every):
            secret = password if index == 0 else keys.get(credential_name(target), "")
            self.connections.append(
                StreamConnection(
                    self,
                    target,
                    secret,
                    name=describe_target(target, index) if several else "",
                    # The main server logs in through this object, so one stand-in
                    # (a test's, or a future transport's) reaches it.
                    login=(lambda: self._shoutcast_login()) if index == 0 else None,
                )
            )

    # -- the shared settings each connection reads ---------------------------------------

    def _silent_seconds(self) -> float:
        return SILENT_CONNECTION_SECONDS

    def _stalled_seconds(self) -> float:
        return STALLED_SECONDS

    def _shoutcast_login(self) -> Any:
        main = self.connections[0]
        return shoutcast_login(main.settings, main._password)

    def copy_note(self, sentence: str, connection: StreamConnection | None = None) -> str:
        """What else keeps going when one server has a problem."""
        others = connection is not None and any(
            c is not connection and not c.ended for c in self.connections
        )
        if others:
            sentence += " The other servers continue."
        return f"{sentence} The saved copy continues." if self.archive_path else sentence

    # -- the old single-server face (Studio and its tests read these) ------------------------

    @property
    def on_air(self) -> bool:
        return any(c.on_air for c in self.connections)

    @property
    def connected(self) -> bool:
        return any(c.connected for c in self.connections)

    @property
    def ended(self) -> str:
        """Why every server has stopped for good, or ``""`` while any still runs."""
        if self.connections and all(c.ended for c in self.connections):
            return self.connections[0].ended
        return ""

    @property
    def reconnects(self) -> int:
        return sum(c.reconnects for c in self.connections)

    # -- life -----------------------------------------------------------------------

    def start(self) -> None:
        try:
            self._start()
        except BaseException:
            self.stop()
            raise

    def _start(self) -> None:
        from quill.platform.windows.demo_audio import make_source

        problems = []
        for source in self.sources:
            capture = make_source(source, self.on_event, studio_pid=self.studio_pid)
            self._captures.append(capture)
            error = capture.open()
            if error:
                self._captures.pop()
                _release_resource("source", capture.close)
                problems.append(f"{source.label}: {error}")
                continue
            channels = getattr(capture, "channels", 2)
            capture.stream = _MixerInput(self.mixer, source.source_id, channels)
        if problems and not self._captures:
            raise StreamingError("No sound could be opened for the stream. " + "; ".join(problems))
        for problem in problems:
            self.on_event(f"Left out of the stream: {problem}", True)
        if self.archive_path:
            self._archive = self._popen(self._archive_command(), stdout=False, stderr=False)
            self._archive_out = BlockWriter(
                "stream-archive-writer",
                self._to_archive,
                capacity=int(self._archive_queue_seconds / _BLOCK_SECONDS),
                on_overflow=self._archive_overflow,
            )
        self._open_connections()
        for connection in self.connections:
            if connection.out is not None:
                self.mixer.outputs.append(connection.out.put)
        if self._archive_out is not None:
            self.mixer.private_outputs.append(self._archive_out.put)
        self.reader_guard.start()
        if self.settings.monitor_device:
            problem = self.set_monitor(self.settings.monitor_device)
            if problem:
                self.on_event(
                    f"The broadcast cannot be heard on {self.settings.monitor_device}: {problem}",
                    True,
                )
        self.started = time.monotonic()
        self.mixer.start()
        if self.settings.title_file:
            threading.Thread(target=self._watch_titles, daemon=True, name="stream-titles").start()

    def _reopen(self, capture: Any, source: SoundSource) -> Any:
        """Swap *capture* for one opened as *source*; the new one, or ``None``.

        The old capture keeps running until the new one is open, and the mixer
        source keeps its id, level and place, so nothing else notices.
        """
        from quill.platform.windows.demo_audio import make_source

        fresh = make_source(source, self.on_event, studio_pid=self.studio_pid)
        if fresh.open():
            fresh.close()
            return None
        fresh.stream = _MixerInput(self.mixer, source.source_id, getattr(fresh, "channels", 2))
        self._captures = [fresh if c is capture else c for c in self._captures]
        capture.close()
        return fresh

    def _open_connections(self) -> None:
        """Connect every server; one that cannot is said and left out, unless none can."""
        if len(self.connections) == 1:
            self.connections[0].open()  # one server: its failure is the show's, as always
            return
        failures = []
        for connection in self.connections:
            try:
                connection.open()
            except (StreamRefused, StreamingError) as error:
                text = error.args[0] if error.args else str(error)
                connection.ended = text
                failures.append(f"{connection.name}: {text}")
        if len(failures) == len(self.connections):
            raise StreamingError("No server could be reached. " + " ".join(failures))
        for failure in failures:
            self.on_event(f"{failure} The other servers continue.", True)

    def _popen(
        self, command: list[str], *, stdout: bool, stderr: bool = True
    ) -> subprocess.Popen[bytes]:
        # Only an encoder's stderr is read (its progress lines). A pipe nobody
        # reads fills up and stalls the process writing to it, so the archive's
        # goes nowhere.
        return subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE if stdout else subprocess.DEVNULL,
            stderr=subprocess.PIPE if stderr else subprocess.DEVNULL,
            creationflags=_NO_WINDOW,
        )

    def _archive_command(self) -> list[str]:
        path = self.archive_path
        if path.endswith(".flac"):
            codec = ["-c:a", "flac"]
        elif path.endswith(".wav"):
            codec = ["-c:a", "pcm_s16le"]
        elif path.endswith(".mp3"):
            codec = ["-c:a", "libmp3lame", "-b:a", "320k"]
        elif path.endswith(".m4a"):
            codec = ["-c:a", "aac"]
        else:
            codec = archive_codec(self.settings)
        command = [
            self.ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            "pipe:0",
            # The same loudness as the streams, so the copy is what listeners heard.
            *loudness_filter(self.settings),
            *codec,
        ]
        minutes = self.settings.archive_split_minutes
        if minutes and "%" in path:
            command += [
                "-f",
                "segment",
                "-segment_time",
                str(minutes * 60),
                "-reset_timestamps",
                "1",
            ]
        return [*command, path]

    def _to_archive(self, block: bytes) -> None:
        archive = self._archive
        if archive is not None and archive.stdin is not None and archive.poll() is None:
            archive.stdin.write(block)
            archive.stdin.flush()

    def _archive_overflow(self) -> None:
        self.on_event("The saved copy cannot keep up with the disk and has lost some sound.", True)

    # -- titles ------------------------------------------------------------------------

    def _watch_titles(self) -> None:
        path = self.settings.title_file
        last = ""  # the file's line, apart from whether sending it worked
        while not self._stop.wait(self._title_poll_seconds):
            title = read_title_file(path)
            if title and title != last:
                last = title  # a failed send is said once, not every two seconds
                problem = self.update_title(title)
                self.on_event(problem or f"Now playing: {title}", bool(problem))

    def update_title(self, title: str) -> str:
        """Send the now-playing title to every server; ``""`` when all took it."""
        self._title = title
        self._log_title(title)
        problems = []
        live = [c for c in self.connections if not c.ended]
        for connection in live:
            problem = connection.update_title(title)
            if problem:
                problems.append(f"{connection.name}: {problem}" if connection.name else problem)
        if problems and len(problems) == len(live) == 1:
            return problems[0]
        return " ".join(problems)

    def title_log_path(self) -> str:
        """The list of titles beside the saved copy, or ``""`` without one."""
        if not self.archive_path or not self.settings.title_log:
            return ""
        stem = self.archive_path.replace(" part %03d", "")
        return str(Path(stem).with_suffix("")) + " titles.txt"

    def _log_title(self, title: str) -> None:
        elapsed = time.monotonic() - self.started if self.started else 0.0
        line = title_log_line(elapsed, title)
        self._titles.append(line)
        path = self.title_log_path()
        if not path:
            return
        try:
            with open(path, "a", encoding="utf-8") as log:
                log.write(line + "\n")
        except OSError as error:
            logger.warning("Could not write the title list: %s", error)

    # -- control and status ----------------------------------------------------------------

    def set_public_muted(self, muted: bool) -> None:
        self.mixer.public_muted = muted

    @property
    def monitoring(self) -> str:
        """The output the broadcast is heard on, or ``""``."""
        return self._monitor.device if self._monitor is not None else ""

    def set_monitor(self, device: str) -> str:
        """Hear the broadcast on *device*, or stop with ``""``; why not, or ``""``."""
        from quill.platform.windows.live_stream_monitor import BroadcastMonitor

        old, self._monitor = self._monitor, None
        if old is not None:
            if old.put in self.mixer.outputs:
                self.mixer.outputs.remove(old.put)
            old.close()
        if not device:
            return ""
        monitor = BroadcastMonitor(device)
        problem = monitor.start()
        if problem:
            return problem
        self._monitor = monitor
        self.mixer.outputs.append(monitor.put)  # public: muted when listeners are
        return ""

    def saved_files(self) -> list[str]:
        """The saved copy's files, once written (several when split into parts)."""
        if not self.archive_path:
            return []
        path = Path(self.archive_path)
        if "%" not in path.name:
            return [str(path)] if path.exists() else []
        pattern = path.name.replace("%03d", "???")
        return sorted(str(p) for p in path.parent.glob(pattern))

    def status_line(self) -> str:
        from quill.core.demo_recording import format_timestamp

        connections = self.connections
        if len(connections) == 1:
            state = connections[0].state()
        else:
            on = sum(1 for c in connections if c.on_air)
            state = f"On air on {on} of {len(connections)} servers"
        if self.mixer.public_muted:
            state += ", public sound muted"
        elapsed = time.monotonic() - self.started if self.started else 0.0
        parts = [f"{state}, {format_timestamp(elapsed)[:-2]}"]
        if len(connections) > 1:
            for c in connections:
                detail = c.state()
                if c.reconnects:
                    detail += f", {c.reconnects} reconnect{'s' if c.reconnects != 1 else ''}"
                parts.append(f"{c.name}: {detail}")
        parts.append(f"{len(self._captures)} sound source{'s' if len(self._captures) != 1 else ''}")
        if len(connections) == 1 and self.reconnects:
            parts.append(f"{self.reconnects} reconnect{'s' if self.reconnects != 1 else ''}")
        gaps, trims = self.mixer.gaps, self.mixer.trims
        if gaps:
            parts.append(f"{gaps} short gap{'s' if gaps != 1 else ''} in a source")
        if trims:
            parts.append(f"delay trimmed {trims} time{'s' if trims != 1 else ''}")
        for c in connections:
            lost = c.dropped_seconds()
            if lost:
                what = f"{c.name}'s stream" if c.name else "the stream"
                parts.append(f"{lost:.1f} seconds lost from {what}")
        if self._archive_out is not None and self._archive_out.dropped:
            lost_copy = self._archive_out.dropped * _BLOCK_SECONDS
            parts.append(f"{lost_copy:.1f} seconds lost from the copy")
        if self._title:
            parts.append(f"now playing {self._title}")
        if self.archive_path:
            parts.append("saving a copy")
        if self._monitor is not None:
            parts.append(f"heard on {self._monitor.device}")
        held = sorted(self.reader_guard.holding)
        if held:
            parts.append("system sound silent for listeners while a screen reader runs")
        return "; ".join(parts) + "."

    def stop(self) -> None:
        if self._stop.is_set():
            return
        self._stop.set()
        _release_resource("mixer", self.mixer.stop)
        _release_resource("monitor", lambda: self.set_monitor(""))
        for capture in self._captures:
            _release_resource("source", capture.close)
        for connection in self.connections:
            _release_resource("connection", connection.stop)
        writer = self._archive_out
        if writer is not None:
            _release_resource("archive writer", lambda: writer.close(drain=True, timeout=10))
        _release_resource("archive encoder", self._finish_archive)

    def _finish_archive(self) -> None:
        archive, self._archive = self._archive, None
        if archive is not None:
            try:
                if archive.stdin is not None:
                    archive.stdin.close()
                archive.wait(10)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                archive.kill()


def _keep_out_of_reports(password: str) -> None:
    """Have every log line and diagnostic bundle scrub the stream *password*.

    FFmpeg takes an Icecast password only as an argument: ``-/password file``
    is refused ("Unrecognized option '/password'", FFmpeg 9.0.2, 2026-12), so
    while a stream is live it is on the encoder's command line, where other
    processes can read it. That part of review #2724 is still open. Until
    then the command is never logged, and the value is registered so that
    anything which does quote it has it removed.
    """
    from quill.stability.redaction import remember_secret

    remember_secret(password)


def test_connection(settings: StreamSettings, password: str, ffmpeg: str) -> str:
    """A private two-second test: ``""`` when the server accepted it, else why not."""
    _keep_out_of_reports(password)
    if settings.kind == "shoutcast":
        try:
            shoutcast_login(settings, password).close()
        except StreamingError as error:
            return error.args[0] if error.args else str(error)
        return ""
    from quill.core.streaming import encode_args, icecast_output

    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "warning",
        "-f",
        "lavfi",
        "-t",
        "2",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=48000",
        *encode_args(settings),
        *icecast_output(settings, password),
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=30, creationflags=_NO_WINDOW
        )
    except subprocess.TimeoutExpired:
        # Never str() this one: it quotes the whole command, password included.
        return "The test could not run: the server did not answer within 30 seconds."
    except OSError as error:
        return _scrubbed(f"The test could not run: {error}")
    if result.returncode == 0:
        return ""
    lines = (result.stderr or "").strip().splitlines()
    detail = lines[-1] if lines else f"exit code {result.returncode}"
    if is_auth_refusal([detail]):
        return REFUSED
    return _scrubbed(f"The server did not accept the test: {detail}")


def _scrubbed(sentence: str) -> str:
    """*sentence* with every registered stream password removed, should FFmpeg echo one."""
    from quill.stability.redaction import redact_known_secrets

    return redact_known_secrets(sentence)
