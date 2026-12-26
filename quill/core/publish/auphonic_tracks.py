"""Per-track and master settings for an Auphonic multitrack production (#2200).

Pure and wx-free: no network, no files. A :class:`MultitrackPlan` is an ordered
list of tracks, each with its own :class:`TrackSettings`, plus the
:class:`MasterSettings` of the final mix. It becomes the ``multi_input_files``
list and the master ``algorithms`` block of a production body
(:func:`quill.core.publish.auphonic_plan.production_body`), and into plain
sentences for the confirmation (:meth:`MultitrackPlan.describe`).

Two promises:

* **Nothing is dropped silently.** A setting that cannot be honoured (a
  ducking fade on a track that is not ducking, a value Auphonic has no such
  choice for, a duplicate track name) is a sentence from :meth:`problems`, and
  :meth:`entries` / :meth:`master_algorithms` refuse to build until there are
  none. ``None`` always means "not chosen: leave it to the preset or to
  Auphonic's own default", and is never sent.
* **Names are pinned.** :data:`FIELD_STATUS` lists every field name this module
  can send and how it was checked. The names, value lists and ranges were read
  on 2026-12-21 from ``auphonic.com/api/info/algorithms.json`` and
  ``auphonic.com/help/api/multitrack.html``, through a summarising reader, not
  from a live production: the status says which of the two named each field.
  The loudness field is ``loudnessmethod`` (never ``loudnesstype``).

The tables below are the values Auphonic's algorithm list offers; a value
outside them is refused rather than guessed at.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic_options as options

#: Auphonic mixes a multitrack production from at least two tracks.
MIN_TRACKS = 2


class AuphonicTrackSettingsError(CodedError):
    """A multitrack plan was asked to build with settings that cannot be sent."""

    code = "QUILL-PUBLISH-AUPHONIC-TRACKS"


# -- value tables (algorithms.json, 2026-12-21; see the module docstring) ----------------

ROLES: tuple[tuple[str, str], ...] = (
    ("auto", "Automatic"),
    ("foreground", "Foreground: the main sound"),
    ("background", "Background: softer support, such as music"),
    ("ducking", "Ducking background: lowered while another track is speaking"),
    ("unchanged", "Unchanged: keep the fades you prepared"),
)
COMPRESSORS: tuple[tuple[str, str], ...] = (
    ("auto", "Auto"),
    ("soft", "Soft"),
    ("medium", "Medium"),
    ("hard", "Hard"),
    ("off", "Off"),
)
CLASSIFIERS: tuple[tuple[str, str], ...] = (
    ("on", "Decide automatically between speech and music"),
    ("speech", "Always speech"),
    ("music", "Always music"),
)
FILTER_METHODS: tuple[tuple[str, str], ...] = (
    ("hipfilter", "High-pass filter"),
    ("autoeq", "Voice AutoEQ"),
    ("bwe", "Voice AutoEQ with bandwidth extension"),
    ("studiovoice", "Studio Voice (beta)"),
)
DENOISE_METHODS = ("classic", "dynamic", "speech_isolation", "static")
DENOISE_AMOUNTS = (0, 3, 6, 9, 12, 15, 18, 24, 30, 36, 100)  # 0 = Auphonic's automatic
BREATH_AMOUNTS = (3, 6, 9, 12, 15, 18, 24, 30, 36, 42, 48, 100)
HUM_FREQUENCIES = (0, 50, 60)  # 0 = automatic
HUM_AMOUNTS = (0, 3, 6, 9, 12, 15, 18, 24, 30, 100)  # 0 = automatic
LEVELER_STRENGTHS = tuple(range(0, 121, 10))
PANS = (
    "L100", "L75", "L50", "L25", "L20", "L15", "L10", "L05",
    "C",
    "R05", "R10", "R15", "R20", "R25", "R50", "R75", "R100",
)  # fmt: skip
GAINS = (6, 5, 4, 3, 2, 0, -2, -3, -4, -5, -6, -8, -12, -15, -18, -23, -30)
BACKGROUND_GAINS = (-3, -6, -8, -10, -12, -14, -16, -18, -20, -22, -24, -26)
DUCKING_FADES_MS = (125, 250, 375, 500, 750, 1000, 1500, 2000)
LOUDNESS_METHODS: tuple[tuple[str, str], ...] = (
    ("program", "Program loudness"),
    ("dialog", "Dialogue loudness"),
    ("rms", "RMS"),
)
LOUDNESS_TARGET_VALUES = (-13, -14, -15, -16, -18, -19, -20, -23, -24, -26, -27, -31)
MAX_PEAKS = (99.0, 0.0, -0.5, -1.0, -1.5, -2.0, -3.0, -4.0, -5.0, -6.0, -9.0)  # 99 = automatic

#: Every field name this module can emit, and where it was read.
FIELD_STATUS: dict[str, str] = {
    "type": "multitrack page",
    "id": "multitrack page",
    "offset": "multitrack page only; not in algorithms.json (entry level)",
    "keep_offset": "multitrack page only; not in algorithms.json (entry level)",
    "algorithms": "multitrack page",
    "backforeground": "algorithms.json + multitrack page",
    "gain": "algorithms.json + multitrack page",
    "backgroundgain": "algorithms.json + multitrack page",
    "ducking_fadetime": "algorithms.json + multitrack page",
    "compressor": "algorithms.json + multitrack page",
    "levelerstrength": "algorithms.json + multitrack page",
    "msclassifier": "algorithms.json + multitrack page",
    "pan": "algorithms.json + multitrack page",
    "filtering": "algorithms.json + multitrack page",
    "filtermethod": "algorithms.json + multitrack page",
    "denoise": "algorithms.json + multitrack page",
    "denoisemethod": "algorithms.json + multitrack page",
    "denoiseamount": "algorithms.json + multitrack page",
    "debreathamount": "algorithms.json + multitrack page",
    "dehum": "algorithms.json + multitrack page",
    "dehumamount": "algorithms.json + multitrack page",
    "loop_trim": "multitrack page only; not in algorithms.json",
    "leveler": "algorithms.json + multitrack page",
    "normloudness": "algorithms.json",
    "loudnesstarget": "algorithms.json + multitrack page",
    "maxpeak": "algorithms.json + multitrack page",
    "loudnessmethod": "algorithms.json + multitrack page",
    "dualmono": "algorithms.json + multitrack page",
    "sync_tracks": "algorithms.json + multitrack page",
    # Sent as an output file, not an algorithm (#2200 PR 4).
    "output_files[format=tracks]": "UNVERIFIED: multitrack page only, via a summarising reader",
    "output_files[ending=flac.zip|wav.zip]": "UNVERIFIED: multitrack page only; no live zip seen",
    # Presets and audition (#2200 PR 5); see also PRESET_FIELD_STATUS and FIELD_NAMES_STATUS.
    "POST presets.json (create a preset)": "UNVERIFIED: no live account; body shape is a guess",
    "GET preset/{uuid}.json (read a preset)": "UNVERIFIED: shape of the answer not seen live",
    "POST preset/{uuid}.json (update a preset)": "UNVERIFIED: Auphonic may want PATCH instead",
    "output_files[format=wav] (an audition's one result)": (
        "UNVERIFIED: wav is a documented format; an audition's use of it is untried"
    ),
    "a field absent from a production body means use the preset's": (
        "UNVERIFIED: read from the API pages, never seen on a live account"
    ),
}
#: Fields only ever READ from a finished production (#2200 PR 4). Every name here
#: is UNVERIFIED: read from the multitrack page through a summarising reader on
#: 2026-12-21 and never from a live production, so the parser in
#: :mod:`quill.core.publish.auphonic_sync` accepts several spellings and ignores
#: what it does not know. The live multitrack run (#2200) must confirm each one.
READ_FIELD_STATUS: dict[str, str] = {
    "statistics": "UNVERIFIED: production detail; shape of the block not seen live",
    "statistics.tracks[]": "UNVERIFIED: one entry per track; its id key is guessed (id/name)",
    "statistics.tracks[].sync_tracks": "UNVERIFIED: reference, synced, not_synced, too_short",
    "statistics.tracks[].offset": "UNVERIFIED: the shift in seconds; name and sign are guesses",
    "sync_tracks_suggestion": "UNVERIFIED: a warning or statistics key; location is a guess",
    "warnings": "UNVERIFIED: a list on the production, or the single warning_message string",
    "multitrack tracks under about 70 seconds": "UNVERIFIED: 'too_short' limit, about 70 s",
}

_BACKGROUND_ROLES = frozenset({"background", "ducking"})
#: The roles a ducking track can be lowered under: speech Auphonic recognises.
FOREGROUND_ROLES = frozenset({"auto", "foreground"})
DUCKING_NEEDS_FOREGROUND = (
    "A ducking track is lowered while another track speaks, so the mix needs "
    "at least one foreground track."
)
_RESERVED_IDS = frozenset({"input_file", options.COVER_FIELD})


def _words(table: tuple[tuple[str, str], ...], value: object) -> str:
    return next((label for key, label in table if key == value), str(value))


def _pan_words(value: str) -> str:
    if value == "C":
        return "centre"
    return f"{'left' if value[0] == 'L' else 'right'} {int(value[1:])} percent"


@dataclass(frozen=True, slots=True)
class TrackSettings:
    """One track's mix and processing. ``None`` is "not chosen" and is never sent."""

    role: str | None = None
    gain: int | None = None  # dB
    background_gain: int | None = None  # dB, background and ducking roles only
    ducking_fade_ms: int | None = None  # ducking role only
    compressor: str | None = None
    leveler_strength: int | None = None  # percent
    classifier: str | None = None
    pan: str | None = None
    filtering: bool | None = None
    filter_method: str | None = None
    denoise: bool | None = None
    denoise_method: str | None = None
    denoise_amount: int | None = None
    breath_amount: int | None = None
    hum_frequency: int | None = None
    hum_amount: int | None = None
    loop_trim: bool | None = None
    offset_seconds: float | None = None
    keep_offset: bool | None = None

    def problems(self, *, sync_tracks: bool = False) -> list[str]:
        """Why these settings cannot all be sent, one sentence each."""
        found: list[str] = []

        def pick(label: str, value: object, allowed: object) -> None:
            if value is not None and value not in allowed:  # type: ignore[operator]
                found.append(f"{label}: {value!r} is not one of Auphonic's choices.")

        pick("Role", self.role, [k for k, _l in ROLES])
        pick("Track gain", self.gain, GAINS)
        pick("Background gain", self.background_gain, BACKGROUND_GAINS)
        pick("Ducking fade time", self.ducking_fade_ms, DUCKING_FADES_MS)
        pick("Compression", self.compressor, [k for k, _l in COMPRESSORS])
        pick("Leveler strength", self.leveler_strength, LEVELER_STRENGTHS)
        pick("Speech or music", self.classifier, [k for k, _l in CLASSIFIERS])
        pick("Pan", self.pan, PANS)
        pick("Voice filtering method", self.filter_method, [k for k, _l in FILTER_METHODS])
        pick("Denoising method", self.denoise_method, DENOISE_METHODS)
        pick("Noise reduction amount", self.denoise_amount, DENOISE_AMOUNTS)
        pick("Breath reduction amount", self.breath_amount, BREATH_AMOUNTS)
        pick("Hum frequency", self.hum_frequency, HUM_FREQUENCIES)
        pick("Hum reduction amount", self.hum_amount, HUM_AMOUNTS)
        if self.offset_seconds is not None and (
            not math.isfinite(self.offset_seconds) or self.offset_seconds < 0
        ):
            found.append("Start offset: it must be zero or a positive number of seconds.")
        role = self.role or "auto"
        if self.background_gain is not None and role not in _BACKGROUND_ROLES:
            found.append("Background gain only applies to a background or ducking track.")
        if self.ducking_fade_ms is not None and role != "ducking":
            found.append("Ducking fade time only applies to a ducking track.")
        if self.filter_method is not None and self.filtering is False:
            found.append("A voice filtering method needs voice filtering turned on.")
        denoise_fields = (
            self.denoise_method,
            self.denoise_amount,
            self.breath_amount,
            self.hum_frequency,
            self.hum_amount,
        )
        if self.denoise is not True and any(v is not None for v in denoise_fields):
            found.append("Noise, breath and hum settings need denoising turned on for the track.")
        if self.breath_amount is not None and self.denoise_method not in options.BREATH_METHODS:
            found.append(
                "Breath reduction works with the changing-noise or keep-only-the-speech method."
            )
        if self.keep_offset and not sync_tracks:
            found.append("Keep start offset only takes effect when Auphonic aligns the tracks.")
        return found

    def algorithms(self) -> dict[str, object]:
        """The chosen settings as Auphonic's per-track ``algorithms`` block."""
        pairs: tuple[tuple[str, object], ...] = (
            ("backforeground", self.role),
            ("gain", self.gain),
            ("backgroundgain", self.background_gain),
            ("ducking_fadetime", self.ducking_fade_ms),
            ("compressor", self.compressor),
            ("levelerstrength", self.leveler_strength),
            ("msclassifier", self.classifier),
            ("pan", self.pan),
            ("filtering", self.filtering),
            ("filtermethod", self.filter_method),
            ("denoise", self.denoise),
            ("denoisemethod", self.denoise_method),
            ("denoiseamount", self.denoise_amount),
            ("debreathamount", self.breath_amount),
            ("dehum", self.hum_frequency),
            ("dehumamount", self.hum_amount),
            ("loop_trim", self.loop_trim),
        )
        return {name: value for name, value in pairs if value is not None}

    def describe(self) -> str:
        """The chosen settings in one plain sentence; ``"preset or default settings"`` if none."""
        parts: list[str] = []
        if self.role:
            parts.append(_words(ROLES, self.role).split(":")[0].lower() + " role")
        if self.gain is not None:
            parts.append(f"gain {self.gain:+d} decibels")
        if self.background_gain is not None:
            parts.append(f"background gain {self.background_gain} decibels")
        if self.ducking_fade_ms is not None:
            parts.append(f"ducking fade {self.ducking_fade_ms} milliseconds")
        if self.compressor:
            parts.append(f"compression {_words(COMPRESSORS, self.compressor).lower()}")
        if self.leveler_strength is not None:
            parts.append(f"leveler {self.leveler_strength} percent")
        if self.classifier:
            parts.append(
                "treated as " + self.classifier if self.classifier != "on" else "auto-detect"
            )
        if self.pan:
            parts.append("pan " + _pan_words(self.pan))
        if self.filtering is not None:
            method = f", {_words(FILTER_METHODS, self.filter_method).lower()}"
            parts.append(
                "voice filtering "
                + ("on" + (method if self.filter_method else "") if self.filtering else "off")
            )
        elif self.filter_method:
            parts.append(f"voice filtering by {_words(FILTER_METHODS, self.filter_method).lower()}")
        if self.denoise is not None:
            if not self.denoise:
                parts.append("denoising off")
            else:
                detail = [self.denoise_method] if self.denoise_method else []
                if self.denoise_amount is not None:
                    detail.append(
                        "automatic strength"
                        if self.denoise_amount == 0
                        else f"{self.denoise_amount} decibels"
                    )
                parts.append("denoising " + (", ".join(detail) if detail else "on"))
        if self.breath_amount is not None:
            parts.append(f"breath reduction {self.breath_amount} decibels")
        if self.hum_frequency is not None:
            parts.append(
                "hum " + ("automatic" if self.hum_frequency == 0 else f"{self.hum_frequency} hertz")
            )
        if self.loop_trim:
            parts.append("loop and trim to the mix length")
        if self.offset_seconds:
            parts.append(f"starts {self.offset_seconds:g} seconds in")
        return ", ".join(parts) if parts else "preset or default settings"


@dataclass(frozen=True, slots=True)
class MasterSettings:
    """The final mix's settings. ``None`` is "not chosen"."""

    leveler: bool | None = None
    normalize: bool | None = None
    loudness_target: int | None = None  # LUFS
    loudness_method: str | None = None
    max_peak: float | None = None  # dBTP
    dual_mono: bool | None = None
    sync_tracks: bool | None = None  # ask Auphonic to align the tracks

    def problems(self) -> list[str]:
        found: list[str] = []
        if self.loudness_target is not None and self.loudness_target not in LOUDNESS_TARGET_VALUES:
            found.append(
                f"Loudness target: {self.loudness_target!r} is not one of Auphonic's choices."
            )
        if self.loudness_method is not None and self.loudness_method not in {
            k for k, _l in LOUDNESS_METHODS
        }:
            found.append(
                f"Loudness measurement: {self.loudness_method!r} is not one of Auphonic's choices."
            )
        if self.max_peak is not None and self.max_peak not in MAX_PEAKS:
            found.append(f"Peak limit: {self.max_peak!r} is not one of Auphonic's choices.")
        if self.normalize is False and any(
            v is not None
            for v in (self.loudness_target, self.loudness_method, self.max_peak, self.dual_mono)
        ):
            found.append("Loudness choices need loudness normalization turned on.")
        return found

    def algorithms(self) -> dict[str, object]:
        pairs: tuple[tuple[str, object], ...] = (
            ("leveler", self.leveler),
            ("normloudness", self.normalize),
            ("loudnesstarget", self.loudness_target),
            ("loudnessmethod", self.loudness_method),
            ("maxpeak", self.max_peak),
            ("dualmono", self.dual_mono),
            ("sync_tracks", self.sync_tracks),
        )
        return {name: value for name, value in pairs if value is not None}

    def describe(self) -> str:
        parts: list[str] = []
        if self.leveler is not None:
            parts.append("even levels" if self.leveler else "levels left as they are")
        if self.normalize is False:
            parts.append("no loudness normalization")
        if self.loudness_target is not None:
            method = (
                f" ({_words(LOUDNESS_METHODS, self.loudness_method).lower()})"
                if self.loudness_method
                else ""
            )
            parts.append(f"loudness {self.loudness_target} LUFS{method}")
        elif self.loudness_method:
            parts.append(
                f"loudness measured as {_words(LOUDNESS_METHODS, self.loudness_method).lower()}"
            )
        if self.max_peak is not None:
            parts.append(
                "peaks chosen automatically"
                if self.max_peak == 99.0
                else f"peaks no higher than {self.max_peak:g} dBTP"
            )
        if self.dual_mono:
            parts.append("mono tracks treated as dual mono")
        if self.sync_tracks is not None:
            parts.append(
                "Auphonic aligns the tracks"
                if self.sync_tracks
                else "tracks already start together"
            )
        return ", ".join(parts) if parts else "preset or default settings"


@dataclass(frozen=True, slots=True)
class TrackPlan:
    """One track: the id its file is uploaded under, and its settings."""

    track_id: str
    settings: TrackSettings = field(default_factory=TrackSettings)


@dataclass(frozen=True, slots=True)
class MultitrackPlan:
    """Ordered tracks with their own settings, and the final mix's."""

    tracks: tuple[TrackPlan, ...]
    master: MasterSettings = field(default_factory=MasterSettings)

    @property
    def ids(self) -> list[str]:
        return [t.track_id for t in self.tracks]

    def problems(self) -> list[str]:
        """Every reason the plan cannot be sent, in track order; ``[]`` when it can."""
        found: list[str] = []
        if len(self.tracks) < MIN_TRACKS:
            found.append(f"A multitrack production needs at least {MIN_TRACKS} tracks.")
        seen: set[str] = set()
        for number, track in enumerate(self.tracks, 1):
            name = track.track_id
            label = f"Track {number} ({name or 'no name'})"
            if not name.strip() or re.search(r'[\r\n"\\]', name):
                found.append(f"{label}: the track name is empty or has quotes or line breaks.")
            elif name.lower() in _RESERVED_IDS:
                found.append(f"{label}: that name is reserved for another upload.")
            if name in seen:
                found.append(f"{label}: another track already has this name.")
            seen.add(name)
            sync = bool(self.master.sync_tracks)
            found += [f"{label}: {p}" for p in track.settings.problems(sync_tracks=sync)]
        # #4019: a ducking track with nothing to duck under is refused before
        # upload, not sent for Auphonic to honour silently or not at all.
        roles = [t.settings.role or "auto" for t in self.tracks]
        if "ducking" in roles and not any(r in FOREGROUND_ROLES for r in roles):
            found.append(DUCKING_NEEDS_FOREGROUND)
        found += [f"Final mix: {p}" for p in self.master.problems()]
        return found

    def _require_valid(self) -> None:
        found = self.problems()
        if found:
            raise AuphonicTrackSettingsError(" ".join(found))

    def entries(self) -> list[dict[str, object]]:
        """The ``multi_input_files`` list, in track order; raises while :meth:`problems` has any."""
        self._require_valid()
        out: list[dict[str, object]] = []
        for track in self.tracks:
            entry: dict[str, object] = {"type": "multitrack", "id": track.track_id}
            settings = track.settings
            if settings.offset_seconds:
                entry["offset"] = settings.offset_seconds
            if settings.keep_offset is not None:
                entry["keep_offset"] = settings.keep_offset
            algorithms = settings.algorithms()
            if algorithms:
                entry["algorithms"] = algorithms
            out.append(entry)
        return out

    def master_algorithms(self) -> dict[str, object]:
        """The production-level ``algorithms`` block (may be empty)."""
        self._require_valid()
        return self.master.algorithms()

    def describe(self) -> list[str]:
        """Plain lines for the confirmation: every track, in order, with what it will get."""
        lines = [
            f"  Track {n}: {t.track_id}: {t.settings.describe()}."
            for n, t in enumerate(self.tracks, 1)
        ]
        lines.append(f"Final mix: {self.master.describe()}.")
        return lines
