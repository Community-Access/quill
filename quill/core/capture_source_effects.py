"""Effects for each source in QUILL Capture: compression, EQ, loudness and more.

The owner, 2026-12-14: "Can we add effects for each of the items so we can add
compression and whatever else we want to do here, like equalization,
loudness... I think we have code for all of this in quill already, we just
need to wire it in for Capture."

Nothing here is new signal processing. Every effect is one QUILL already has:

* **Heard live, while rehearsing and while recording** -- compression, the
  gate, bass cut and the limiter are :class:`quill.core.mic_processing.MicProcessing`,
  the chain the microphone has always had (drop.md G1). It now runs on every
  source: the microphone on its device thread as before, apps and screen
  readers as their sound arrives (``quill.platform.windows.demo_audio``), and
  the rehearsal mix on each source before it is mixed.
* **Applied when the recording is saved** -- equalization, the de-esser, noise
  reduction, hum removal and loudness are the Converter's FFmpeg filters
  (:func:`quill.core.audio.dsp.build_dsp_filters`, #1255) and the media
  player's equalizer presets (:mod:`quill.core.media.dsp`). Capture already
  mixes each source's own WAV with FFmpeg when a take is saved, so these run
  there, per source, before the mix and before that source's track file.
  They are not heard while rehearsing: there is no live FFmpeg path, and
  loudness needs the whole take to measure anyway. The window says so.

A source is remembered by what it is, not by which run of it: the microphone,
a screen reader by name, an app by its program file name (:func:`effects_key`).

wx-free and platform-free.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields, replace
from typing import Any

from quill.core.mic_processing import FIELD_BY_KEY, MicProcessing

__all__ = [
    "COMPRESSION_CHOICES",
    "EQ_CHOICES",
    "LOUDNESS_CHOICES",
    "SourceEffects",
    "dump_effects",
    "effects_key",
    "load_effects",
]

#: Compression presets: (saved value, spoken name, (threshold dB, ratio, attack
#: ms, release ms, make-up dB)). The settings are MicProcessing's compressor.
_COMPRESSION: tuple[tuple[str, str, tuple[float, float, float, float, float]], ...] = (
    ("gentle", "Gentle", (-24.0, 2.0, 20.0, 250.0, 2.0)),
    ("voice", "Voice", (-18.0, 3.0, 10.0, 150.0, 3.0)),
    ("strong", "Strong", (-24.0, 6.0, 5.0, 100.0, 6.0)),
)
#: (value, name) for the Compression choice, Off first; "custom" is never chosen,
#: it is what a threshold or ratio typed by hand reads as.
COMPRESSION_CHOICES: tuple[tuple[str, str], ...] = (
    ("off", "Off"),
    *((key, name) for key, name, _settings in _COMPRESSION),
)

#: (value, name) for the Equalization choice. Each is an existing QUILL EQ.
EQ_CHOICES: tuple[tuple[str, str], ...] = (
    ("off", "Off"),
    ("voice", "Voice clarity"),  # the Converter's voice clarity (audio.dsp)
    ("podcast", "Podcast voice"),  # the media player's podcast curve (media.dsp)
    ("warmth", "Warmth"),  # the media player's bass curve (media.dsp)
    ("bright", "Brightness"),  # the Converter's treble lift (audio.dsp)
)

#: (value, name) for Loudness: the Converter's targets (audio.dsp.loudness_choices).
LOUDNESS_CHOICES: tuple[tuple[str, str], ...] = (
    ("", "Off"),
    ("podcast", "Podcast, -16 LUFS"),
    ("music", "Streaming, -14 LUFS"),
    ("audiobook", "Audiobook, -20 LUFS"),
    ("broadcast", "Broadcast, -23 LUFS"),
)

_EQ_KEYS = {key for key, _name in EQ_CHOICES}
_LOUDNESS_KEYS = {key for key, _name in LOUDNESS_CHOICES}
#: What a new app or screen reader starts with: nothing (the microphone keeps
#: its own saved sound, which has bass cut and the limiter on to begin with).
_PLAIN = MicProcessing(high_pass=False, limiter=False)


@dataclass(frozen=True)
class SourceEffects:
    """One source's effects. Every default leaves the sound as it is."""

    compressor: bool = False
    threshold_db: float = -18.0
    ratio: float = 3.0
    gate: bool = False
    bass_cut: bool = False
    limiter: bool = False
    eq: str = "off"
    loudness: str = ""
    deesser: bool = False
    noise_reduction: bool = False
    remove_hum: bool = False

    # -- compression presets ------------------------------------------------------

    @property
    def compression(self) -> str:
        """The preset the compressor matches: off, gentle, voice, strong or custom."""
        if not self.compressor:
            return "off"
        for key, _name, settings in _COMPRESSION:
            if (self.threshold_db, self.ratio) == settings[:2]:
                return key
        return "custom"

    def with_compression(self, key: str) -> SourceEffects:
        """A copy with a compression preset chosen (``off`` turns it off)."""
        for preset, _name, settings in _COMPRESSION:
            if preset == key:
                return replace(self, compressor=True, threshold_db=settings[0], ratio=settings[1])
        return replace(self, compressor=False)

    # -- the two halves -------------------------------------------------------------

    def dynamics(self, base: MicProcessing | None = None) -> MicProcessing | None:
        """The live half, as MicProcessing on top of *base*; None when it does nothing.

        *base* is the microphone's saved sound, so its gain and timings stay;
        an app or reader has none, and starts plain.
        """
        settings = base or _PLAIN
        timings: dict[str, float] = {}
        for key, _name, preset in _COMPRESSION:
            if key == self.compression:
                timings = {"attack_ms": preset[2], "release_ms": preset[3], "makeup_db": preset[4]}
        chosen = replace(
            settings,
            compressor=self.compressor,
            threshold_db=FIELD_BY_KEY["threshold_db"].clamp(self.threshold_db),
            ratio=FIELD_BY_KEY["ratio"].clamp(self.ratio),
            gate=self.gate,
            high_pass=self.bass_cut,
            limiter=self.limiter,
            **timings,
        )
        return chosen if chosen.does_anything else None

    @classmethod
    def from_processing(
        cls, processing: MicProcessing | None, saved: SourceEffects | None = None
    ) -> SourceEffects:
        """The microphone's effects: its live sound, plus what is applied when saved."""
        rest = saved or cls()
        if processing is None:
            return replace(rest, compressor=False, gate=False, bass_cut=False, limiter=False)
        return replace(
            rest,
            compressor=processing.compressor,
            threshold_db=processing.threshold_db,
            ratio=processing.ratio,
            gate=processing.gate,
            bass_cut=processing.high_pass,
            limiter=processing.limiter,
        )

    def saved_filters(self) -> tuple[str, ...]:
        """The applied-when-saved half, as FFmpeg filters, in the Converter's order.

        Cleaning first (hum, noise), then the de-esser and tone, then loudness
        last, so it measures the finished sound. Loudness resamples, so the
        recording's own rate is restored after it.
        """
        from quill.core.audio.dsp import DspOptions, build_dsp_filters
        from quill.core.media.dsp import DspSettings, Equalizer, build_audio_filters

        filters = list(
            build_dsp_filters(
                DspOptions(
                    remove_hum=self.remove_hum,
                    noise_reduction=self.noise_reduction,
                    deesser=self.deesser,
                    voice_clarity=self.eq == "voice",
                    treble_boost=self.eq == "bright",
                )
            )
        )
        curve = {"podcast": "podcast", "warmth": "bass"}.get(self.eq)
        if curve:
            filters += build_audio_filters(DspSettings(equalizer=Equalizer.preset(curve)))
        if self.loudness:
            filters += build_dsp_filters(DspOptions(loudness=self.loudness))
            filters.append("aresample=48000")
        return tuple(filters)

    # -- words ----------------------------------------------------------------------

    def describe(self) -> str:
        """Short words for a row: ``Voice compression, Voice clarity EQ``; "" when none."""
        words = []
        compression = self.compression
        if compression == "custom":
            words.append(f"compression {self.ratio:g} to 1")
        elif compression != "off":
            words.append(f"{dict(COMPRESSION_CHOICES)[compression]} compression")
        if self.gate:
            words.append("gate")
        if self.bass_cut:
            words.append("bass cut")
        if self.eq != "off":
            words.append(f"{dict(EQ_CHOICES)[self.eq]} EQ")
        if self.deesser:
            words.append("de-esser")
        if self.noise_reduction:
            words.append("noise reduction")
        if self.remove_hum:
            words.append("hum removal")
        if self.loudness:
            words.append("loudness " + dict(LOUDNESS_CHOICES)[self.loudness].split(", ")[1])
        if self.limiter:
            words.append("limiter")
        text = ", ".join(words)
        return text[:1].upper() + text[1:]

    # -- saving -----------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: object) -> SourceEffects:
        """Saved effects: unknown keys ignored, a bad value left at its default."""
        if not isinstance(data, dict):
            return cls()
        values: dict[str, Any] = {}
        for spec in fields(cls):
            raw = data.get(spec.name)
            if spec.name == "eq":
                if raw in _EQ_KEYS:
                    values["eq"] = raw
            elif spec.name == "loudness":
                if raw in _LOUDNESS_KEYS:
                    values["loudness"] = raw
            elif spec.name in ("threshold_db", "ratio"):
                if (
                    isinstance(raw, (int, float))
                    and not isinstance(raw, bool)
                    and math.isfinite(raw)
                ):
                    values[spec.name] = FIELD_BY_KEY[spec.name].clamp(float(raw))
            elif isinstance(raw, bool):
                values[spec.name] = raw
        return cls(**values)


def effects_key(kind: str, label: str, process_name: str = "") -> str:
    """Who a source is across runs: ``microphone``, ``reader:jaws``, ``app:zoom.exe``."""
    if kind == "microphone":
        return "microphone"
    if kind == "screen_reader":
        return "reader:" + label.casefold()
    if kind == "system":
        return "system"
    return "app:" + (process_name or label).casefold()


def load_effects(data: object) -> dict[str, SourceEffects]:
    """The saved book of effects (capture-source-effects.json); damage loads as empty."""
    if not isinstance(data, dict) or data.get("version") != 1:
        return {}
    sources = data.get("sources")
    if not isinstance(sources, dict):
        return {}
    return {
        key: SourceEffects.from_dict(value)
        for key, value in sources.items()
        if isinstance(key, str) and key and len(key) <= 300
    }


def dump_effects(book: dict[str, SourceEffects]) -> dict[str, Any]:
    """What is written: only sources with an effect on, so the file stays small."""
    plain = SourceEffects()
    return {
        "version": 1,
        "sources": {key: value.to_dict() for key, value in sorted(book.items()) if value != plain},
    }
