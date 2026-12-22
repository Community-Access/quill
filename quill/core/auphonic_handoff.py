"""Hand finished files to Quill Converter's queue, for Process with Auphonic.

QUILL Studio, Quill Radio and QUILL Cast each offer **Process with Auphonic in
Quill Converter** on a finished file (issues #2189 and #4014). The command
never contacts Auphonic and never uploads anything. It starts Quill Converter
with the files as its arguments, through the family's launcher
(:func:`quill.core.app_launcher.launch_app`): that is the path Explorer's
Convert with Quill already uses, so a Converter that is already running takes
the files into its one window and a new one opens with them queued. Every
upload is still asked about, one production at a time, by the Converter's own
confirmation, whose default is Cancel -- and the sentence said here says so.

Several files are handed in the order given, and the Converter's queue keeps
that order. Queue order is track order in a multitrack production, so marked
recordings or selected episodes arrive ready to be one production's tracks.

It declines, in one sentence each, in Safe Mode, while the Converter's
Auphonic (beta) switch is off, for a file that is gone, for a kind of file
Auphonic does not take, and when Quill Converter is not installed. wx-free.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "BETA_OFF",
    "CAST_COMMAND",
    "CHORD",
    "MENU_HELP",
    "MENU_TITLE",
    "NOT_INSTALLED",
    "RADIO_COMMAND",
    "SAFE_MODE",
    "STUDIO_COMMAND",
    "Handoff",
    "accepted",
    "beta_enabled",
    "hand_to_converter",
    "wildcard",
]

#: The three commands, one per app, on one chord (family rule 2).
STUDIO_COMMAND = "studio.process_with_auphonic"
RADIO_COMMAND = "radio.recording_to_auphonic"
CAST_COMMAND = "podcasts.process_with_auphonic"
#: Q for Queue: the command queues the file and does nothing else. Free on
#: Studio's, Radio's and Cast's bars and in Quill Converter, and no app's
#: system-wide key. In the editors it is Ask, which never shares a window with it.
CHORD = "Alt+Shift+Q"

MENU_TITLE = "Process with Auphonic in Quill Converter"
MENU_HELP = (
    "Add the finished file to Quill Converter's queue for Process with Auphonic; "
    "nothing is uploaded until you confirm it there"
)

SAFE_MODE = (
    "Processing with Auphonic is unavailable in Safe Mode, so nothing was sent to Quill Converter."
)
BETA_OFF = (
    "Auphonic is off, so nothing was sent: to turn it on, open Quill Converter and "
    "check Auphonic (beta) in File, Preferences."
)
NOT_INSTALLED = (
    "Quill Converter is not installed beside this app, so nothing was sent to its queue."
)
NOTHING = "Choose a finished file first."


@dataclass(frozen=True, slots=True)
class Handoff:
    """What happened: whether the Converter was started, the files, and the sentence."""

    sent: bool
    message: str
    files: tuple[Path, ...] = ()


def accepted() -> frozenset[str]:
    """The file endings Process with Auphonic takes: its sound files and its videos."""
    from quill.core.publish.auphonic_plan import ACCEPTED_EXTENSIONS
    from quill.core.publish.auphonic_video import VIDEO_INPUT_EXTENSIONS

    return frozenset(ACCEPTED_EXTENSIONS) | frozenset(VIDEO_INPUT_EXTENSIONS)


def wildcard() -> str:
    """A file picker's filter for the same endings."""
    pattern = ";".join(f"*{ending}" for ending in sorted(accepted()))
    return f"Sound and video Auphonic takes ({pattern})|{pattern}|All files (*.*)|*.*"


def _converter_data_dir() -> Path | None:
    """Where Quill Converter keeps its settings: ``None`` is the family's folder.

    A portable copy keeps its data in its own bundle, and so does the portable
    Converter beside it; this app's folder says nothing about that one's switch.
    """
    from quill.core import paths
    from quill.core.app_launcher import portable_sibling_dirname

    bundle = paths.portable_bundle_root()
    if bundle is None:
        return None
    return bundle.parent / (portable_sibling_dirname("converter") or "QuillConverter") / "data"


def beta_enabled() -> bool:
    """Whether Quill Converter's Auphonic (beta) switch is on. Reads; never writes.

    The Converter decides a missing switch from whether Auphonic was used
    before and saves the answer; this asks the same question and saves nothing,
    because the file is the Converter's.
    """
    from quill.core import converter_settings

    data_dir = _converter_data_dir()
    raw: object = None
    try:
        raw = json.loads(converter_settings.settings_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = None
    if isinstance(raw, dict) and isinstance(raw.get("auphonic_beta"), bool):
        return bool(raw["auphonic_beta"])
    try:
        return converter_settings.auphonic_used_before(raw, data_dir)
    except Exception:  # noqa: BLE001 - an unreadable history is "not used before"
        return False


def _launch(app_key: str, *, extra_args: tuple[str, ...]) -> bool:
    from quill.core.app_launcher import launch_app

    return launch_app(app_key, extra_args=extra_args)


def _names(files: Sequence[Path]) -> str:
    return files[0].name if len(files) == 1 else f"{len(files)} files"


def _refusal(path: Path, allowed: frozenset[str]) -> str:
    try:
        present = path.is_file()
    except OSError:
        present = False
    if not present:
        return f"{path.name} is no longer on this computer, so nothing was sent."
    if path.suffix.lower() not in allowed:
        kind = path.suffix.lower() or "files with no ending"
        return (
            f"Auphonic does not take {kind} files, so {path.name} was not sent; "
            "convert it to WAV or FLAC in Quill Converter first."
        )
    return ""


def hand_to_converter(
    paths: Sequence[Path],
    *,
    safe_mode: bool,
    beta: Callable[[], bool] | None = None,
    launch: Callable[..., bool] | None = None,
) -> Handoff:
    """Queue *paths* in Quill Converter, in order; nothing is uploaded here.

    All or nothing: one file that cannot go stops the hand-over before the
    Converter is started, so a set meant to be one production's tracks never
    arrives with a track missing. *beta* and *launch* default to the real
    switch and the family's launcher, looked up when called.
    """
    if safe_mode:
        return Handoff(False, SAFE_MODE)
    if not (beta or beta_enabled)():
        return Handoff(False, BETA_OFF)
    files = tuple(Path(path) for path in paths)
    if not files:
        return Handoff(False, NOTHING)
    allowed = accepted()
    for path in files:
        refusal = _refusal(path, allowed)
        if refusal:
            return Handoff(False, refusal)
    resolved = tuple(path.resolve() for path in files)
    if not (launch or _launch)("converter", extra_args=tuple(str(path) for path in resolved)):
        return Handoff(False, NOT_INSTALLED)
    order = (
        " They keep this order in the queue, which is the track order if you make "
        "one multitrack production."
        if len(resolved) > 1
        else ""
    )
    return Handoff(
        True,
        f"Sent {_names(resolved)} to Quill Converter's queue. Nothing has been uploaded: "
        "choose Process with Auphonic there, and Quill Converter asks before every "
        f"upload.{order}",
        resolved,
    )
