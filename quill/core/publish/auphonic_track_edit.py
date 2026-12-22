"""The multitrack editor's model: what its window edits, without wx (#2200).

The Converter's Auphonic track editor
(:mod:`quill.ui.converter_auphonic_tracks_dialog`) is a thin shell over this
module, so everything it decides is testable without a window:

* :class:`TrackEditor` holds the ordered files with their track names and
  per-track settings, and does the list work: move up and down (a whole
  selection at once), rename, remove, add files.
* :data:`FIELDS` is the table of per-track controls (role, gain, compression,
  leveler strength, denoising, pan, speech or music, start offset, and the two
  background-only choices). Each field says how to read its value from a
  :class:`~quill.core.publish.auphonic_tracks.TrackSettings` and how to put
  one back, so the window builds its controls from the table.
* :meth:`TrackEditor.apply_changes` is the **multi-edit rule**, taken from the
  tool this editor sets out to beat: the settings window opens showing the
  *first* selected track's values, and only the controls the person actually
  changed are applied to every selected track; a control left alone keeps each
  track's own value. Without the rule, editing three tracks at once would
  quietly flatten two of them to the first one's values.
* :meth:`TrackEditor.summary` is the plain-words mix summary read before an
  upload: what will be sent, per track and for the final mix, and what stops
  it from being sent yet.

``None`` always means "not chosen: leave it to the preset or to Auphonic's own
default" and is never sent, exactly as in the data model.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from quill.core.publish import auphonic_tracks as tracks_mod
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)

#: The choice every field offers first: nothing chosen, nothing sent.
NOT_CHOSEN = "Not chosen: keep the preset's or Auphonic's own"


@dataclass(frozen=True, slots=True)
class Field:
    """One per-track control: its words, its choices and how it reads and writes."""

    key: str
    label: str  # with its access key, for the window
    name: str  # the accessible name
    help: str
    #: ``(value, words)`` pairs after the leading "not chosen"; ``None`` is a free number.
    choices: tuple[tuple[object, str], ...] | None
    read: Callable[[TrackSettings], object]
    write: Callable[[TrackSettings, object], TrackSettings]


def _setter(attribute: str) -> Callable[[TrackSettings, object], TrackSettings]:
    def write(settings: TrackSettings, value: object) -> TrackSettings:
        changed: dict[str, Any] = {attribute: value}
        return replace(settings, **changed)

    return write


def _read_denoise(settings: TrackSettings) -> object:
    if settings.denoise is None:
        return None
    if not settings.denoise:
        return "off"
    return settings.denoise_method or "on"


def _write_denoise(settings: TrackSettings, value: object) -> TrackSettings:
    if value is None:
        return replace(settings, denoise=None, denoise_method=None, denoise_amount=None)
    if value == "off":
        return replace(settings, denoise=False, denoise_method=None, denoise_amount=None)
    method = None if value == "on" else str(value)
    return replace(settings, denoise=True, denoise_method=method)


def _gain_words(value: int) -> str:
    return "0 decibels (unchanged)" if value == 0 else f"{value:+d} decibels"


def _pan_label(value: str) -> str:
    return tracks_mod._pan_words(value).capitalize()


FIELDS: tuple[Field, ...] = (
    Field(
        "role",
        "&Role in the mix:",
        "Role in the mix",
        "What this track is for. Foreground is the main sound; background is softer "
        "support such as music; ducking background is lowered while another track is "
        "speaking; unchanged keeps the fades you prepared.",
        tuple(tracks_mod.ROLES),
        lambda s: s.role,
        _setter("role"),
    ),
    Field(
        "gain",
        "Track &gain:",
        "Track gain",
        "How much louder or quieter this track is before it is mixed, in decibels.",
        tuple((value, _gain_words(value)) for value in tracks_mod.GAINS),
        lambda s: s.gain,
        _setter("gain"),
    ),
    Field(
        "background_gain",
        "&Background gain:",
        "Background gain",
        "How far below the speech a background or ducking track sits, in decibels. "
        "It only applies to a track whose role is background or ducking background.",
        tuple((value, f"{value} decibels") for value in tracks_mod.BACKGROUND_GAINS),
        lambda s: s.background_gain,
        _setter("background_gain"),
    ),
    Field(
        "ducking_fade_ms",
        "&Ducking fade time:",
        "Ducking fade time",
        "How quickly a ducking background track dips and comes back, in "
        "milliseconds. It only applies to a track whose role is ducking background.",
        tuple((value, f"{value} milliseconds") for value in tracks_mod.DUCKING_FADES_MS),
        lambda s: s.ducking_fade_ms,
        _setter("ducking_fade_ms"),
    ),
    Field(
        "compressor",
        "&Compression:",
        "Compression",
        "How strongly this track's loud and quiet parts are brought together.",
        tuple(tracks_mod.COMPRESSORS),
        lambda s: s.compressor,
        _setter("compressor"),
    ),
    Field(
        "leveler_strength",
        "&Leveler strength:",
        "Leveler strength",
        "How much Auphonic evens out this track's volume over time, as a percentage.",
        tuple((value, f"{value} percent") for value in tracks_mod.LEVELER_STRENGTHS),
        lambda s: s.leveler_strength,
        _setter("leveler_strength"),
    ),
    Field(
        "denoise",
        "&Noise method:",
        "Denoising",
        "Whether and how Auphonic takes background noise out of this track.",
        (
            ("off", "Off"),
            ("on", "On, Auphonic chooses the method"),
            ("dynamic", "Dynamic: for noise that changes"),
            ("static", "Static: for steady noise"),
            ("speech_isolation", "Speech isolation: keep only the speech"),
            ("classic", "Classic"),
        ),
        _read_denoise,
        _write_denoise,
    ),
    Field(
        "filtering",
        "Voice &filtering:",
        "Voice filtering",
        "Enable or disable voice filtering on this track. To turn it off, also leave the "
        "filtering method unchosen.",
        ((True, "On"), (False, "Off")),
        lambda s: s.filtering,
        _setter("filtering"),
    ),
    Field(
        "filter_method",
        "Filtering &method:",
        "Filtering method",
        "Choose high-pass filtering or Voice AutoEQ. Studio Voice beta can be configured "
        "separately in Presets and Audition, which explains its cost and asks first.",
        tuple((key, label) for key, label in tracks_mod.FILTER_METHODS if key != "studiovoice"),
        lambda s: s.filter_method,
        _setter("filter_method"),
    ),
    Field(
        "denoise_amount",
        "Noise reduction &amount:",
        "Noise reduction amount",
        "How many decibels of noise to reduce. Choose a noise method above to use this.",
        tuple((v, "Automatic" if v == 0 else f"{v} decibels") for v in tracks_mod.DENOISE_AMOUNTS),
        lambda s: s.denoise_amount,
        _setter("denoise_amount"),
    ),
    Field(
        "breath_amount",
        "Br&eath reduction:",
        "Breath reduction",
        "How many decibels to reduce breaths. Requires dynamic noise or speech isolation.",
        tuple((v, f"{v} decibels") for v in tracks_mod.BREATH_AMOUNTS),
        lambda s: s.breath_amount,
        _setter("breath_amount"),
    ),
    Field(
        "hum_frequency",
        "&Hum frequency:",
        "Hum frequency",
        "Automatic detection, 50 Hz or 60 Hz. Requires denoising to be enabled.",
        tuple((v, "Automatic" if v == 0 else f"{v} hertz") for v in tracks_mod.HUM_FREQUENCIES),
        lambda s: s.hum_frequency,
        _setter("hum_frequency"),
    ),
    Field(
        "hum_amount",
        "Hum reduction amo&unt:",
        "Hum reduction amount",
        "How many decibels of hum to reduce. Requires denoising to be enabled.",
        tuple((v, "Automatic" if v == 0 else f"{v} decibels") for v in tracks_mod.HUM_AMOUNTS),
        lambda s: s.hum_amount,
        _setter("hum_amount"),
    ),
    Field(
        "loop_trim",
        "Loop and &trim:",
        "Loop and trim",
        "Allow Auphonic to loop or trim this track as needed to fit the mix. "
        "Leave Not chosen to retain the preset's behavior.",
        ((True, "On"), (False, "Off")),
        lambda s: s.loop_trim,
        _setter("loop_trim"),
    ),
    Field(
        "keep_offset",
        "&Keep start offset when syncing:",
        "Keep start offset when syncing",
        "Keep this offset when Sync Tracks is chosen in Final Mix Settings.",
        ((True, "Yes"), (False, "No")),
        lambda s: s.keep_offset,
        _setter("keep_offset"),
    ),
    Field(
        "classifier",
        "&Speech or music:",
        "Speech or music",
        "Tells Auphonic what this track holds, or lets it decide on its own.",
        tuple(tracks_mod.CLASSIFIERS),
        lambda s: s.classifier,
        _setter("classifier"),
    ),
    Field(
        "pan",
        "&Pan:",
        "Pan",
        "Where this track sits between the left and right speakers.",
        tuple((value, _pan_label(value)) for value in tracks_mod.PANS),
        lambda s: s.pan,
        _setter("pan"),
    ),
    Field(
        "offset",
        "Start &offset in seconds:",
        "Start offset in seconds",
        "How many seconds into the mix this track starts. Leave it empty when the "
        "track already starts with the others.",
        None,
        lambda s: s.offset_seconds,
        _setter("offset_seconds"),
    ),
)
FIELDS_BY_KEY = {item.key: item for item in FIELDS}


def parse_offset(text: str) -> float | None:
    """Seconds from *text*; ``None`` when empty. ``ValueError`` in words when it is not a time."""
    cleaned = text.strip().replace(",", ".")
    if not cleaned:
        return None
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError("Type the start offset as a number of seconds, such as 12.5.") from None
    if not math.isfinite(value) or value < 0:
        raise ValueError("The start offset must be zero or a positive number of seconds.")
    return value


@dataclass(slots=True)
class TrackEditor:
    """The files in track order, with each one's track name and settings."""

    paths: list[Path] = field(default_factory=list)
    plans: list[TrackPlan] = field(default_factory=list)
    master: MasterSettings = field(default_factory=MasterSettings)

    # -- building --------------------------------------------------------------------

    @classmethod
    def from_files(
        cls,
        paths: Sequence[Path],
        *,
        plan: MultitrackPlan | None = None,
        plan_paths: Sequence[Path] = (),
    ) -> TrackEditor:
        """An editor over *paths*; a saved *plan* for the same files is picked up again."""
        from quill.core.publish.auphonic_plan import track_ids

        if plan is not None and list(plan_paths) == list(paths) and len(plan.tracks) == len(paths):
            return cls(list(paths), list(plan.tracks), plan.master)
        return cls(
            list(paths), [TrackPlan(name) for name in track_ids(list(paths))], MasterSettings()
        )

    def plan(self) -> MultitrackPlan:
        return MultitrackPlan(tuple(self.plans), self.master)

    def __len__(self) -> int:
        return len(self.paths)

    # -- the list --------------------------------------------------------------------

    def labels(self) -> list[str]:
        """One line per track: its number, name and what it will get."""
        return [
            f"{number}. {plan.track_id}: {plan.settings.describe()}"
            for number, plan in enumerate(self.plans, 1)
        ]

    def move(self, indexes: Sequence[int], delta: int) -> list[int]:
        """Move the selected tracks one place up (``-1``) or down (``1``), keeping their order.

        Returns the selection afterwards. A selection already against the edge
        does not move at all (the tracks around it do not shuffle).
        """
        chosen = sorted({i for i in indexes if 0 <= i < len(self.paths)})
        if not chosen or delta not in (-1, 1):
            return chosen
        if (delta < 0 and chosen[0] == 0) or (delta > 0 and chosen[-1] == len(self.paths) - 1):
            return chosen
        order = chosen if delta < 0 else list(reversed(chosen))
        for index in order:
            other = index + delta
            self.paths[index], self.paths[other] = self.paths[other], self.paths[index]
            self.plans[index], self.plans[other] = self.plans[other], self.plans[index]
        return [i + delta for i in chosen]

    def rename(self, index: int, name: str) -> str:
        """Give track *index* a new name; ``""`` when done, else why not, in words."""
        cleaned = " ".join(name.replace('"', " ").replace("\\", " ").split())
        if not cleaned:
            return "A track needs a name."
        if cleaned.lower() in tracks_mod._RESERVED_IDS:
            return f"{cleaned} is reserved for another upload; choose a different name."
        for other, plan in enumerate(self.plans):
            if other != index and plan.track_id == cleaned:
                return f"Another track is already called {cleaned}."
        self.plans[index] = replace(self.plans[index], track_id=cleaned)
        return ""

    def remove(self, indexes: Sequence[int]) -> list[str]:
        """Take the selected tracks out of the mix (the files themselves are not touched)."""
        gone = sorted({i for i in indexes if 0 <= i < len(self.paths)}, reverse=True)
        names = [self.plans[i].track_id for i in reversed(gone)]
        for index in gone:
            del self.paths[index]
            del self.plans[index]
        return names

    def add(self, paths: Sequence[Path]) -> list[str]:
        """Add files as new last tracks, named after the file and made unique."""
        from quill.core.publish.auphonic_plan import track_ids

        added: list[str] = []
        for path in paths:
            if path in self.paths:
                continue
            taken = {plan.track_id for plan in self.plans}
            base = track_ids([path])[0]
            name, number = base, 2
            while name in taken:
                name, number = f"{base} ({number})", number + 1
            self.paths.append(path)
            self.plans.append(TrackPlan(name))
            added.append(name)
        return added

    # -- the settings ----------------------------------------------------------------

    def shown_values(self, indexes: Sequence[int]) -> dict[str, object]:
        """What the settings window shows: the **first** selected track's values."""
        if not indexes:
            return {}
        settings = self.plans[indexes[0]].settings
        return {item.key: item.read(settings) for item in FIELDS}

    def apply_changes(self, indexes: Sequence[int], changes: dict[str, object]) -> int:
        """Apply only the controls the person changed to every selected track.

        *changes* maps a field key to its new value (``None`` clears it).
        Controls not in it leave each track's own value alone. Returns how many
        tracks were edited.
        """
        count = 0
        for index in sorted({i for i in indexes if 0 <= i < len(self.plans)}):
            settings = self.plans[index].settings
            for key, value in changes.items():
                settings = FIELDS_BY_KEY[key].write(settings, value)
            self.plans[index] = replace(self.plans[index], settings=settings)
            count += 1
        return count

    # -- the summary -----------------------------------------------------------------

    def problems(self) -> list[str]:
        return self.plan().problems()

    def summary(self) -> str:
        """The mix in plain words, for a read-only text a screen reader can walk."""
        count = len(self.paths)
        if not count:
            return "No tracks yet. Add the sound files that make up the mix."
        lines = [
            f"{count} track{'s' if count != 1 else ''} will be sent to Auphonic, in this order, "
            "and mixed into one result:"
        ]
        for number, (path, plan) in enumerate(zip(self.paths, self.plans, strict=True), 1):
            called = "" if plan.track_id == path.stem else f", called {plan.track_id}"
            lines.append(f"Track {number}: file {path.name}{called}: {plan.settings.describe()}.")
        lines.append(f"Final mix: {self.master.describe()}.")
        if self.master.sync_tracks is None:
            lines.append(
                "Timing: the tracks must already start together; Auphonic is not asked to line "
                "them up. Choose Final Mix Settings to change that."
            )
        problems = self.problems()
        if problems:
            lines.append("")
            lines.append("Not ready to send yet:")
            lines += [f"  {text}" for text in problems]
        return "\n".join(lines)
