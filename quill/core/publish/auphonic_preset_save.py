"""Save as Preset: what would be written to the account, and the consent text (#2200 PR 5).

The one place Quill writes to a person's Auphonic account beyond a production
they asked for. It is **local-first and consent-first** (Jeff, 2026-12-21):

* it creates a new preset or updates the one chosen, and nothing else -- there
  is no delete anywhere in Quill (see :mod:`quill.core.publish.auphonic_presets`);
* it happens only from the explicit Save as Preset button, behind a consent
  screen whose default is No, inside the Auphonic (beta) switch that is off by
  default;
* the text shown says exactly what is stored (settings only) and what is not
  (audio, tags, cover art, chapters, and for a multitrack preset, start offsets
  and the Sync Tracks choice).

Pure and wx-free: it builds the request and the words; the caller sends it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic_preset_model as model
from quill.core.publish import auphonic_presets
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    AuphonicChoices,
    production_body,
    track_ids,
)
from quill.core.publish.auphonic_tracks import MultitrackPlan, TrackPlan

CREATE = "create"
UPDATE = "update"


class AuphonicPresetSaveError(CodedError):
    """A preset could not be saved as asked; the message says why."""

    code = "QUILL-PUBLISH-AUPHONIC-PRESETSAVE"


@dataclass(frozen=True, slots=True)
class SaveRequest:
    """What a Save as Preset press would send."""

    kind: str  # CREATE or UPDATE
    name: str
    uuid: str  # the preset updated; "" for a new one
    body: dict[str, object]
    #: Plain lines saying what the preset will hold.
    holds: tuple[str, ...]


def _plan_for(choices: AuphonicChoices, files: Sequence[Path]) -> MultitrackPlan:
    if choices.tracks is not None:
        return choices.tracks
    source = list(choices.track_files) or list(files)
    return MultitrackPlan(tuple(TrackPlan(name) for name in track_ids(source)))


def plan_save(
    choices: AuphonicChoices,
    files: Sequence[Path],
    *,
    name: str,
    update_uuid: str = "",
    detail: dict[str, object] | None = None,
) -> SaveRequest:
    """The request for saving the current choices as a preset.

    *update_uuid* names the preset to update (otherwise a new one is created);
    *detail* is that preset as read from Auphonic, needed for an update of a
    multitrack preset (so its tracks can be kept) and used as the base of a
    single-track one (so its other settings are kept). Raises
    :class:`AuphonicPresetSaveError` with a sentence when it cannot be built.
    """
    name = name.strip()
    if not name:
        raise AuphonicPresetSaveError("Give the preset a name.")
    kind = UPDATE if update_uuid else CREATE
    if choices.mode == MULTITRACK:
        plan = _plan_for(choices, files)
        if kind == UPDATE:
            saved = model.from_detail(update_uuid, detail)
            if saved is None:
                raise AuphonicPresetSaveError(
                    "The preset chosen is not a multitrack preset, so it cannot be updated "
                    "from a multitrack production. Save a new preset instead."
                )
            preset = model.update_mix(saved, plan, choices.output_format)
            # An update never renames: the name shown is the preset's own.
            name = saved.name or name
        else:
            preset = model.from_plan(name, plan, choices.output_format)
        try:
            body = model.to_body(preset)
        except model.AuphonicPresetError as error:
            raise AuphonicPresetSaveError(str(error)) from error
        holds = tuple(line.strip() for line in preset.describe())
        if kind == UPDATE:
            holds = (
                "Only the final mix and the output format change. The preset keeps its saved "
                f"tracks ({', '.join(preset.names)}) and their settings exactly as they are.",
                *holds[-2:],
            )
        return SaveRequest(kind, name, update_uuid, body, holds)
    produced = production_body(choices, title="preset")
    algorithms = produced.get("algorithms")
    chosen = dict(algorithms) if isinstance(algorithms, dict) else {}
    base = auphonic_presets.preset_algorithms(detail) if detail and kind == UPDATE else None
    if kind == CREATE and not chosen and not choices.output_format:
        raise AuphonicPresetSaveError(
            "There is nothing to save: no processing or output choices have been made. "
            "Choose some settings first."
        )
    body = auphonic_presets.single_body(name, chosen, choices.output_format, base=base)
    saved_algorithms = body.get("algorithms")
    holds = tuple(
        f"{key}: {value}"
        for key, value in sorted(
            saved_algorithms.items() if isinstance(saved_algorithms, dict) else []
        )
    )
    if choices.output_format:
        holds += (f"output format: {choices.output_format}",)
    return SaveRequest(kind, name, update_uuid, body, holds or ("no settings",))


def consent_text(request: SaveRequest, *, account: str = "", multitrack: bool = False) -> str:
    """The consent screen for a save; show it with No as the default."""
    verb = (
        f"update your preset {request.name!r}, replacing the settings it holds now"
        if request.kind == UPDATE
        else f"create a new preset called {request.name!r}"
    )
    lines = [
        "This writes to your Auphonic account"
        + (f" ({account})" if account else "")
        + f": Quill will {verb}.",
        "",
        "A preset holds settings only. No audio, tags, cover art or chapter marks are "
        "stored in it.",
    ]
    if multitrack:
        lines.append(
            "It remembers each track by name, not by file, and a track's start offset and "
            "the Sync Tracks choice are not saved, because they belong to these recordings."
        )
    lines += ["", "It will hold:", *[f"  {line}" for line in request.holds], ""]
    lines += [
        "Saving a preset uses no credit. Quill never deletes a preset or a production from "
        "your account; to remove one, use auphonic.com.",
        "Nothing is saved until you choose Save to Account.",
    ]
    return "\n".join(lines)
