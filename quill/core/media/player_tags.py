"""Collect editable values and apply only the listener's explicit batch choices."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.media.player_edits import PreparedEdit, Revision, prepare_edit, revision
from quill.core.speech.audio_tag_patch import (
    FIELDS,
    FORMATS,
    checked_edits,
    patch_copy,
    read_fields,
)
from quill.core.speech.audio_tags import AudioTags, TagReadError, TagWriteError


@dataclass(frozen=True, slots=True)
class TagSelection:
    files: dict[Path, Revision]
    common: AudioTags
    mixed: frozenset[str]


def inspect_tracks(paths: list[Path]) -> TagSelection:
    """Read once per real playlist target. An invalid selection never starts a write."""
    files = {}
    values: dict[str, set[str]] = {f.key: set() for f in FIELDS}
    for path in paths:
        if path in files:
            continue
        if not path.is_absolute() or path.suffix.lower() not in FORMATS:
            raise TagReadError(f"Choose supported local tracks. Cannot edit {path.name}.")
        try:
            files[path] = revision(path)
            tags = read_fields(path)
        except OSError as exc:
            raise TagReadError(f"Could not open {path.name} for editing.") from exc
        for key, options in values.items():
            options.add(tags.get(key))
    if not files:
        raise TagReadError("Select one or more tracks in the playlist.")
    common = AudioTags()
    for key, options in values.items():
        if len(options) == 1:
            common.set(key, next(iter(options)))
    return TagSelection(files, common, frozenset(k for k, v in values.items() if len(v) > 1))


@dataclass(slots=True)
class TagResult:
    saved: int = 0
    unchanged: int = 0
    errors: list[str] = field(default_factory=list)
    pending: PreparedEdit | None = None

    def message(self) -> str:
        parts = []
        if self.saved:
            parts.append(f"Tags written to {self.saved} file{'s' if self.saved != 1 else ''}.")
        if self.unchanged:
            parts.append(f"Already up to date: {self.unchanged}.")
        if self.pending:
            parts.append("Tags saved. They will be written when this track stops.")
        if self.errors:
            parts.append(f"Could not save {len(self.errors)}. {self.errors[0]}")
        return " ".join(parts) or "No tags changed."


def save_selection(selection: TagSelection, edits: dict[str, str], playing: str) -> TagResult:
    """No file is opened for writing until the full set of selected values validates."""
    changes = checked_edits(edits)
    status = TagResult()
    if not changes:
        return status
    for path, expected in selection.files.items():
        work = None
        try:
            work = prepare_edit(path, expected, lambda p: patch_copy(p, changes))
            if not work:
                status.unchanged += 1
            elif work.install():
                status.saved += 1
            elif os.path.normcase(path) == os.path.normcase(playing) and not status.pending:
                status.pending = work
            else:
                status.errors.append(f"{path.name} is in use.")
        except (OSError, TagReadError, TagWriteError) as error:
            reason = (
                str(error)
                if isinstance(error, (TagReadError, TagWriteError))
                else ("Check for another edit, a lock or low disk space.")
            )
            status.errors.append(f"{path.name}. {reason}")
        finally:
            if work and work is not status.pending:
                try:
                    work.discard()
                except OSError:
                    status.errors.append(f"An edited copy remains at {work.copy}.")
    return status
