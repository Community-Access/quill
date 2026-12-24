"""DSP model: equalizer, boost/normalize, skip-silence (PRD Sections 7.4-7.6),
and the sound effects (:mod:`quill.core.media.sound_effects`, winamp.md part 4).

Pure data + the ffmpeg/libmpv audio-filter strings they compile to, so the whole
DSP chain is unit-tested without an audio device. The UI hands the resulting
filter list to the libmpv backend as one ``lavfi`` graph (:func:`lavfi_chain`);
on the ``wx.media`` fallback these features are unavailable, and the Player
says so in words rather than doing nothing silently.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from quill.core.media import sound_effects as fx
from quill.core.media.sound_effects import SoundEffects

#: The ten graphic-EQ band centre frequencies (Hz).
EQ_BANDS_HZ: tuple[int, ...] = (31, 62, 125, 250, 500, 1_000, 2_000, 4_000, 8_000, 16_000)

_MAX_GAIN_DB = 12.0
_MAX_BOOST_DB = 12.0

#: The presets in the order the Audio page lists them, each with the name it
#: is spoken by: Flat; then bass, mids and voice, treble; then speech, hearing,
#: the device or room you listen in, and music by kind; then late night. Every
#: name reads cleanly aloud ("R and B", not "R&B"; no abbreviations).
EQ_PRESET_ORDER: tuple[tuple[str, str], ...] = (
    ("flat", "Flat"),
    # bass
    ("bass_subtle", "Bass, subtle"),
    ("bass", "Bass boost"),
    ("bass_deep", "Bass, deep"),
    ("sub_bass", "Sub-bass"),
    ("bass_cut", "Bass cut"),
    # mids and voice
    ("mids", "More mids"),
    ("vocal_presence", "Vocal presence"),
    ("voice", "Voice"),
    # treble
    ("treble_subtle", "Treble, subtle"),
    ("treble", "Treble boost"),
    ("de_ess", "De-ess, softer S sounds"),
    ("smooth_highs", "Smooth highs"),
    # speech
    ("spoken_word", "Spoken word"),
    ("audiobook", "Audiobook"),
    ("podcast", "Podcast"),
    ("voice_clarity", "Voice clarity"),
    ("dialogue", "Dialogue boost"),
    ("loudness", "Loudness at low volume"),
    # hearing
    ("hearing_lift", "Hearing, high-frequency lift"),
    ("hearing_strong", "Hearing, strong high-frequency lift"),
    # where you listen
    ("small_speakers", "Small speakers"),
    ("laptop", "Laptop speakers"),
    ("earbuds", "Earbuds"),
    ("headphones", "Headphones"),
    ("car", "Car"),
    ("large_room", "Large room"),
    # music
    ("acoustic", "Acoustic"),
    ("classical", "Classical"),
    ("country", "Country"),
    ("electronic", "Electronic"),
    ("hip_hop", "Hip-hop"),
    ("jazz", "Jazz"),
    ("live", "Live"),
    ("metal", "Metal"),
    ("orchestral", "Orchestral"),
    ("rnb", "R and B"),
    ("rock", "Rock"),
    # late night
    ("night", "Late night"),
)

#: Named EQ presets: a gain (dB) per band, in ``EQ_BANDS_HZ`` order
#: (31, 62, 125, 250, 500 Hz, 1, 2, 4, 8, 16 kHz).
EQ_PRESETS: dict[str, tuple[float, ...]] = {
    "flat": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    "bass_subtle": (3, 3, 2, 1, 0, 0, 0, 0, 0, 0),
    "bass": (6, 5, 4, 2, 0, 0, 0, 0, 0, 0),
    "bass_deep": (8, 7, 5, 2, 0, 0, 0, 0, 0, 0),
    "sub_bass": (10, 8, 3, 0, 0, 0, 0, 0, 0, 0),
    "bass_cut": (-8, -6, -4, -2, 0, 0, 0, 0, 0, 0),
    "mids": (0, 0, 1, 3, 4, 4, 3, 1, 0, 0),
    "vocal_presence": (-2, -1, 0, 1, 2, 4, 5, 3, 1, 0),
    "voice": (-3, -2, 0, 2, 3, 3, 2, 1, 0, -1),
    "treble_subtle": (0, 0, 0, 0, 0, 0, 1, 2, 3, 3),
    "treble": (0, 0, 0, 0, 0, 1, 2, 4, 5, 6),
    "de_ess": (0, 0, 0, 0, 0, 0, 0, -2, -5, -3),
    "smooth_highs": (0, 0, 0, 0, 0, 0, -1, -2, -3, -4),
    "spoken_word": (-6, -5, -3, 0, 2, 3, 3, 2, 0, -2),
    "audiobook": (-5, -4, -2, 0, 2, 3, 2, 1, -1, -3),
    "podcast": (-6, -4, -1, 2, 3, 3, 2, 0, -2, -3),
    "voice_clarity": (-4, -3, -1, 0, 1, 3, 5, 4, 2, 0),
    "dialogue": (-4, -3, -2, 0, 3, 5, 4, 2, 0, -1),
    "loudness": (6, 5, 3, 0, -1, 0, 0, 2, 4, 5),
    "hearing_lift": (0, 0, 0, 0, 0, 1, 3, 5, 7, 7),
    "hearing_strong": (0, 0, 0, 0, 1, 2, 5, 8, 10, 10),
    "small_speakers": (0, 2, 4, 3, 1, 0, 0, 1, 2, 2),
    "laptop": (0, 1, 4, 4, 2, 0, 0, 1, 2, 3),
    "earbuds": (4, 3, 2, 0, 0, 0, -1, 0, 2, 3),
    "headphones": (2, 2, 1, 0, 0, 0, 0, 1, 1, 2),
    "car": (4, 3, 2, 0, -1, 0, 1, 2, 3, 3),
    "large_room": (-2, -1, 0, 0, 1, 1, 2, 2, 1, 0),
    "acoustic": (2, 2, 1, 1, 1, 2, 3, 3, 2, 1),
    "classical": (4, 3, 2, 1, -1, -1, 0, 2, 3, 4),
    "country": (2, 2, 1, 0, -1, 0, 2, 3, 3, 2),
    "electronic": (6, 5, 2, 0, -2, 0, 1, 3, 4, 5),
    "hip_hop": (7, 6, 3, 1, -1, -1, 1, 1, 2, 3),
    "jazz": (3, 2, 1, 2, -1, -1, 0, 1, 2, 3),
    "live": (-2, 0, 2, 3, 3, 3, 2, 1, 1, 1),
    "metal": (6, 5, 3, 0, -3, -2, 2, 4, 5, 5),
    "orchestral": (3, 3, 2, 1, 0, 0, 1, 2, 3, 3),
    "rnb": (5, 6, 3, 0, -2, -1, 1, 2, 3, 3),
    "rock": (5, 4, 2, -1, -2, -1, 2, 3, 4, 4),
    "night": (-2, -1, 0, 1, 2, 2, 0, -2, -4, -6),
}


def _clamp(value: float, limit: float) -> float:
    return max(-limit, min(limit, float(value)))


@dataclass(frozen=True, slots=True)
class Equalizer:
    """A 10-band graphic EQ: a gain in dB per band (clamped to +/-12)."""

    gains: tuple[float, ...] = field(default=(0.0,) * len(EQ_BANDS_HZ))
    name: str = "flat"

    def __post_init__(self) -> None:
        clamped = tuple(_clamp(g, _MAX_GAIN_DB) for g in self.gains[: len(EQ_BANDS_HZ)])
        clamped = clamped + (0.0,) * (len(EQ_BANDS_HZ) - len(clamped))
        object.__setattr__(self, "gains", clamped)

    @classmethod
    def preset(cls, name: str) -> Equalizer:
        """Build an equalizer from a named preset (unknown name -> flat)."""
        gains = EQ_PRESETS.get(name, EQ_PRESETS["flat"])
        resolved = name if name in EQ_PRESETS else "flat"
        return cls(gains=tuple(float(g) for g in gains), name=resolved)

    @property
    def is_flat(self) -> bool:
        return all(abs(g) < 0.01 for g in self.gains)


@dataclass(frozen=True, slots=True)
class DspSettings:
    """The full DSP chain state for the Audio panel."""

    equalizer: Equalizer | None = None
    boost_db: float = 0.0
    normalize: bool = False
    skip_silence: bool = False
    #: -100 (full left) to 100 (full right); 0 is the centre.
    balance: int = 0
    #: Both channels mixed into each ear, for listening with one.
    mono: bool = False
    #: Every other effect: loudness, dynamics, clarity, stereo and pitch.
    effects: SoundEffects = field(default_factory=SoundEffects)

    def __post_init__(self) -> None:
        object.__setattr__(self, "boost_db", max(0.0, _clamp(self.boost_db, _MAX_BOOST_DB)))
        object.__setattr__(self, "balance", int(_clamp(self.balance, 100)))


def build_audio_filters(settings: DspSettings, *, has_replaygain_tags: bool = True) -> list[str]:
    """Compile ``settings`` into an ordered list of ffmpeg/libmpv filter strings.

    The order (winamp.md part 4): skip silence first, so pauses are judged on
    the sound as recorded; then loudness gain (Normalize beside it), low-cut,
    noise reduction, the equalizer, bass enhancer, voice clarity, de-esser,
    compressor or night mode, pitch, stereo (width, crossfeed, swap, vocal
    reduction, then balance and mono as one ``pan``), Volume boost, and the
    limiter always last. Anything off contributes nothing, so a default
    :class:`DspSettings` yields an empty list (no processing). Mono puts half
    of each channel in both ears; balance turns the far side down, never up.

    Effects off (``effects.bypass``) sets every effect aside, the equalizer and
    boost included, and keeps Balance and Mono: they are about which ear hears
    what, and comparing must never move the sound out of the ear in use.
    *has_replaygain_tags* False measures a file a ReplayGain mode cannot read.
    """
    effects = settings.effects
    pan = _pan_filter(settings.balance, mono=settings.mono)
    if effects.bypass:
        return [pan] if pan else []
    filters: list[str] = []
    if settings.skip_silence:
        filters.append("silenceremove=stop_periods=-1:stop_duration=1:stop_threshold=-50dB")
    filters += fx.loudness_filters(effects, has_tags=has_replaygain_tags)
    if settings.normalize:
        filters.append("dynaudnorm")
    filters += fx.STEP_FILTERS["low_cut"].get(effects.low_cut, ())
    filters += fx.STEP_FILTERS["noise"].get(effects.noise, ())
    eq = settings.equalizer
    gains = eq.gains if eq is not None else ()
    if eq is not None and not eq.is_flat:
        for hz, gain in zip(EQ_BANDS_HZ, eq.gains, strict=False):
            if abs(gain) >= 0.01:
                filters.append(f"equalizer=f={hz}:width_type=o:width=1:g={gain:g}")
    filters += fx.STEP_FILTERS["bass"].get(effects.bass, ())
    if effects.voice_clarity:
        filters += fx.VOICE_CLARITY_FILTERS
    filters += fx.STEP_FILTERS["deesser"].get(effects.deesser, ())
    if effects.night_mode:
        filters += fx.NIGHT_MODE_FILTERS
    else:
        filters += fx.STEP_FILTERS["compressor"].get(effects.compressor, ())
    filters += fx.pitch_filters(effects.pitch)
    filters += fx.stereo_filters(effects)
    if pan:
        filters.append(pan)
    if settings.boost_db > 0.01:
        filters.append(f"volume={settings.boost_db:g}dB")
    if fx.limiter_needed(effects, boost_db=settings.boost_db, eq_gains=gains):
        filters.append(fx.LIMITER_FILTER)
    return filters


def effects_in_order(settings: DspSettings) -> list[str]:
    """Every effect that is on, in words, in the order it is applied.

    What Ctrl+Shift+E reads after the equalizer's bands and Balance, which the
    Audio page says itself; empty while Effects off is on.
    """
    effects = settings.effects
    if effects.bypass:
        return []
    said: list[str] = []
    if settings.skip_silence:
        said.append("Skip silence")
    if effects.loudness != "off":
        said.append(f"Even loudness, {fx.LOUDNESS_WORDS[effects.loudness]}")
    if settings.normalize:
        said.append("Normalize loudness")
    for key, name in (("low_cut", "Low-cut"), ("noise", "Noise reduction")):
        said += _step_said(name, getattr(effects, key))
    eq = settings.equalizer
    if eq is not None and not eq.is_flat:
        said.append("Equalizer")
    said += _step_said("Bass enhancer", effects.bass)
    if effects.voice_clarity:
        said.append("Voice clarity")
    said += _step_said("De-esser", effects.deesser)
    if effects.night_mode:
        said.append("Night mode")
    else:
        said += _step_said("Compressor", effects.compressor)
    if effects.pitch:
        said.append(f"Pitch {fx.pitch_words(effects.pitch)}")
    if effects.width != 100:
        said.append(f"Stereo width {fx.width_words(effects.width)}")
    said += _step_said("Crossfeed", effects.crossfeed)
    if effects.swap:
        said.append("Left and right swapped")
    if effects.vocal_reduction:
        said.append("Vocal reduction")
    if settings.boost_db > 0.01:
        said.append(f"Volume boost plus {settings.boost_db:g} decibels")
    gains = eq.gains if eq is not None else ()
    if fx.limiter_needed(effects, boost_db=settings.boost_db, eq_gains=gains):
        said.append("Limiter")
    return said


def _step_said(name: str, step: str) -> list[str]:
    return [] if step == fx.OFF else [f"{name} {fx.step_words(step).lower()}"]


def lavfi_chain(filters: list[str]) -> str:
    """*filters* as one libmpv ``af`` value: a single ``lavfi`` graph.

    libmpv reads a bare filter's options itself, and it refuses ``pan``'s
    ``c0=c1`` form outright (checked against the shipped build 2026-12-24),
    which took the whole chain with it -- so Balance and Mono had never been
    heard. Inside a ``lavfi`` graph ffmpeg reads every option, as Quill Radio's
    Sound Enhancements already do. "" clears the chain.
    """
    return f"lavfi=[{','.join(filters)}]" if filters else ""


def _pan_filter(balance: int, *, mono: bool) -> str:
    """The ``pan`` filter for *balance* and *mono*, or "" when neither is set."""
    if balance == 0 and not mono:
        return ""
    value = balance / 100
    left = 1.0 - value if value > 0 else 1.0
    right = 1.0 + value if value < 0 else 1.0
    if mono:
        return (
            f"pan=stereo|c0={0.5 * left:g}*c0+{0.5 * left:g}*c1"
            f"|c1={0.5 * right:g}*c0+{0.5 * right:g}*c1"
        )
    return f"pan=stereo|c0={left:g}*c0|c1={right:g}*c1"


__all__ = [
    "EQ_BANDS_HZ",
    "EQ_PRESETS",
    "EQ_PRESET_ORDER",
    "DspSettings",
    "Equalizer",
    "SoundEffects",
    "build_audio_filters",
    "effects_in_order",
    "lavfi_chain",
]
