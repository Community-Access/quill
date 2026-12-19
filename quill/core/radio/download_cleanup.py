"""Removing a show's downloaded episode files. The one place that deletes.

Quill Radio files a podcast episode's download under
``<root>\\Podcasts\\<Show>\\`` (see :mod:`download_prefs`); this module is the
symmetric verb -- count what is there, and take it away on request. Deliberate
rules:

* **Only inside the show's own folder**, resolved through the same
  ``download_prefs`` path logic that wrote the files -- never a caller-supplied
  path, so a bug upstream cannot aim the delete anywhere else.
* **Files only, then the folder if it emptied.** A subfolder someone made by
  hand inside the show's folder is not ours and is left standing (and keeps
  the folder alive), on the never-assume rule.
* **The library is untouched.** Subscription, played state, positions --
  removing the copies changes what is on disk, not what was heard.
* **Only this show's files when the folder is shared** (#4694 row 27). Two
  shows can be filed under one folder -- "C++ Weekly" and "C Weekly" both
  clean to "C Weekly", and every title with no usable characters files under
  "Podcast". Then only the files this show's own episodes would have been saved
  as are taken; a name another sharing show could also have written is left
  alone, and so is anything that cannot be attributed. When the library cannot
  be read, ownership cannot be checked and nothing is taken from a folder.

wx-free, strict-typed. Never raises: a half-finished cleanup reports what it
did, because "Removed 12 files" and silence are different answers.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from quill.core.radio import download_prefs

#: What one saved episode can leave behind beside its own name.
_COMPANION_SUFFIXES = ("", ".part", ".licence.txt")


def show_download_dir(data_dir: Path, show_title: str) -> Path:
    """Where this show's episode downloads live (existing or not).

    Through the same :func:`download_prefs.show_folder_name` that filed them.
    """
    prefs = download_prefs.load(data_dir)
    return (
        download_prefs.resolved_root(prefs)
        / download_prefs.FOLDER_PODCASTS
        / download_prefs.show_folder_name(show_title)
    )


def _episode_file_names(shows: Iterable[Any]) -> set[str]:
    """Every file name these shows' episodes are saved under (and companions).

    Built the way the Download All verb builds its rows, so the names agree
    with what :func:`quill.core.radio.downloadable.suggested_filename` wrote --
    and with the untagged name it wrote before #4694 row 29.
    """
    from quill.core.radio import downloadable
    from quill.core.radio.models import RadioStation

    names: set[str] = set()
    for show in shows:
        for episode in getattr(show, "episodes", ()) or ():
            url = str(getattr(episode, "audio_url", "") or "")
            if not url:
                continue
            station = RadioStation(
                name=str(getattr(episode, "title", "") or "") or "Episode", stream_url=url
            )
            for base in (
                downloadable.suggested_filename(station, url=url),
                downloadable.legacy_filename(station, url=url),
            ):
                names.update((base + suffix).casefold() for suffix in _COMPANION_SUFFIXES)
    return names


def _owned_names(data_dir: Path, show_title: str, folder: Path) -> set[str] | None:
    """``None`` when *folder* is this show's alone; otherwise the casefolded
    names this show may take from it (possibly none)."""
    try:
        from quill.core.podcasts.subscriptions import load_library

        shows = list(load_library(data_dir, strict=True).shows)
    except Exception:  # noqa: BLE001 - unverifiable ownership takes nothing
        return set()
    folder_key = folder.name.casefold()
    sharing = [
        show
        for show in shows
        if download_prefs.show_folder_name(str(show.title or "")).casefold() == folder_key
    ]
    mine = [show for show in sharing if (show.title or "") == show_title]
    others = [show for show in sharing if not any(show is own for own in mine)]
    if not others and len(mine) <= 1:
        return None
    if len(mine) > 1:
        # Two followed shows with this exact title: which one is "this show"
        # cannot be told from a title, so neither's files are taken.
        return set()
    return _episode_file_names(mine) - _episode_file_names(others)


def _show_files(data_dir: Path, show_title: str, folder: Path) -> list[Path]:
    """The files in *folder* that belong to *show_title*. Raises ``OSError``."""
    files = [entry for entry in folder.iterdir() if entry.is_file()]
    owned = _owned_names(data_dir, show_title, folder)
    if owned is None:
        return files
    return [entry for entry in files if entry.name.casefold() in owned]


def downloaded_file_count(data_dir: Path, show_title: str) -> int:
    """Files in the show's downloads folder (a local read; 0 when absent).

    Counts every regular file including ``.part`` remnants and licence
    sidecars -- Remove All Downloads takes all of them, so the count and the
    verb agree.
    """
    if not (show_title or "").strip():
        return 0
    try:
        folder = show_download_dir(data_dir, show_title)
        return len(_show_files(data_dir, show_title, folder))
    except OSError:
        return 0


def remove_show_downloads(
    data_dir: Path,
    show_title: str,
    *,
    take: Callable[[list[Path]], int] | None = None,
) -> str:
    """Delete every downloaded file for *show_title*. Returns the sentence.

    The folder itself is removed only when the delete emptied it.

    *take* is how the files leave: given the whole list, it returns how many
    it took responsibility for. It exists so one step of undo can move them
    aside instead of unlinking them (:func:`quill.ui.undo_last_ui.hold_or_delete`)
    without this module learning what an undo is. Default: unlink, exactly as
    before.
    """
    if not (show_title or "").strip():
        return "There is nothing downloaded for that show."
    folder = show_download_dir(data_dir, show_title)
    removed = failed = 0
    try:
        files = _show_files(data_dir, show_title, folder)
    except OSError:
        return "There is nothing downloaded for that show."
    if take is not None:
        removed = take(files)
        failed = len(files) - removed
    else:
        for entry in files:
            try:
                entry.unlink()
                removed += 1
            except OSError:
                failed += 1
    try:
        if not any(folder.iterdir()):
            folder.rmdir()
    except OSError:
        pass
    if not removed and not failed:
        return "There is nothing downloaded for that show."
    spoken = f"Removed {removed} downloaded file{'s' if removed != 1 else ''}."
    if failed:
        spoken += f" {failed} could not be removed (a file may be open in another program)."
    return spoken
