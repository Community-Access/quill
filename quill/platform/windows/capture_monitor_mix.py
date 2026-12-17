"""Private rehearsal PCM. No connection to a recording, file or system mixer.

The recorder's input adapters supply 48 kHz signed 16-bit packets. A live
monitor keeps only a short queue. An excerpt keeps each dry source on the
same five-second timeline, including initial silence, gaps and overlaps.
"""

from __future__ import annotations

import threading
from typing import Any

from quill.core.demo_recording import SoundSource

RATE = 48_000
BLOCK = RATE // 50
EXCERPT = RATE * 5
_LIVE_LIMIT = BLOCK * 8
_FADE = RATE // 100
_PEAK = 16_384  # At most half full scale even with simultaneous boosted sources.


class DryInput:
    """A sink for demo_audio.make_source in place of a recording WAV stream."""

    def __init__(self, channels: int, origin: float | None) -> None:
        if channels not in (1, 2):
            raise ValueError("Unsupported input channel count.")
        self.stride = channels * 2
        self._origin = origin
        self._data = bytearray(0 if origin is None else EXCERPT * self.stride)
        self._lock = threading.Lock()
        self._closed = False
        self._muted = False

    @property
    def muted(self) -> bool:
        return self._muted

    @muted.setter
    def muted(self, value: bool) -> None:
        with self._lock:
            self._muted = value
            if value and self._origin is None:
                self._data.clear()

    def write(self, payload: bytes, captured_at: float) -> None:
        with self._lock:
            if self._closed or self._muted:
                return
            stride = self.stride
            size = len(payload) // stride * stride
            if self._origin is None:
                limit = _LIVE_LIMIT * stride
                self._data.extend(payload[max(size - limit, 0) : size])
                del self._data[:-limit]
                return
            start = round((captured_at - self._origin) * RATE) * stride
            left, right = max(0, start), min(len(self._data), start + size)
            if left < right:
                self._data[left:right] = payload[left - start : right - start]

    def read(self, offset: int, frames: int) -> bytes:
        with self._lock:
            size = frames * self.stride
            if self._origin is None:
                block = bytes(self._data[:size])
                del self._data[:size]
                return block.ljust(size, b"\x00")
            start = offset * self.stride
            return bytes(self._data[start : start + size])

    def finish(self) -> None:
        """Ignore any late callback, even a packet already in flight."""
        with self._lock:
            self._closed = True

    def clear(self) -> None:
        with self._lock:
            self._closed = True
            self._data.clear()


class HeadphoneMix:
    """Smooth each adjustment on one shared output clock, with a single peak cap."""

    def __init__(self) -> None:
        import numpy as np

        self._ramp = np.linspace(0, 1, _FADE, dtype=np.float32)[:, None]
        self._last: dict[str, Any] = {}
        self._volume: float | None = None
        #: Each source's live effects (compression, gate, bass cut, limiter),
        #: run on its dry sound here so a change is heard at once.
        self._effects: dict[str, Any] = {}

    def _processed(self, source: SoundSource, samples: Any) -> Any:
        settings = source.processing
        if settings is None or not settings.does_anything:
            self._effects.pop(source.source_id, None)
            return samples
        chain = self._effects.get(source.source_id)
        if chain is None or chain.settings != settings or chain.channels != samples.shape[1]:
            from quill.core.mic_processing import ChannelProcessor

            chain = ChannelProcessor(settings, RATE, samples.shape[1])
            self._effects[source.source_id] = chain
        return chain.process(samples).astype("float32")

    def render(
        self,
        sources: tuple[SoundSource, ...],
        blocks: dict[str, bytes],
        frames: int,
        *,
        volume: int,
        mono: bool,
        ending: bool = False,
    ) -> bytes:
        import numpy as np

        from quill.core.demo_pan import pan_gains, pan_matrix

        mix = np.zeros((frames, 2), dtype=np.float32)
        fade = min(frames, _FADE)
        ramp = self._ramp if fade == _FADE else np.linspace(0, 1, fade)[:, None]
        for source in sources:
            key = source.source_id
            if not source.enabled or key not in blocks:
                self._last.pop(key, None)
                self._effects.pop(key, None)
                continue
            samples = self._processed(
                source, np.frombuffer(blocks[key], dtype="<i2").reshape(frames, -1)
            )
            coeff: tuple[float, ...]
            if samples.shape[1] == 1:
                coeff = pan_gains(source.pan)
            else:
                coeff = pan_matrix(source.pan)
            matrix = np.array(coeff, dtype=np.float32).reshape(2, -1).T
            if mono:
                matrix[:] = matrix.mean(axis=1, keepdims=True)
            matrix *= (10 ** (source.level_db / 20)) * 0.5
            block = samples @ matrix
            prior = self._last.get(key)
            if prior is None:
                block[:fade] *= ramp
            elif not np.array_equal(prior, matrix):
                old = samples[:fade] @ prior
                block[:fade] = old + (block[:fade] - old) * ramp
            self._last[key] = matrix
            mix += block
        # One ceiling for the entire mix; keep both channels in proportion.
        peak = np.abs(mix).max(axis=1, keepdims=True)
        mix *= _PEAK / np.maximum(peak, _PEAK)
        # Apply headphone volume after limiting, so adding more inputs can
        # never overpower a low volume setting.
        target = volume / 100
        if self._volume is not None and self._volume != target:
            mix[:fade] *= self._volume + (target - self._volume) * ramp
            mix[fade:] *= target
        else:
            mix *= target
        self._volume = target
        if ending:
            mix[-fade:] *= ramp[::-1]
            self._last.clear()
            self._volume = None
        return bytes(np.rint(mix).astype("<i2").tobytes())
