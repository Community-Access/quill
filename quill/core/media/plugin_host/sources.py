"""Where the helper's audio comes from: PyAV decoding, or (comparison only) a pipe.

Runs only inside the helper process (:mod:`.helper` imports it); like the
helper, it is never imported by Player.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class Block:
    """One block of audio, ``frames x 2`` float32, and where it came from."""

    data: Any
    pos: float  # source position of the first frame, in seconds
    gen: int  # seek generation; a block from before the last seek is dropped


class Blocker:
    """Cuts arbitrary-length frames into exact ``blocksize`` blocks."""

    def __init__(self, blocksize: int) -> None:
        self.blocksize = blocksize
        self.pending = np.zeros((0, 2), dtype=np.float32)
        self.pending_pos = 0.0

    def reset(self, pos: float) -> None:
        self.pending = np.zeros((0, 2), dtype=np.float32)
        self.pending_pos = pos

    def feed(self, samples: Any, rate: int) -> list[tuple[Any, float]]:
        self.pending = np.concatenate((self.pending, samples)) if len(self.pending) else samples
        blocks = []
        while len(self.pending) >= self.blocksize:
            blocks.append((np.ascontiguousarray(self.pending[: self.blocksize]), self.pending_pos))
            self.pending = self.pending[self.blocksize :]
            self.pending_pos += self.blocksize / rate
        return blocks


class Decoder(threading.Thread):
    """PyAV decode + resample to the device rate, ahead of the callback."""

    def __init__(self, engine: Any, path: str, start: float) -> None:
        super().__init__(name="plugin-host-decoder", daemon=True)
        self.engine = engine
        self.path = path
        self.seek_to: float | None = start if start > 0 else None
        self.lock = threading.Lock()
        self.stop = False

    def request_seek(self, pos: float) -> None:
        with self.lock:
            self.seek_to = max(0.0, pos)
            self.engine.gen += 1
            self.engine.seeking = True
            self.engine.source_done = False
            self.engine.eof_sent = False
            self.engine.queue.clear()
            self.engine.room.set()

    def run(self) -> None:
        import av

        engine = self.engine
        blocker = Blocker(engine.blocksize)
        try:
            container = av.open(self.path)
            stream = container.streams.audio[0]
            stream.thread_type = "AUTO"  # type: ignore[attr-defined]
        except Exception as error:  # noqa: BLE001 - reported, not raised
            engine.out.send({"ev": "error", "msg": f"Could not open the file: {error}"})
            engine.source_done = True
            return
        self.duration = float(container.duration or 0) / 1_000_000
        engine.out.send({"ev": "opened", "duration": self.duration})
        while not self.stop:
            with self.lock:
                target, self.seek_to = self.seek_to, None
                gen = engine.gen
            resampler = av.AudioResampler(format="flt", layout="stereo", rate=engine.rate)
            skip_until = 0.0
            if target is not None:
                container.seek(
                    int(target / stream.time_base), stream=stream, backward=True, any_frame=False
                )
                skip_until = target
            blocker.reset(target or 0.0)
            first = True
            interrupted = False
            for frame in container.decode(stream):
                if self.stop or self.seek_to is not None or gen != engine.gen:
                    interrupted = True
                    break
                frame_pos = float(frame.pts * stream.time_base) if frame.pts is not None else None
                for out_frame in resampler.resample(frame):
                    samples = out_frame.to_ndarray().reshape(-1, 2)
                    if first:
                        start = frame_pos if frame_pos is not None else 0.0
                        if skip_until > start:
                            drop = int((skip_until - start) * engine.rate)
                            samples = samples[drop:]
                            start = skip_until
                        blocker.reset(start)
                        first = False
                    for data, pos in blocker.feed(samples, engine.rate):
                        if not engine.push(Block(data, pos, gen)):
                            interrupted = True
                            break
                    if interrupted:
                        break
                if interrupted:
                    break
            if not interrupted and gen == engine.gen:
                engine.source_done = True
                # Wait for a seek (or quit); the callback reports the end.
                while not self.stop and self.seek_to is None:
                    time.sleep(0.02)
        container.close()


class PcmPipeSource(threading.Thread):
    """Raw float32 stereo from ``mpv --ao=pcm`` through a named pipe (comparison only)."""

    def __init__(self, engine: Any, pipe_name: str, pipe_bytes: int) -> None:
        super().__init__(name="plugin-host-pcm", daemon=True)
        self.engine = engine
        self.pipe_name = pipe_name
        self.pipe_bytes = pipe_bytes
        self.frames_read = 0
        self.stop = False

    def run(self) -> None:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateNamedPipeW.restype = wintypes.HANDLE
        handle = kernel32.CreateNamedPipeW(
            f"\\\\.\\pipe\\{self.pipe_name}",
            0x00000001,  # PIPE_ACCESS_INBOUND
            0x00000000,  # PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT
            1,
            self.pipe_bytes,
            self.pipe_bytes,
            0,
            None,
        )
        engine = self.engine
        engine.out.send({"ev": "pos", "t": 0.0, "pipe": self.pipe_name})
        kernel32.ConnectNamedPipe(handle, None)
        need = engine.blocksize * 2 * 4
        buf = ctypes.create_string_buffer(need)
        got = wintypes.DWORD(0)
        pending = b""
        while not self.stop:
            ok = kernel32.ReadFile(handle, buf, need - len(pending), ctypes.byref(got), None)
            if not ok or got.value == 0:
                break
            pending += buf.raw[: got.value]
            if len(pending) < need:
                continue
            data = np.frombuffer(pending, dtype=np.float32).reshape(-1, 2).copy()
            pending = b""
            pos = self.frames_read / engine.rate
            self.frames_read += engine.blocksize
            engine.push(Block(data, pos, engine.gen))
        engine.source_done = True
        kernel32.CloseHandle(handle)


__all__ = ["Block", "Blocker", "Decoder", "PcmPipeSource"]
