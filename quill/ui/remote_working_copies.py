"""Working copies of remote files: how long they live, and what a save means.

A file opened over SSH or from a remote site is edited as a plain-text copy on
this computer. Two things went wrong with those copies (#4691 rows 12 and 27,
#4711 B06):

* **They were never removed.** Every remote file ever opened stayed in the data
  folder or the temp folder, in plain text, for good.
* **A save could not be told apart.** Ctrl+S on a remote-site copy wrote the
  copy and said "Saved", though nothing had gone to the site; and a copy whose
  SSH connection was gone saved locally with the same word.

The rule here is the one a person would expect:

* a copy with nothing in it that the remote does not already have is deleted
  when its tab closes, and at the latest when QUILL closes;
* a copy holding a save that was **not** sent is kept, and the status line says
  where it is and why -- edits the user chose to keep are never thrown away.
  "Holds a save that was not sent" is read off the file itself (its contents
  against what the remote last had), not off a flag some save path might
  forget to set: Save, Save All and any quiet save are all seen the same way;
* a save that stayed on this computer says so, in words that name the remote.

wx-free: the frame mixins call in, and say whatever comes back.
"""

from __future__ import annotations

import hashlib
import os
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "ORPHAN_SAVE",
    "WorkingCopies",
    "WorkingCopy",
    "copies_of",
    "discard_copy",
    "file_digest",
]

#: A save into a kept SSH copy whose connection belongs to an earlier session.
ORPHAN_SAVE = (
    "Saved on this computer only. This is a kept copy of a remote file and its "
    "SSH connection has ended. Open the file over SSH again to send changes, or "
    "use Save As to keep this copy somewhere else."
)


def _key(path: object) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def copies_of(host: object) -> WorkingCopies:
    """The window's one register of remote working copies, made on first use."""
    copies = getattr(host, "_remote_working_copies", None)
    if copies is None:
        copies = WorkingCopies()
        host._remote_working_copies = copies  # type: ignore[attr-defined]
    return copies


def discard_copy(path: object, *, own_folder: bool = False) -> None:
    """Delete one working copy, and with *own_folder* its folder once empty.

    Never raises, and never touches anything but the named file: a copy that is
    already gone, or locked, is simply left. Only an SSH copy has a folder of
    its own (named for the remote file); a remote-site copy sits in the shared
    temp folder, which is not ours to remove however empty it is.
    """
    target = Path(str(path))
    with suppress(OSError):
        target.unlink(missing_ok=True)
    if not own_folder:
        return
    with suppress(OSError):
        # rmdir refuses a folder with anything else in it.
        if target.parent.name and not any(target.parent.iterdir()):
            target.parent.rmdir()


def file_digest(path: object) -> str:
    """What the file at *path* holds right now; "" when it cannot be read."""
    try:
        return hashlib.sha256(Path(str(path)).read_bytes()).hexdigest()
    except OSError:
        return ""


@dataclass(slots=True)
class WorkingCopy:
    """One local copy of a remote file."""

    path: str
    #: The remote, for sentences: ``host:/etc/app.conf`` or ``My Site:/a.txt``.
    origin: str
    #: How the user sends it: "Save again to retry the upload." (SSH) or
    #: "Use Save to Remote to send it.".
    send_hint: str = ""
    #: Identifies the remote for "was this upload the same file?" checks.
    remote_key: str = ""
    #: True when the copy sits alone in a folder made for it (SSH copies).
    own_folder: bool = False
    #: The copy's contents as the remote last had them.
    sent_digest: str = ""
    #: True once its tab has closed; a late successful send then removes it.
    closed: bool = False

    @property
    def unsent(self) -> bool:
        """True while the file holds something the remote does not have.

        A copy that is gone or unreadable holds nothing to keep.
        """
        now = file_digest(self.path)
        return bool(now) and now != self.sent_digest

    def local_only_sentence(self) -> str:
        hint = f" {self.send_hint}" if self.send_hint else ""
        return (
            f"Saved the working copy on this computer. It has not been sent to {self.origin}.{hint}"
        )

    def kept_sentence(self) -> str:
        return (
            f"Kept the working copy {self.path}: it has saved changes that were "
            f"not sent to {self.origin}."
        )


class WorkingCopies:
    """Every remote working copy this window has open, by local path."""

    def __init__(self) -> None:
        self._copies: dict[str, WorkingCopy] = {}

    def __len__(self) -> int:
        return len(self._copies)

    def register(
        self,
        path: object,
        origin: str,
        *,
        send_hint: str = "",
        remote_key: str = "",
        own_folder: bool = False,
    ) -> WorkingCopy:
        """Start tracking the copy at *path*, which matches the remote right now."""
        copy = WorkingCopy(
            path=str(path),
            origin=origin,
            send_hint=send_hint,
            remote_key=remote_key,
            own_folder=own_folder,
            sent_digest=file_digest(path),
        )
        self._copies[_key(path)] = copy
        return copy

    def get(self, path: object) -> WorkingCopy | None:
        return self._copies.get(_key(path)) if path is not None else None

    def sent(self, path: object, digest: str = "") -> None:
        """The remote now has the copy at *path* as it was at *digest*.

        *digest* is what was read when the send began (a save made while it
        was on its way is still unsent); left out, the file as it is now. A
        copy whose tab already closed was only being kept for this, so it is
        removed once nothing unsent is left in it.
        """
        copy = self.get(path)
        if copy is None:
            return
        copy.sent_digest = digest or file_digest(copy.path)
        if copy.closed and not copy.unsent:
            self._copies.pop(_key(path), None)
            discard_copy(copy.path, own_folder=copy.own_folder)

    def release(self, path: object) -> str:
        """The tab for *path* closed. Returns what to say; "" when nothing needs saying.

        Deleted when the remote already has all of it. Kept, with a sentence
        naming it, when it holds a save that was never sent.
        """
        copy = self.get(path)
        if copy is None:
            return ""
        if copy.unsent:
            copy.closed = True
            return copy.kept_sentence()
        self._copies.pop(_key(path), None)
        discard_copy(copy.path, own_folder=copy.own_folder)
        return ""

    def release_all(self) -> list[str]:
        """QUILL is closing: remove every copy that is safe to remove.

        Returns the paths that were kept because they hold unsent saves.
        """
        kept: list[str] = []
        for key, copy in list(self._copies.items()):
            if copy.unsent:
                kept.append(copy.path)
                continue
            self._copies.pop(key, None)
            discard_copy(copy.path, own_folder=copy.own_folder)
        return kept
