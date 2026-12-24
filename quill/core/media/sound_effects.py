"""The sound effects: loudness, dynamics, speech clarity, stereo and pitch.

The family's shared effects (winamp.md part 4, approved 2026-12-24). Pure data
and the ffmpeg filter strings each step compiles to, so every effect is tested
without an audio device. :func:`quill.core.media.dsp.build_audio_filters` puts
them in the one order the chain is applied in:

1. loudness gain (ReplayGain, or a measured loudness level)
2. low-cut, for hum and rumble
3. hiss and noise reduction
4. the equalizer
5. bass enhancer
6. voice clarity
7. de-esser
8. compressor, or night mode
9. pitch
10. stereo: width, crossfeed, swap, vocal reduction, balance and mono
11. Volume boost
12. the limiter, always last

Every effect is chosen in words -- Off, Light, Medium, Strong -- and the
numbers behind each word are here, in :data:`STEP_FILTERS`, which the Advanced
page reads out (:func:`advanced_lines`). Every filter is a standard ffmpeg one
that the libmpv build QUILL Player downloads carries (checked against it
2026-12-24): ``loudnorm``, ``highpass``, ``afftdn``, ``bass``, ``equalizer``,
``deesser``, ``acompressor``, ``asetrate`` with ``aresample`` and ``atempo``
for pitch, ``extrastereo``, ``crossfeed``, ``pan``, ``stereotools`` and
``alimiter``. ReplayGain is not a filter at all: it is libmpv's own
``replaygain`` option (:func:`replaygain_option`), read from the file's tags.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any, Final

from quill.core.audio.compressor_levels import COMPRESSION_LEVELS

__all__ = [
    "COMPRESSOR_STEPS",
    "CROSSFEED_STEPS",
    "LIMITER_FILTER",
    "LIMITER_THRESHOLD_DB",
    "LIGHT",
    "LOUDNESS_MODES",
    "LOUDNESS_WORDS",
    "MEASURED_LOUDNESS",
    "MEDIUM",
    "NIGHT_MODE_FILTERS",
    "OFF",
    "PITCH_RANGE",
    "STEP_FILTERS",
    "STEP_WORDS",
    "STRONG",
    "SWAP_FILTER",
    "THREE_STEPS",
    "VOCAL_REDUCTION_FILTER",
    "VOICE_CLARITY_FILTERS",
    "WIDTH_RANGE",
    "SoundEffects",
    "advanced_lines",
    "limiter_needed",
    "loudness_filters",
    "peak_gain_db",
    "pitch_filters",
    "pitch_words",
    "replaygain_option",
    "step_words",
    "stereo_filters",
    "width_words",
]

OFF: Final = "off"
LIGHT: Final = "light"
MEDIUM: Final = "medium"
STRONG: Final = "strong"

#: How each step is said and shown.
STEP_WORDS: Final[dict[str, str]] = {
    OFF: "Off",
    LIGHT: "Light",
    MEDIUM: "Medium",
    STRONG: "Strong",
}

#: The steps of most effects, and the compressor's four.
THREE_STEPS: Final = (OFF, LIGHT, STRONG)
COMPRESSOR_STEPS: Final = (OFF, LIGHT, MEDIUM, STRONG)
CROSSFEED_STEPS: Final = THREE_STEPS

#: Even loudness between tracks.
LOUDNESS_MODES: Final = ("off", "track", "album", "measure")
LOUDNESS_WORDS: Final[dict[str, str]] = {
    "off": "Off",
    "track": "ReplayGain, track",
    "album": "ReplayGain, album",
    "measure": "Measure each track",
}

#: The loudness level Measure brings every track to, the podcast and streaming
#: standard (-16 LUFS, a ceiling 1.5 dB under full scale). ``loudnorm`` works
#: at 192 kHz inside, so the rate comes back to 48 kHz straight after it.
MEASURED_LOUDNESS: Final = ("loudnorm=I=-16:TP=-1.5:LRA=11", "aresample=48000")

#: The numbers behind each word, per effect. Medium compression is the same
#: filter QUILL Cast calls Balanced, so a word means one sound in the family.
STEP_FILTERS: Final[dict[str, dict[str, tuple[str, ...]]]] = {
    "low_cut": {
        LIGHT: ("highpass=f=60",),
        STRONG: ("highpass=f=120",),
    },
    "noise": {
        LIGHT: ("afftdn=nr=10:nf=-50",),
        STRONG: ("afftdn=nr=20:nf=-40",),
    },
    "bass": {
        LIGHT: ("bass=g=4:f=100",),
        STRONG: ("bass=g=8:f=100",),
    },
    "deesser": {
        LIGHT: ("deesser=i=0.3:m=0.5:f=0.5",),
        STRONG: ("deesser=i=0.7:m=0.5:f=0.5",),
    },
    "compressor": {
        LIGHT: (COMPRESSION_LEVELS["light"],),
        MEDIUM: (COMPRESSION_LEVELS["balanced"],),
        STRONG: (COMPRESSION_LEVELS["strong"],),
    },
    "crossfeed": {
        LIGHT: ("crossfeed=strength=0.2:range=0.5",),
        STRONG: ("crossfeed=strength=0.5:range=0.5",),
    },
}

#: How much each step of an effect can raise the level, in decibels, for the
#: automatic limiter's sum (:func:`peak_gain_db`).
_STEP_GAIN_DB: Final[dict[str, dict[str, float]]] = {
    "bass": {LIGHT: 4.0, STRONG: 8.0},
}

#: Voice clarity, one switch: a low cut, a presence lift around 3 kilohertz
#: and gentle compression. Separate from the equalizer's Dialogue boost preset.
VOICE_CLARITY_FILTERS: Final = (
    "highpass=f=100",
    "equalizer=f=3000:width_type=o:width=1.5:g=4",
    "acompressor=threshold=-24dB:ratio=2:attack=10:release=200:makeup=1.26",
)
_VOICE_CLARITY_LIFT_DB: Final = 4.0

#: Night mode, one key: strong compression, then the limiter (always last).
NIGHT_MODE_FILTERS: Final = ("acompressor=threshold=-40dB:ratio=8:attack=5:release=200:makeup=3",)

#: The limiter: a ceiling 1 dB under full scale, never raising the level.
LIMITER_FILTER: Final = "alimiter=limit=0.891:attack=5:release=50:level=disabled"
#: Volume boost plus the highest equalizer band (and the bass enhancer and
#: voice clarity's lift) at or above this many decibels can clip, so the
#: limiter turns itself on.
LIMITER_THRESHOLD_DB: Final = 3.0

#: Vocal reduction (karaoke): the middle of the stereo picture, where a studio
#: mix puts the singer, turned all the way down; the sides stay.
VOCAL_REDUCTION_FILTER: Final = "stereotools=mlev=0.015625"
SWAP_FILTER: Final = "pan=stereo|c0=c1|c1=c0"

#: Stereo width, in percent: 0 is mono, 100 as recorded, 200 twice as wide.
WIDTH_RANGE: Final = (0, 200)
#: Pitch, in semitones either way.
PITCH_RANGE: Final = (-6, 6)
_PITCH_RATE: Final = 48000


@dataclass(frozen=True, slots=True)
class SoundEffects:
    """Every effect's setting; the default changes nothing."""

    loudness: str = "off"
    compressor: str = OFF
    night_mode: bool = False
    voice_clarity: bool = False
    noise: str = OFF
    deesser: str = OFF
    low_cut: str = OFF
    crossfeed: str = OFF
    #: 0 (mono) to 200 percent; 100 is as recorded.
    width: int = 100
    swap: bool = False
    vocal_reduction: bool = False
    #: -6 to +6 semitones, the speed kept.
    pitch: int = 0
    bass: str = OFF
    #: Effects off, to compare: every effect set aside, the settings kept.
    bypass: bool = False

    def __post_init__(self) -> None:
        def pick(value: str, allowed: tuple[str, ...], default: str) -> str:
            return value if value in allowed else default

        object.__setattr__(self, "loudness", pick(self.loudness, LOUDNESS_MODES, "off"))
        object.__setattr__(self, "compressor", pick(self.compressor, COMPRESSOR_STEPS, OFF))
        for name in ("noise", "deesser", "low_cut", "crossfeed", "bass"):
            object.__setattr__(self, name, pick(getattr(self, name), THREE_STEPS, OFF))
        low, high = WIDTH_RANGE
        object.__setattr__(self, "width", max(low, min(high, int(self.width))))
        low, high = PITCH_RANGE
        object.__setattr__(self, "pitch", max(low, min(high, int(self.pitch))))
        for name in ("night_mode", "voice_clarity", "swap", "vocal_reduction", "bypass"):
            object.__setattr__(self, name, bool(getattr(self, name)))

    def to_dict(self) -> dict[str, Any]:
        """For saving; ``bypass`` is a moment's comparison and is never kept."""
        data = asdict(self)
        data.pop("bypass", None)
        return data

    @classmethod
    def from_dict(cls, raw: object) -> SoundEffects:
        """Back from :meth:`to_dict`; anything unknown or missing is the default."""
        if not isinstance(raw, dict):
            return cls()
        known = {f.name for f in fields(cls)} - {"bypass"}
        kwargs = {key: value for key, value in raw.items() if key in known}
        try:
            return cls(**kwargs)
        except (TypeError, ValueError):
            return cls()


def step_words(step: str) -> str:
    """``Off``, ``Light``, ``Medium`` or ``Strong``."""
    return STEP_WORDS.get(step, "Off")


def width_words(width: int) -> str:
    """Stereo width in words: ``mono``, ``as recorded``, ``150 percent``."""
    if width <= 0:
        return "mono"
    if width == 100:
        return "as recorded"
    return f"{width} percent"


def pitch_words(semitones: int) -> str:
    """``normal``, ``up 2 semitones``, ``down 1 semitone``."""
    if semitones == 0:
        return "normal"
    way = "up" if semitones > 0 else "down"
    count = abs(semitones)
    return f"{way} {count} semitone{'s' if count != 1 else ''}"


def replaygain_option(effects: SoundEffects, *, has_tags: bool = True) -> str:
    """libmpv's ``replaygain`` value: ``track``, ``album`` or ``no``.

    Only the two ReplayGain modes use it, and only when the file carries the
    tags; a file without them is measured instead (:func:`loudness_filters`).
    """
    if effects.bypass or effects.loudness not in ("track", "album") or not has_tags:
        return "no"
    return effects.loudness


def loudness_filters(effects: SoundEffects, *, has_tags: bool = True) -> list[str]:
    """Step 1: Measure, or a ReplayGain mode on a file with no tags to read."""
    if effects.loudness == "measure" or (effects.loudness in ("track", "album") and not has_tags):
        return list(MEASURED_LOUDNESS)
    return []


def pitch_filters(semitones: int) -> list[str]:
    """Step 9: the pitch moved by *semitones*, the speed kept.

    ``asetrate`` plays the audio faster or slower, which moves the pitch and
    the speed together; ``atempo`` then puts the speed back, and the rate is
    fixed either side so the arithmetic is exact.
    """
    if semitones == 0:
        return []
    ratio = 2 ** (semitones / 12)
    return [
        f"aresample={_PITCH_RATE}",
        f"asetrate={_PITCH_RATE}*{ratio:.6f}",
        f"aresample={_PITCH_RATE}",
        f"atempo={1 / ratio:.6f}",
    ]


def stereo_filters(effects: SoundEffects) -> list[str]:
    """Step 10's own part: width, crossfeed, swap, vocal reduction."""
    filters: list[str] = []
    if effects.width != 100:
        filters.append(f"extrastereo=m={effects.width / 100:g}")
    filters += STEP_FILTERS["crossfeed"].get(effects.crossfeed, ())
    if effects.swap:
        filters.append(SWAP_FILTER)
    if effects.vocal_reduction:
        filters.append(VOCAL_REDUCTION_FILTER)
    return filters


def peak_gain_db(effects: SoundEffects, *, boost_db: float, eq_gains: tuple[float, ...]) -> float:
    """How far the chain can raise a peak: boost, the highest band and the lifts."""
    total = max(0.0, float(boost_db)) + max([0.0, *(float(g) for g in eq_gains)])
    total += _STEP_GAIN_DB["bass"].get(effects.bass, 0.0)
    if effects.voice_clarity:
        total += _VOICE_CLARITY_LIFT_DB
    return total


def limiter_needed(effects: SoundEffects, *, boost_db: float, eq_gains: tuple[float, ...]) -> bool:
    """The automatic limiter: on with night mode, or when the gain can clip."""
    if effects.night_mode:
        return True
    gain = peak_gain_db(effects, boost_db=boost_db, eq_gains=eq_gains)
    return gain >= LIMITER_THRESHOLD_DB - 1e-9


def advanced_lines() -> list[str]:
    """The Advanced page: the numbers behind every word, effect by effect."""
    names = {
        "low_cut": "Low-cut",
        "noise": "Hiss and noise reduction",
        "bass": "Bass enhancer",
        "deesser": "De-esser",
        "compressor": "Compressor",
        "crossfeed": "Crossfeed",
    }
    lines = [
        f"Even loudness, Measure: {', '.join(MEASURED_LOUDNESS)}. ReplayGain track and "
        "album are read from the file's tags by the playback engine, and a file "
        "without them is measured.",
    ]
    for key, label in names.items():
        for step, chain in STEP_FILTERS[key].items():
            lines.append(f"{label}, {step_words(step)}: {', '.join(chain)}")
    lines.append(f"Voice clarity: {', '.join(VOICE_CLARITY_FILTERS)}")
    lines.append(f"Night mode: {', '.join(NIGHT_MODE_FILTERS)}, then the limiter")
    lines.append(f"Swap left and right: {SWAP_FILTER}")
    lines.append(f"Vocal reduction: {VOCAL_REDUCTION_FILTER}")
    lines.append("Stereo width: extrastereo, m is the width divided by 100")
    sample = ", ".join(pitch_filters(1))
    lines.append(f"Pitch, up 1 semitone: {sample}")
    lines.append(
        f"Limiter: {LIMITER_FILTER}; on with night mode, or when Volume boost and "
        f"the highest band add up to {LIMITER_THRESHOLD_DB:g} decibels or more."
    )
    return lines
