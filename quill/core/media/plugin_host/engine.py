"""The helper's audio engine: the decoded-block queue, the chain, the callback.

Split from :mod:`.helper` (GATE-11). Like :mod:`.sources`, it runs only inside
the helper process. It imports neither pedalboard nor PyAV: a plugin here is
whatever object the chain loader put in a :class:`Slot`, so the tests drive the
callback by hand with no sound card and no plugin.

The callback takes one block at a time from the queue the decode thread fills
(:mod:`.sources`), runs it through every plugin not bypassed, then the volume
and **the limiter, last**. Every control is a small op queued for the start of
the next block.

Each block names the file it came from (``Block.track``). When the first block
of a file the helper went on to by itself is heard -- the next track, gapless
or at the start of a crossfade -- the callback posts the ``track`` event the
decode thread left for it in :attr:`Engine.carry`, so Player moves its title,
position and history at the moment the listener hears the change.
"""

from __future__ import annotations

import collections
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from quill.core.media.plugin_host import protocol

#: The limiter's ceiling (about -0.2 dBFS) and how fast it lets go, per block.
LIMIT_CEILING = 0.977
LIMIT_RELEASE = 0.05


@dataclass
class Block:
    """One block of audio, ``frames x 2`` float32, and where it came from."""

    data: Any
    pos: float  # source position of the first frame, in seconds (media time)
    gen: int  # seek generation; a block from before the last seek is dropped
    track: int = 0  # the open or cue id of the file it came from


@dataclass
class Slot:
    """One plugin in the chain."""

    plugin: Any
    path: str
    binary: str
    bypass: bool = False


class Output:
    """stdout, one line at a time from any thread.

    The audio callback never writes the pipe itself: if Player stalled and the
    pipe filled, a blocked write would be a dropout. It hands messages to
    :meth:`post`, and a sender thread writes them.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._queue: collections.deque[protocol.Message] = collections.deque()
        self._wake = threading.Event()
        threading.Thread(target=self._drain, name="plugin-host-sender", daemon=True).start()

    def post(self, message: protocol.Message) -> None:
        """Queue *message* for the sender thread (safe on the audio thread)."""
        self._queue.append(message)
        self._wake.set()

    def _drain(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            while self._queue:
                self.send(self._queue.popleft())

    def send(self, message: protocol.Message) -> None:
        line = protocol.encode(message)
        with self._lock:
            try:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
            except (OSError, ValueError):
                pass  # Player went away; the stdin reader will see EOF and quit


class Engine:
    """The decoded-block queue, the chain, and the WASAPI callback."""

    def __init__(self, out: Any, *, rate: int, blocksize: int, queue_blocks: int) -> None:
        self.out = out
        self.rate = rate
        self.blocksize = blocksize
        self.queue_blocks = max(2, queue_blocks)
        self.queue: collections.deque[Block] = collections.deque()
        self.room = threading.Event()  # set by the callback when it frees a slot
        self.ops: collections.deque[Callable[[], None]] = collections.deque()
        self.chain: list[Slot] = []
        self.filters: list[str] = []
        #: Player's speed; the decode thread stretches the time and keeps the pitch.
        self.speed = 1.0
        self.gain = 1.0
        self.limit_gain = 1.0
        self.paused = True
        self.gen = 0
        self.seeking = False
        self.source_done = False
        self.eof_sent = False
        self.heard_pos = 0.0
        #: The open or cue id of the file being heard.
        self.heard_track = 0
        #: ``track`` events waiting for their file's first block to be heard.
        self.carry: dict[int, protocol.Message] = {}
        self.callbacks = 0
        self.in_callback = False
        self.plugin_errors = 0
        #: The id of the last open or seek whose first block has been heard.
        self.pos_cmd = 0
        self.wait_first_block: list[int] = []

    def post(self, op: Callable[[], None]) -> None:
        """Queue *op* for the start of the next callback."""
        self.ops.append(op)

    # -- audio thread ---------------------------------------------------
    def callback(self, outdata: Any, frames: int, time_info: Any, status: Any) -> None:
        self.in_callback = True
        try:
            self._callback(outdata, frames)
        finally:
            self.in_callback = False

    def _callback(self, outdata: Any, frames: int) -> None:
        self.callbacks += 1
        while self.ops:
            try:
                self.ops.popleft()()
            except Exception:  # noqa: BLE001 - one bad op must not stop the audio
                self.plugin_errors += 1
        block = None
        if not self.paused:
            while self.queue:
                candidate = self.queue.popleft()
                self.room.set()
                if candidate.gen == self.gen:
                    block = candidate
                    break
        if block is None:
            outdata.fill(0)
        else:
            self.seeking = False
            if self.wait_first_block:
                self.pos_cmd = max(self.pos_cmd, *self.wait_first_block)
                self.wait_first_block = []
            outdata[:] = self._process(block.data.T, frames).T[:, :2] * self.gain
            self._limit(outdata, frames)
            self.heard_pos = block.pos
            if block.track != self.heard_track:
                self.heard_track = block.track
                news = self.carry.pop(block.track, None)
                if news is not None:  # the helper went on to this file by itself
                    self.out.post(news)
        if (
            self.source_done
            and not self.queue
            and block is None
            and not self.paused
            and not self.eof_sent
        ):
            self.eof_sent = True
            self.out.post({"ev": "eof", "pos": self.heard_pos})

    def _process(self, signal: Any, frames: int) -> Any:
        """*signal* ``(2, frames)`` through every plugin not bypassed."""
        for slot in self.chain:
            if slot.bypass:
                continue
            try:
                processed = slot.plugin.process(signal, self.rate, buffer_size=frames, reset=False)
            except Exception:  # noqa: BLE001 - a plugin that throws is bypassed, not fatal
                self.plugin_errors += 1
                slot.bypass = True
                self.out.post({"ev": "error", "cmd": "process", "path": slot.path})
                continue
            got = processed.shape[1]
            if got < frames:  # a plugin with latency returns less at first
                padded = np.zeros((processed.shape[0], frames), dtype=np.float32)
                padded[:, frames - got :] = processed
                processed = padded
            signal = processed
        if signal.shape[0] == 1:
            signal = np.repeat(signal, 2, axis=0)
        return signal

    def _limit(self, out: Any, frames: int) -> None:
        """The safety limiter, after everything: a plugin can never clip the output."""
        peak = float(np.abs(out).max()) if out.size else 0.0
        target = 1.0 if peak <= LIMIT_CEILING else LIMIT_CEILING / peak
        start = self.limit_gain
        if target < start:
            end = target
        else:
            end = min(target, start + (1.0 - start) * LIMIT_RELEASE)
        if start < 1.0 or end < 1.0:
            out *= np.linspace(start, end, frames, dtype=np.float32)[:, None]
            np.clip(out, -1.0, 1.0, out=out)
        self.limit_gain = end

    # -- producer side --------------------------------------------------
    def push(self, block: Block) -> bool:
        """Queue *block*, waiting for room; False when a seek made it stale."""
        while len(self.queue) >= self.queue_blocks:
            self.room.clear()
            if block.gen != self.gen:
                return False
            self.room.wait(0.05)
        if block.gen != self.gen:
            return False
        self.queue.append(block)
        return True

    def cut(self) -> None:
        """Drop what is queued: what comes next is decoded afresh (a seek, a new file)."""
        self.gen += 1
        self.seeking = True
        self.source_done = False
        self.eof_sent = False
        self.queue.clear()
        self.room.set()

    def cut_unless_heard(self, track: int, *, timeout: float = 0.5) -> bool:
        """Cut, unless file *track* is already being heard; True when it cut.

        Decided on the audio thread, between two blocks, so "not heard yet" and
        the cut are one step: the ``track`` event for a file can never be sent
        and then taken back. With no callback running (the sound card is being
        reopened) nothing is cut and the answer is False.
        """
        done = threading.Event()
        did: list[bool] = []

        def op() -> None:
            if self.heard_track != track:
                self.cut()
                did.append(True)
            done.set()

        self.post(op)
        done.wait(timeout)
        return bool(did)


__all__ = ["LIMIT_CEILING", "LIMIT_RELEASE", "Block", "Engine", "Output", "Slot"]
