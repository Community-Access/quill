"""Quill Converter's two Auphonic storage settings, in File > Preferences (#2200).

The person decides two things that Process with Auphonic used to decide for
them, and both are rows of the Converter's Preferences window (Ctrl+,), in the
Auphonic box beside the Auphonic (beta) switch:

* **Auphonic results are saved** -- in a folder named after each file inside
  the output folder (the Converter's own rule, and the default), beside each
  original file, or in one folder they choose with **Choose the Auphonic
  Results Folder**. It applies to sound and video results alike, and the folder
  it names is the one proved writable before anything is uploaded.
* **Auphonic upload limit, in gigabytes** -- the most one upload may be. Quill
  Converter's own guard against a file queued by mistake, not a limit of
  Auphonic's: 8 unless changed, and always 1 to 64.

Every rule is wx-free in :mod:`quill.core.publish.auphonic_results`; this
module is the rows, what OK does with them, and the folder picker. It contacts
nobody, and changes nothing about Safe Mode or the Auphonic (beta) switch.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.publish import auphonic_results as results
from quill.core.settings_finder import SettingEntry

__all__ = [
    "SETTINGS",
    "apply",
    "choose_results_folder",
    "fetched_folder",
    "pick_folder",
    "place_for",
    "rows",
    "upload_limit",
]

#: The labelled box these rows (and the Auphonic (beta) switch) are drawn in.
GROUP = "Auphonic"
KEY_RESULTS = "converter.auphonic_results"
KEY_LIMIT = "converter.auphonic_upload_limit_gb"
KEY_FOLDER = "converter.auphonic_results_dir"

RESULTS_LABEL = "Auphonic &results are saved:"
LIMIT_LABEL = "Auphonic &upload limit, in gigabytes (1 to 64):"
FOLDER_LABEL = "&Choose the Auphonic Results Folder..."

RESULTS_HELP = (
    "Where Process with Auphonic saves what Auphonic sends back, sound and video "
    "alike. In a folder named after each file, inside the output folder: the "
    "Converter's own rule, which uses a folder called Converted beside the "
    "original when no output folder is chosen. Beside each original file: in the "
    "folder the original is in. In a folder you choose: every result in the one "
    "folder set with Choose the Auphonic Results Folder. No file is ever replaced; "
    "a name that is taken is numbered, such as name (2).mp4. The folder is checked "
    "before anything is uploaded, and work fetched later from Auphonic Work Waiting "
    "or Production History is saved where it was going when it was sent."
)
LIMIT_HELP = (
    "The largest file Process with Auphonic uploads, in whole gigabytes from 1 to "
    "64. It is 8 unless you change it. This is Quill Converter's own guard, so "
    "that a very large file queued by mistake is refused before the upload "
    "instead of hours into it; it is not a limit set by Auphonic, whose own "
    "limits still apply. A number outside 1 to 64 is brought to the nearer end."
)
FOLDER_HELP = (
    "Choose the one folder Auphonic results are saved in, and switch Auphonic "
    "results are saved to In a folder you choose. The folder is remembered as "
    "soon as you choose it, whether or not you then press OK."
)


#: Find a setting's rows for these three (drawn in Preferences itself, so no
#: ``area``); Preferences declares them after the Converter's own index.
SETTINGS: tuple[SettingEntry, ...] = (
    SettingEntry(
        KEY_RESULTS,
        "Auphonic results are saved",
        description="In a folder named after each file inside the output folder, beside "
        "each original file, or in a folder you choose. Nothing is ever replaced.",
        aliases=("auphonic folder", "results folder", "save results", "beside", "where"),
    ),
    SettingEntry(
        KEY_LIMIT,
        "Auphonic upload limit, in gigabytes (1 to 64)",
        description="The largest file Process with Auphonic uploads: 8 unless changed. "
        "Quill Converter's own guard, not a limit set by Auphonic.",
        aliases=("upload size", "file size limit", "8 gb", "too large", "maximum", "ceiling"),
    ),
    SettingEntry(
        KEY_FOLDER,
        "Choose the Auphonic Results Folder",
        description="The one folder Auphonic results are saved in when you choose "
        "In a folder you choose.",
        aliases=("custom folder", "pick folder", "browse", "auphonic destination"),
    ),
)


# -- what the settings mean -------------------------------------------------------------


def place_for(settings: Any) -> results.ResultsPlace:
    """Where this person's Auphonic results go."""
    return results.ResultsPlace(
        results.result_mode(getattr(settings, "auphonic_results", results.CONVERTER)),
        str(getattr(settings, "auphonic_results_dir", "") or ""),
    )


def upload_limit(settings: Any) -> int:
    """The most one upload may be, in bytes."""
    return results.limit_bytes(
        getattr(settings, "auphonic_upload_limit_gb", results.DEFAULT_LIMIT_GB)
    )


def fetched_folder(settings: Any, out_dirs: list[str]) -> Path:
    """The folder to offer after fetching waiting work that was going to *out_dirs*."""
    return results.open_folder(out_dirs, nested=place_for(settings).rule == results.CONVERTER)


def _options(folder: str) -> list[str]:
    labels = [results.MODE_LABELS[mode] for mode in results.RESULT_MODES]
    labels[-1] += f": {folder}" if folder else " (none chosen yet)"
    return labels


# -- the Preferences rows ---------------------------------------------------------------


def rows(host: Any, window: list[Any]) -> tuple[list[Any], list[Any], list[Any]]:
    """``(choices, texts, actions)`` for the Converter's Preferences window.

    *window* is filled with the Preferences window once it is built, so the
    folder button can show the folder it was just given.
    """
    from quill.ui.app_preferences_dialog import PreferenceAction, PreferenceChoice, PreferenceText

    settings = host._settings
    mode = results.result_mode(settings.auphonic_results)
    choice = PreferenceChoice(
        RESULTS_LABEL,
        RESULTS_HELP,
        _options(settings.auphonic_results_dir),
        results.RESULT_MODES.index(mode),
        group=GROUP,
        key=KEY_RESULTS,
        after_checks=True,
    )
    text = PreferenceText(
        LIMIT_LABEL,
        LIMIT_HELP,
        f"{results.clamp_limit_gb(settings.auphonic_upload_limit_gb):g}",
        group=GROUP,
        key=KEY_LIMIT,
    )
    action = PreferenceAction(
        FOLDER_LABEL,
        FOLDER_HELP,
        lambda: _folder_button(host, window),
        group=GROUP,
        key=KEY_FOLDER,
    )
    return [choice], [text], [action]


def _folder_button(host: Any, window: list[Any]) -> None:
    if not choose_results_folder(host):
        return
    if window:  # show the folder in the chooser, with that row selected
        window[0].set_choice_options(
            0,
            _options(host._settings.auphonic_results_dir),
            results.RESULT_MODES.index(results.CUSTOM),
        )


def apply(host: Any, choice_indices: Any, texts: Any) -> None:
    """OK was pressed: keep what changed, and say each change once."""
    settings = host._settings
    said: list[str] = []
    changed = False
    if texts:
        asked = results.typed_gigabytes(str(texts[0]))
        limit = None if asked is None else results.clamp_limit_gb(asked)
        current = results.clamp_limit_gb(settings.auphonic_upload_limit_gb)
        if asked is None or limit is None:
            said.append(
                f"The Auphonic upload limit is still {results.limit_words(current)}: "
                "type a whole number of gigabytes from 1 to 64."
            )
        elif limit != current:
            settings.auphonic_upload_limit_gb = limit
            changed = True
            said.append(_limit_words(asked, limit))
    if choice_indices:
        index = int(choice_indices[0])
        mode = results.RESULT_MODES[index] if 0 <= index < len(results.RESULT_MODES) else ""
        if mode and mode != results.result_mode(settings.auphonic_results):
            # A folder you choose needs a folder: ask for it now rather than
            # keep a choice that would quietly mean something else.
            if (
                mode == results.CUSTOM
                and not settings.auphonic_results_dir
                and not choose_results_folder(host, announce=False)
            ):
                said.append(
                    "Auphonic results are saved where they were before: no folder was chosen."
                )
            else:
                settings.auphonic_results = mode
                changed = True
                said.append(_mode_words(settings))
    if changed:
        host._remember()
    if said:
        host._announce(" ".join(said))


def _limit_words(asked: float, limit: float) -> str:
    words = f"Auphonic upload limit: {results.limit_words(limit)}"
    if asked > results.MAX_LIMIT_GB:
        return f"{words}, the most Quill Converter allows."
    if asked < results.MIN_LIMIT_GB:
        return f"{words}, the least Quill Converter allows."
    return f"{words}."


def _mode_words(settings: Any) -> str:
    mode = results.result_mode(settings.auphonic_results)
    if mode == results.CUSTOM:
        return f"Auphonic results are now saved in {settings.auphonic_results_dir}."
    label = results.MODE_LABELS[mode]
    return f"Auphonic results are now saved {label[0].lower()}{label[1:]}."


# -- the folder -------------------------------------------------------------------------


def choose_results_folder(host: Any, *, announce: bool = True) -> bool:
    """Ask for the Auphonic results folder; ``True`` when one was chosen and kept.

    A folder that cannot be written to is refused here, in words, instead of
    at the next upload.
    """
    settings = host._settings
    chosen = pick_folder(host, "Choose the Auphonic results folder", settings.auphonic_results_dir)
    if not chosen:
        return False
    from quill.core.publish.auphonic_safety import folder_problem

    problem = folder_problem(Path(chosen))
    if problem:
        host._announce(f"{problem} The Auphonic results folder was not changed.")
        return False
    settings.auphonic_results_dir = chosen
    host._remember()
    if announce:
        host._announce(f"Auphonic results folder: {chosen}.")
    return True


def pick_folder(host: Any, title: str, start: str = "") -> str:
    """The Converter's folder picker (as its Output folder's Browse); ``""`` on Cancel."""
    import wx

    with wx.DirDialog(host.frame, title, defaultPath=start or "") as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return ""
        return str(picker.GetPath())
