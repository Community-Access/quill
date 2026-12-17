"""Microphone sound: gain, high-pass, gate, compressor and limiter (drop.md G1).

One chain for every capture of a microphone in the family -- a Capture or
Studio recording and a live broadcast all open the microphone through
:class:`quill.platform.windows.demo_microphone.MicrophoneSource`, which runs
this chain on each block, so the recorded file and what listeners hear carry
the same voice. A source without settings (``SoundSource.processing`` is
``None``) is left exactly as it arrived, which is how Studio behaves until it
offers the choice.

The order is gain, high-pass, gate, compressor, limiter:

- **Gain** in decibels either side of zero.
- **High-pass** at 80 Hz, two cascaded one-pole sections (12 dB an octave),
  which takes out rumble, desk thumps and air-conditioning hum without
  touching a voice.
- **Gate** that turns *down* rather than off, so a breath between phrases is
  quieter instead of being slammed shut (TG Drop Deck's choice, for the same
  reason). It opens in about 2 ms and closes over the release time.
- **Compressor**: threshold, ratio, attack, release and make-up gain.
- **Limiter**: a ceiling the output never crosses. It needs no look-ahead, so
  it adds no delay: the gain falls at once within the millisecond that would
  cross the ceiling and recovers over the release time, and a final clip
  holds the ceiling exactly.

Levels are worked out per millisecond and the gain is interpolated across
the samples, which keeps the per-block cost to a few dozen Python steps on
top of vectorised numpy (the device thread runs this, never the real-time
callback). Samples are floats on the 16-bit scale (full scale is 32768).
Pure: no wx, no Windows; numpy is imported only when a processor is built.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields, replace
from typing import Any

__all__ = [
    "ChannelProcessor",
    "FIELDS",
    "MicProcessing",
    "MicProcessor",
    "Field",
    "spoken_value",
]

FULL_SCALE = 32768.0
HIGH_PASS_HZ = 80.0
#: The gate opens this fast, so the first syllable after a pause is never clipped.
GATE_OPEN_MS = 2.0
#: Levels and gains are worked out over steps of this length.
STEP_MS = 1.0


@dataclass(frozen=True)
class MicProcessing:
    """What is done to the microphone, as saved. Every field has a safe default."""

    gain_db: float = 0.0
    high_pass: bool = True
    gate: bool = False
    gate_threshold_db: float = -50.0
    #: How far the gate turns the sound down below the threshold (never off).
    gate_reduction_db: float = 15.0
    gate_release_ms: float = 150.0
    compressor: bool = False
    threshold_db: float = -18.0
    ratio: float = 3.0
    attack_ms: float = 10.0
    release_ms: float = 150.0
    makeup_db: float = 0.0
    limiter: bool = True
    ceiling_db: float = -1.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: object) -> MicProcessing:
        """Settings from saved JSON: unknown keys are ignored, values clamped."""
        if not isinstance(data, dict):
            return cls()
        values: dict[str, Any] = {}
        for spec in FIELDS:
            raw = data.get(spec.key)
            if spec.kind == "switch":
                if isinstance(raw, bool):
                    values[spec.key] = raw
                continue
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                continue
            number = float(raw)
            if math.isfinite(number):  # a NaN or infinity loads as the default
                values[spec.key] = spec.clamp(number)
        return cls(**values)

    @property
    def does_anything(self) -> bool:
        """Whether this changes the sound at all."""
        return (
            abs(self.gain_db) >= 0.05
            or self.high_pass
            or self.gate
            or self.compressor
            or self.limiter
        )

    def with_value(self, key: str, value: object) -> MicProcessing:
        """A copy with one setting changed, clamped to its range."""
        spec = FIELD_BY_KEY[key]
        if spec.kind == "switch":
            return replace(self, **{key: bool(value)})
        return replace(self, **{key: spec.clamp(float(value))})  # type: ignore[arg-type]


@dataclass(frozen=True)
class Field:
    """One setting's row in the Microphone sound window."""

    key: str
    label: str
    kind: str  # "switch", "db", "ratio" or "ms"
    low: float = 0.0
    high: float = 0.0
    step: float = 1.0
    big_step: float = 1.0
    #: The switch this value belongs to; the value does nothing while it is off.
    switch: str = ""

    def clamp(self, value: float) -> float:
        return min(self.high, max(self.low, round(value, 2)))


FIELDS: tuple[Field, ...] = (
    Field("gain_db", "Gain", "db", -24.0, 24.0, 1.0, 6.0),
    Field("high_pass", "Take out rumble below 80 hertz", "switch"),
    Field("gate", "Gate: turn the sound down between phrases", "switch"),
    Field("gate_threshold_db", "Gate threshold", "db", -80.0, -20.0, 1.0, 6.0, "gate"),
    Field("gate_reduction_db", "Gate turns down by", "db", 3.0, 40.0, 1.0, 6.0, "gate"),
    Field("gate_release_ms", "Gate release", "ms", 20.0, 1000.0, 10.0, 100.0, "gate"),
    Field("compressor", "Compressor", "switch"),
    Field("threshold_db", "Compressor threshold", "db", -60.0, 0.0, 1.0, 6.0, "compressor"),
    Field("ratio", "Compressor ratio", "ratio", 1.0, 20.0, 0.5, 2.0, "compressor"),
    Field("attack_ms", "Compressor attack", "ms", 1.0, 200.0, 1.0, 10.0, "compressor"),
    Field("release_ms", "Compressor release", "ms", 20.0, 2000.0, 10.0, 100.0, "compressor"),
    Field("makeup_db", "Compressor make-up gain", "db", 0.0, 24.0, 1.0, 6.0, "compressor"),
    Field("limiter", "Limiter", "switch"),
    Field("ceiling_db", "Limiter ceiling", "db", -12.0, 0.0, 0.5, 3.0, "limiter"),
)
FIELD_BY_KEY = {spec.key: spec for spec in FIELDS}
assert {spec.key for spec in FIELDS} == {f.name for f in fields(MicProcessing)}


def spoken_value(spec: Field, value: object) -> str:
    """A setting's value as it is read out: "On", "-50 decibels", "3 to 1"."""
    if spec.kind == "switch":
        return "On" if value else "Off"
    number = float(value)  # type: ignore[arg-type]
    shown = f"{number:g}"
    if spec.kind == "ratio":
        return f"{shown} to 1"
    if spec.kind == "ms":
        return f"{shown} milliseconds"
    return f"{'+' if number > 0 else ''}{shown} decibels"


def _db(value: float) -> float:
    return 10 ** (value / 20)


def _coefficient(ms: float) -> float:
    """The smoothing factor per step for a time constant of *ms*."""
    steps = max(ms / STEP_MS, 1e-6)
    return math.exp(-1.0 / steps)


class MicProcessor:
    """The chain for one open microphone; it keeps its state between blocks."""

    #: A block is solved in pieces no longer than this, so the closed-form
    #: high-pass never raises a coefficient to a huge power.
    _CHUNK = 512

    def __init__(self, settings: MicProcessing, rate: int) -> None:
        import numpy as np

        self._np = np
        self.settings = settings
        self.rate = int(rate)
        self._step = max(1, int(round(self.rate * STEP_MS / 1000)))
        dt = 1.0 / self.rate
        rc = 1.0 / (2 * math.pi * HIGH_PASS_HZ)
        self._hp_alpha = rc / (rc + dt)
        self._hp_state = [(0.0, 0.0), (0.0, 0.0)]  # (last input, last output) per section
        self._gate_gain = 1.0
        self._comp_level_db = -120.0
        self._comp_gain = 1.0
        self._limit_gain = 1.0
        self._gain = _db(settings.gain_db)

    # -- the chain ------------------------------------------------------------------

    def process(self, samples: Any) -> Any:
        """Process one block of float samples (16-bit scale); returns the same length."""
        np = self._np
        data = np.asarray(samples, dtype=np.float64)
        if data.size == 0 or not self.settings.does_anything:
            return data
        s = self.settings
        out = data * self._gain if abs(s.gain_db) >= 0.05 else data.copy()
        if s.high_pass:
            for section in range(2):
                out = self._high_pass(out, section)
        if s.gate:
            out = self._gate(out)
        if s.compressor:
            out = self._compress(out)
        if s.limiter:
            out = self._limit(out)
        return out

    def _high_pass(self, x: Any, section: int) -> Any:
        """One-pole high-pass, y[n] = a(y[n-1] + x[n] - x[n-1]), solved in closed form."""
        np = self._np
        a = self._hp_alpha
        last_x, last_y = self._hp_state[section]
        out = np.empty_like(x)
        for start in range(0, x.size, self._CHUNK):
            piece = x[start : start + self._CHUNK]
            previous = np.concatenate(([last_x], piece[:-1]))
            drive = a * (piece - previous)
            n = np.arange(piece.size, dtype=np.float64)
            powers = a**n  # a^n, from 1 down
            # y[n] = a^(n+1) y[-1] + sum_k a^(n-k) u[k]
            y = powers * (a * last_y + np.cumsum(drive / powers))
            out[start : start + piece.size] = y
            last_x, last_y = float(piece[-1]), float(y[-1])
        self._hp_state[section] = (last_x, last_y)
        return out

    def _steps(self, x: Any) -> tuple[Any, int]:
        """Per-step peak and RMS levels; the last step may be short."""
        np = self._np
        count = -(-x.size // self._step)
        padded = np.zeros(count * self._step)
        padded[: x.size] = x
        grid = padded.reshape(count, self._step)
        return grid, count

    def _spread(self, start: float, gains: Any, size: int) -> Any:
        """Per-step gains spread over the samples, each step ramping from the last."""
        np = self._np
        before = np.concatenate(([start], gains[:-1]))
        ramp = (np.arange(self._step, dtype=np.float64) + 1) / self._step
        per_sample = before[:, None] + (gains - before)[:, None] * ramp[None, :]
        return per_sample.reshape(-1)[:size]

    def _gate(self, x: Any) -> Any:
        np = self._np
        s = self.settings
        grid, count = self._steps(x)
        rms = np.sqrt((grid**2).mean(axis=1)) / FULL_SCALE
        level_db = 20 * np.log10(np.maximum(rms, 1e-9))
        floor = _db(-s.gate_reduction_db)
        opening = _coefficient(GATE_OPEN_MS)
        closing = _coefficient(s.gate_release_ms)
        gains = np.empty(count)
        gain = self._gate_gain
        start = gain
        for index in range(count):
            target = 1.0 if level_db[index] >= s.gate_threshold_db else floor
            factor = opening if target > gain else closing
            gain = target + (gain - target) * factor
            gains[index] = gain
        self._gate_gain = gain
        return x * self._spread(start, gains, x.size)

    def _compress(self, x: Any) -> Any:
        np = self._np
        s = self.settings
        grid, count = self._steps(x)
        rms = np.sqrt((grid**2).mean(axis=1)) / FULL_SCALE
        level_db = 20 * np.log10(np.maximum(rms, 1e-9))
        attack = _coefficient(s.attack_ms)
        release = _coefficient(s.release_ms)
        slope = 1.0 - 1.0 / max(s.ratio, 1.0)
        makeup = _db(s.makeup_db)
        envelope = self._comp_level_db
        gains = np.empty(count)
        for index in range(count):
            level = float(level_db[index])
            factor = attack if level > envelope else release
            envelope = level + (envelope - level) * factor
            over = envelope - s.threshold_db
            gains[index] = _db(-over * slope if over > 0 else 0.0) * makeup
        start = self._comp_gain
        self._comp_level_db = envelope
        self._comp_gain = float(gains[-1])
        return x * self._spread(start, gains, x.size)

    def _limit(self, x: Any) -> Any:
        """A ceiling with no look-ahead: falls at once, recovers over 50 ms."""
        np = self._np
        ceiling = _db(self.settings.ceiling_db) * FULL_SCALE
        grid, count = self._steps(x)
        peaks = np.abs(grid).max(axis=1)
        needed = np.where(peaks > ceiling, ceiling / np.maximum(peaks, 1e-9), 1.0)
        recover = _coefficient(50.0)
        gains = np.empty(count)
        gain = self._limit_gain
        start = gain
        for index in range(count):
            # Recover toward unity, but never above what this step allows.
            gain = min(float(needed[index]), 1.0 + (gain - 1.0) * recover)
            gains[index] = gain
        self._limit_gain = gain
        # A falling gain takes effect for the whole step at once; a rising one
        # ramps, and never passes this step's own allowance, so no sample
        # crosses the ceiling. The clip holds it exactly against rounding.
        before = np.concatenate(([start], gains[:-1]))
        ramp = (np.arange(self._step, dtype=np.float64) + 1) / self._step
        rising = gains > before
        lows = np.where(rising, before, gains)
        per_sample = lows[:, None] + np.where(rising, gains - before, 0.0)[:, None] * ramp
        out = x * per_sample.reshape(-1)[: x.size]
        return np.clip(out, -ceiling, ceiling)


class ChannelProcessor:
    """The same chain for a source with any number of channels (an app, a reader).

    One :class:`MicProcessor` per channel, each keeping its own state between
    blocks, so a stereo app is processed the way the microphone is. QUILL
    Capture runs it on every source's sound as it arrives and on the
    rehearsal mix (quill.core.capture_source_effects).
    """

    def __init__(self, settings: MicProcessing, rate: int, channels: int) -> None:
        self.settings = settings
        self.channels = max(1, int(channels))
        self._chains = [MicProcessor(settings, rate) for _ in range(self.channels)]

    def process(self, frames: Any) -> Any:
        """Process a (frames, channels) block; returns float samples, same shape."""
        import numpy as np

        data = np.asarray(frames, dtype=np.float64).reshape(-1, self.channels)
        out = np.empty_like(data)
        for channel, chain in enumerate(self._chains):
            out[:, channel] = chain.process(data[:, channel])
        return out

    def process_pcm(self, payload: bytes) -> bytes:
        """Process interleaved 16-bit PCM; whole frames only, the rest is kept as is."""
        import numpy as np

        block = 2 * self.channels
        whole = len(payload) - len(payload) % block
        if not whole:
            return payload
        samples = np.frombuffer(payload[:whole], dtype="<i2").reshape(-1, self.channels)
        out = np.clip(np.rint(self.process(samples)), -32768, 32767).astype("<i2")
        return bytes(out.tobytes()) + payload[whole:]
