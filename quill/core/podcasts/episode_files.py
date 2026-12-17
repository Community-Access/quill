"""Downloaded episode files, gathered for Copy Files, Copy All Files and the folder copy.

QUILL Cast keeps its downloads in its own folder, and a listener who wants
them on a Victor Reader Stream, a USB stick or a phone used to have to find
that folder in File Explorer and work out which file was which. Edit > Copy
Files (Alt+Shift+F) puts the files themselves on the clipboard, so a paste in File
Explorer -- or on the player's drive -- brings them; this module is the part
with no wx in it: which files a set of episodes stands for, how big they are,
and the one sentence that says what happened.

Rules, in one place so every door says the same thing:

* **Only files that are really there.** An episode that is not downloaded, or
  whose file has gone from disk, is counted and named in the sentence -- never
  silently skipped, because "3 copied" when five were selected reads as two
  lost files.
* **Each file once.** Two rows for one episode (the Inbox and its podcast, a
  playlist and the queue) copy one file.
* **A hidden episode is out of its podcast** (Hide Episode): copying a whole
  podcast leaves it out, as the podcast's list does. Selecting it by name in a
  view that still shows it is not possible, so nothing else needs saying.

wx-free, strict-typed.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from quill.core.counted import plural
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.retention import format_bytes

__all__ = [
    "CopiedInto",
    "Gathered",
    "copied_sentence",
    "copy_into",
    "folder_sentence",
    "gather",
    "nothing_sentence",
    "show_pairs",
]


@dataclass(frozen=True, slots=True)
class Gathered:
    """What a set of episodes comes to on disk."""

    paths: tuple[Path, ...] = ()
    total_bytes: int = 0
    #: Episodes asked about that have no downloaded copy.
    not_downloaded: int = 0
    #: Episodes whose downloaded file is no longer on disk.
    missing: int = 0
    #: The one episode's title, when exactly one was asked about.
    only_title: str = ""

    @property
    def count(self) -> int:
        return len(self.paths)


def show_pairs(shows: Iterable[PodcastShow]) -> list[tuple[PodcastShow, PodcastEpisode]]:
    """Every listed (not hidden) episode of *shows*, as pairs, newest first."""
    from quill.core.podcasts.sorting import listed_episodes, sort_episodes

    pairs: list[tuple[PodcastShow, PodcastEpisode]] = []
    for show in shows:
        pairs.extend((show, e) for e in sort_episodes(listed_episodes(show), "newest_first"))
    return pairs


def gather(
    pairs: Iterable[tuple[PodcastShow | None, PodcastEpisode]], *, downloaded_only: bool = False
) -> Gathered:
    """The files behind *pairs*, each once, in order.

    *downloaded_only* is for a whole podcast or a whole list: there, an
    episode that was never downloaded is not something the listener asked
    for, so it is not counted against them. A file the library says is
    downloaded but which has gone from disk is always counted.
    """
    seen: set[str] = set()
    paths: list[Path] = []
    total = not_downloaded = missing = asked = 0
    title = ""
    for _show, episode in pairs:
        stored = str(getattr(episode, "downloaded_path", "") or "")
        if not stored and downloaded_only:
            continue
        asked += 1
        title = str(getattr(episode, "title", "") or "")
        if not stored:
            not_downloaded += 1
            continue
        path = Path(stored)
        key = str(path).casefold()
        if key in seen:  # two rows for one episode: one file, one count
            continue
        seen.add(key)
        try:
            size = path.stat().st_size if path.is_file() else -1
        except OSError:
            size = -1
        if size < 0:
            missing += 1
            continue
        paths.append(path)
        total += size
    return Gathered(
        paths=tuple(paths),
        total_bytes=total,
        not_downloaded=not_downloaded,
        missing=missing,
        only_title=title if asked == 1 else "",
    )


def _left_out(gathered: Gathered) -> str:
    parts = []
    if gathered.not_downloaded:
        verb = "is" if gathered.not_downloaded == 1 else "are"
        parts.append(f"{plural(gathered.not_downloaded, 'episode')} {verb} not downloaded")
    if gathered.missing:
        verb = "is" if gathered.missing == 1 else "are"
        parts.append(f"{plural(gathered.missing, 'file')} {verb} missing from disk")
    return ("; ".join(parts) + ".") if parts else ""


def copied_sentence(gathered: Gathered, *, verb: str = "copied") -> str:
    """ "3 episode files copied, 412.0 MB. 1 episode is not downloaded." """
    count = gathered.count
    files = "1 episode file" if count == 1 else f"{count:,} episode files"
    sentence = f"{files} {verb}, {format_bytes(gathered.total_bytes)}."
    left = _left_out(gathered)
    if left:
        sentence += " " + left[0].upper() + left[1:]
    return sentence


def nothing_sentence(gathered: Gathered, subject: str) -> str:
    """Why nothing was copied, in a sentence that says what to do instead."""
    if gathered.only_title and gathered.not_downloaded:
        return (
            f"{gathered.only_title} is not downloaded, so there is no file to copy. "
            "Download it first."
        )
    if gathered.only_title and gathered.missing:
        return (
            f"The downloaded file of {gathered.only_title} is no longer on disk. "
            "Download it again to copy it."
        )
    if gathered.not_downloaded or gathered.missing:
        return f"Nothing to copy: {_left_out(gathered)} Download them first."
    return f"Nothing to copy: {subject} has no downloaded episodes."


# -- Copy Files to a Drive or Folder... ------------------------------------------- # #


@dataclass(frozen=True, slots=True)
class CopiedInto:
    """How a copy into a folder went."""

    copied: int = 0
    total_bytes: int = 0
    #: Already in the folder with the same size: left alone.
    already_there: int = 0
    failed: tuple[str, ...] = ()
    stopped: bool = False


def _free_name(folder: Path, name: str) -> Path:
    """*name* in *folder*, numbered when a different file already has it."""
    target = folder / name
    stem, suffix = target.stem, target.suffix
    number = 2
    while target.exists():
        target = folder / f"{stem} ({number}){suffix}"
        number += 1
    return target


def copy_into(
    paths: Iterable[Path], folder: Path, *, cancelled: Callable[[], bool] | None = None
) -> CopiedInto:
    """Copy *paths* into *folder* (made if needed). Runs off the UI thread.

    A file of the same name and size already there is taken to be the same
    episode and left alone, so copying a podcast again copies only what is
    new; a different file with the same name gets a numbered name instead of
    being overwritten.
    """
    copied = total = already = 0
    failed: list[str] = []
    folder.mkdir(parents=True, exist_ok=True)
    for path in paths:
        if cancelled is not None and cancelled():
            return CopiedInto(copied, total, already, tuple(failed), stopped=True)
        try:
            size = path.stat().st_size
            existing = folder / path.name
            if existing.is_file() and existing.stat().st_size == size:
                already += 1
                continue
            shutil.copy2(path, _free_name(folder, path.name))
        except OSError:
            failed.append(path.name)
            continue
        copied += 1
        total += size
    return CopiedInto(copied, total, already, tuple(failed))


def folder_sentence(result: CopiedInto, folder: Path) -> str:
    """The one sentence a finished Copy Files to a Drive or Folder says."""
    where = folder.name or str(folder)
    files = "1 episode file" if result.copied == 1 else f"{result.copied:,} episode files"
    sentence = f"{files} copied to {where}, {format_bytes(result.total_bytes)}."
    if result.stopped:
        sentence = f"Stopped. {sentence}"
    if result.already_there:
        verb = "was" if result.already_there == 1 else "were"
        sentence += f" {plural(result.already_there, 'file')} {verb} already there."
    if result.failed:
        count = len(result.failed)
        sentence += f" {plural(count, 'file')} could not be copied" + (
            f": {result.failed[0]}." if count == 1 else "; the folder may be full or read-only."
        )
    return sentence
