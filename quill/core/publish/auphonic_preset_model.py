"""Multitrack presets for Auphonic: tracks by name, never by file (#2200 PR 5).

Pure and wx-free: no network, no files. A :class:`MultitrackPreset` is what
Auphonic's *preset* for a multitrack production holds: a list of track **names**
each with its settings, the final mix's settings, and an output format. It holds
no audio and no path -- Auphonic's own preset cannot -- so using a preset on a
new set of recordings is a matter of matching names.

Three rules, each from the Accessible Auphonic comparison (#2200):

* **Tracks are matched by name only.** :func:`match_tracks` says which of the
  tracks about to be sent have saved settings, which have none (a renamed file
  is the usual reason) and which saved names no track carries. It is shown
  *before* anything is applied, never discovered afterwards.
* **Nothing is applied silently.** :func:`apply_preset` gives matched tracks
  their saved settings, leaves an unmatched track exactly as it was, and takes
  the final mix from the preset; the caller shows the preview first.
* **Updating a preset keeps its tracks.** :func:`update_mix` replaces the final
  mix and the output format and nothing else: the saved track names and their
  settings are untouched, so a new preset is how a person changes those.

Not saved, on purpose: a track's start offset and Keep Start Offset, and the
final mix's Sync Tracks choice. They describe *these recordings* (how they line
up), not a way of working, so a preset carrying them would mislead the next
production. The words say so.

UNVERIFIED against a live account (no account was used): that a preset body
takes ``is_multitrack``, ``multi_input_files`` (``type``, ``id``, ``algorithms``)
and ``algorithms`` as the multitrack page describes, that a multitrack preset's
tracks come back under ``multi_input_files`` on a GET, and that
``is_multitrack`` is present on it; see :data:`PRESET_FIELD_STATUS`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic_options as options
from quill.core.publish import auphonic_tracks as tracks_mod
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)

#: Where each preset field name was read (nothing here is from a live account).
PRESET_FIELD_STATUS: dict[str, str] = {
    "preset_name": "UNVERIFIED: presets.json page, via a summarising reader",
    "is_multitrack": "UNVERIFIED: multitrack page; its presence on a GET is a guess",
    "multi_input_files": "UNVERIFIED: multitrack page (type, id, algorithms; no files)",
    "algorithms": "algorithms.json + multitrack page",
    "output_files": "details page",
    "update by POST to preset/{uuid}.json": "UNVERIFIED: PATCH may be what Auphonic wants",
    "the preset list does not say which are multitrack": "UNVERIFIED: so a preset is read first",
}


class AuphonicPresetError(CodedError):
    """A preset could not be built or read."""

    code = "QUILL-PUBLISH-AUPHONIC-PRESET"


#: algorithm name -> TrackSettings field, for reading a saved preset back.
_TRACK_KEYS: dict[str, str] = {
    "backforeground": "role",
    "gain": "gain",
    "backgroundgain": "background_gain",
    "ducking_fadetime": "ducking_fade_ms",
    "compressor": "compressor",
    "levelerstrength": "leveler_strength",
    "msclassifier": "classifier",
    "pan": "pan",
    "filtering": "filtering",
    "filtermethod": "filter_method",
    "denoise": "denoise",
    "denoisemethod": "denoise_method",
    "denoiseamount": "denoise_amount",
    "debreathamount": "breath_amount",
    "dehum": "hum_frequency",
    "dehumamount": "hum_amount",
    "loop_trim": "loop_trim",
}
_MASTER_KEYS: dict[str, str] = {
    "leveler": "leveler",
    "normloudness": "normalize",
    "loudnesstarget": "loudness_target",
    "loudnessmethod": "loudness_method",
    "maxpeak": "max_peak",
    "dualmono": "dual_mono",
}


@dataclass(frozen=True, slots=True)
class MultitrackPreset:
    """A saved multitrack preset: names and settings, never files."""

    name: str
    tracks: tuple[tuple[str, TrackSettings], ...]
    master: MasterSettings = field(default_factory=MasterSettings)
    #: One of ``OUTPUT_FORMATS`` or ``""`` for the preset's own outputs (kept as they are).
    output_format: str = ""
    uuid: str = ""
    #: Settings in the preset QUILL does not show or change (read back, never sent).
    ignored: tuple[str, ...] = ()

    @property
    def names(self) -> list[str]:
        return [name for name, _settings in self.tracks]

    def settings_for(self, name: str) -> TrackSettings | None:
        return next((s for n, s in self.tracks if n == name), None)

    def problems(self) -> list[str]:
        """Why this preset cannot be saved, one sentence each; ``[]`` when it can."""
        found: list[str] = []
        if not self.name.strip():
            found.append("Give the preset a name.")
        if len(self.tracks) < tracks_mod.MIN_TRACKS:
            found.append(
                f"A multitrack preset needs settings for at least {tracks_mod.MIN_TRACKS} tracks."
            )
        plan = MultitrackPlan(
            tuple(TrackPlan(name, _timing_free(settings)) for name, settings in self.tracks),
            replace(self.master, sync_tracks=None),
        )
        # The plan's own checks, minus the track count it repeats above.
        found += [p for p in plan.problems() if not p.startswith("A multitrack production needs")]
        return found

    def describe(self) -> list[str]:
        lines = [
            f"  Track {n}: {name}: {settings.describe()}."
            for n, (name, settings) in enumerate(self.tracks, 1)
        ]
        lines.append(f"Final mix: {self.master.describe()}.")
        if self.output_format:
            label = options.OUTPUT_FORMATS.get(self.output_format, self.output_format)
            lines.append(f"Results saved as {label}.")
        return lines


def _timing_free(settings: TrackSettings) -> TrackSettings:
    """*settings* without the start offset: how recordings line up is not a preset."""
    return replace(settings, offset_seconds=None, keep_offset=None)


def from_plan(
    name: str, plan: MultitrackPlan, output_format: str = "", uuid: str = ""
) -> MultitrackPreset:
    """The preset a plan would save: names and settings, without timing."""
    return MultitrackPreset(
        name=name.strip(),
        tracks=tuple((t.track_id, _timing_free(t.settings)) for t in plan.tracks),
        master=replace(plan.master, sync_tracks=None),
        output_format=output_format,
        uuid=uuid,
    )


# -- the request body ---------------------------------------------------------------------


def to_body(preset: MultitrackPreset) -> dict[str, object]:
    """The JSON body that creates or updates *preset* on the account.

    Refuses (:class:`AuphonicPresetError`) while :meth:`MultitrackPreset.problems`
    has anything to say, so nothing half-valid is ever sent.
    """
    if found := preset.problems():
        raise AuphonicPresetError(" ".join(found))
    entries: list[dict[str, object]] = []
    for name, settings in preset.tracks:
        entry: dict[str, object] = {"type": "multitrack", "id": name}
        algorithms = _timing_free(settings).algorithms()
        if algorithms:
            entry["algorithms"] = algorithms
        entries.append(entry)
    body: dict[str, object] = {
        "preset_name": preset.name.strip(),
        "is_multitrack": True,
        "multi_input_files": entries,
    }
    master = replace(preset.master, sync_tracks=None).algorithms()
    if master:
        body["algorithms"] = master
    if preset.output_format:
        body["output_files"] = options.outputs(preset.output_format, "", False)
    return body


# -- reading one back -----------------------------------------------------------------------


def _valid_track_settings(algorithms: dict[str, object]) -> tuple[TrackSettings, list[str]]:
    """``(settings, ignored)``: the values QUILL knows, and the names it set aside."""
    chosen: dict[str, object] = {}
    ignored: list[str] = []
    for key, value in algorithms.items():
        attr = _TRACK_KEYS.get(key)
        if attr is None:
            ignored.append(key)
            continue
        candidate = replace(TrackSettings(), **{attr: value})  # type: ignore[arg-type]
        # sync_tracks=True so the offset-only checks stay out of this one value's way.
        checked = [p for p in candidate.problems(sync_tracks=True) if "is not one of" in p]
        if checked:
            ignored.append(key)
        else:
            chosen[attr] = value
    return replace(TrackSettings(), **chosen), ignored  # type: ignore[arg-type]


def from_detail(uuid: str, data: object) -> MultitrackPreset | None:
    """A multitrack preset from a preset's GET answer, or ``None`` when it is not one.

    Read forgivingly: settings QUILL does not know or cannot send are not
    errors, they are listed in :attr:`MultitrackPreset.ignored`.
    """
    if not isinstance(data, dict):
        return None
    entries = data.get("multi_input_files")
    if not data.get("is_multitrack") and not entries:
        return None
    tracks: list[tuple[str, TrackSettings]] = []
    ignored: list[str] = []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"]:
            continue
        algorithms = entry.get("algorithms")
        settings, skipped = _valid_track_settings(
            algorithms if isinstance(algorithms, dict) else {}
        )
        tracks.append((str(entry["id"]), settings))
        ignored += skipped
    master_algorithms = data.get("algorithms")
    master_fields: dict[str, object] = {}
    if isinstance(master_algorithms, dict):
        for key, value in master_algorithms.items():
            attr = _MASTER_KEYS.get(key)
            if attr is None:
                ignored.append(key)
                continue
            if MasterSettings(**{attr: value}).problems():  # type: ignore[arg-type]
                ignored.append(key)
            else:
                master_fields[attr] = value
    output = ""
    files = data.get("output_files")
    if isinstance(files, list) and files and isinstance(files[0], dict):
        first = str(files[0].get("format", ""))
        output = first if first in options.OUTPUT_FORMATS else ""
    return MultitrackPreset(
        name=str(data.get("preset_name", "")),
        tracks=tuple(tracks),
        master=MasterSettings(**master_fields),  # type: ignore[arg-type]
        output_format=output,
        uuid=uuid,
        ignored=tuple(dict.fromkeys(ignored)),
    )


# -- matching tracks by name ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TrackMatch:
    """Which current tracks a preset knows by name."""

    matched: tuple[str, ...]
    #: Current tracks with no saved settings (often a renamed file).
    unmatched: tuple[str, ...]
    #: Saved names no current track carries.
    unused: tuple[str, ...]

    @property
    def complete(self) -> bool:
        return not self.unmatched and not self.unused


def match_tracks(preset: MultitrackPreset, names: Sequence[str]) -> TrackMatch:
    """Match *names* to the preset's saved names exactly (case and spacing count).

    A name appearing twice among *names* matches only once -- the second is
    unmatched -- so one saved track never configures two.
    """
    saved = preset.names
    matched: list[str] = []
    unmatched: list[str] = []
    for name in names:
        if name in saved and name not in matched:
            matched.append(name)
        else:
            unmatched.append(name)
    unused = [name for name in saved if name not in matched]
    return TrackMatch(tuple(matched), tuple(unmatched), tuple(unused))


def match_words(preset: MultitrackPreset, match: TrackMatch) -> list[str]:
    """The preview shown before a preset is applied, in plain sentences."""
    lines = [
        f"Preset {preset.name!r} knows tracks by name only, not by file.",
    ]
    if match.matched:
        lines.append("Saved settings will be used for: " + ", ".join(match.matched) + ".")
    for name in match.unmatched:
        lines.append(f"{name} has no saved settings in this preset, so it keeps what it has now.")
    if match.unused:
        lines.append(
            "The preset has settings for "
            + ", ".join(match.unused)
            + ", which no track here is called"
            + (
                "; a renamed track could be the reason."
                if match.unmatched
                else "; they will not be used."
            )
        )
    if not match.matched:
        lines.append("None of the tracks match, so only the final mix settings would change.")
    lines.append(
        "A track's start offset and the Sync Tracks choice are not part of a preset, and "
        "stay as they are."
    )
    if preset.ignored:
        lines.append(
            "The preset also holds settings Quill does not show and will not change: "
            + ", ".join(preset.ignored)
            + "."
        )
    return lines


def apply_preset(
    preset: MultitrackPreset, plan: MultitrackPlan | None, names: Sequence[str]
) -> MultitrackPlan:
    """*plan* (or one default track per name) with the preset applied; show the preview first.

    Matched tracks take the preset's settings, **keeping** their own start
    offset (the preset has none); unmatched tracks are left exactly as they are;
    the final mix comes from the preset, keeping the plan's Sync Tracks choice.
    The result is :meth:`~quill.core.publish.auphonic_tracks.MultitrackPlan.problems`-checked
    by the caller, as any plan is.
    """
    current = plan.tracks if plan is not None else tuple(TrackPlan(n) for n in names)
    match = match_tracks(preset, [t.track_id for t in current])
    out: list[TrackPlan] = []
    for track in current:
        saved = preset.settings_for(track.track_id) if track.track_id in match.matched else None
        if saved is None:
            out.append(track)
            continue
        out.append(
            TrackPlan(
                track.track_id,
                replace(
                    saved,
                    offset_seconds=track.settings.offset_seconds,
                    keep_offset=track.settings.keep_offset,
                ),
            )
        )
    sync = plan.master.sync_tracks if plan is not None else None
    return MultitrackPlan(tuple(out), replace(preset.master, sync_tracks=sync))


def update_mix(
    preset: MultitrackPreset, plan: MultitrackPlan, output_format: str
) -> MultitrackPreset:
    """*preset* with the plan's final mix and the output format; its tracks untouched."""
    return replace(
        preset,
        master=replace(plan.master, sync_tracks=None),
        output_format=output_format,
    )
