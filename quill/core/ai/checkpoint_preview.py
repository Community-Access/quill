"""Read-only preflight for Restore to Before Turn, over the existing checkpoint store.

No call to snapshot/close/undo, no checkpoint writes, and no file mutations.
The host must bind the exact stored checkpoint to a stable session/turn, hold
the actual task/workspace lease, review and revalidate before any later action.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.storage import read_json_strict

from quill.core.ai.checkpoint_capture import read_exact_bytes
from quill.core.ai.checkpoints import KEEP_TURNS, MAX_COPY_BYTES, MAX_FILES, TurnRecord
from quill.core.ai.project import Project, is_secret_path, scrub

_HASH = re.compile(r"[0-9a-f]{64}\Z")
_MAX_INDEX = 32 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class RestoreCandidate:
    path: str
    before: str | None
    after: str | None


@dataclass(frozen=True, slots=True)
class RestorePreview:
    ok: bool
    sentence: str
    project_key: str
    checkpoint_number: int
    turn_numbers: tuple[int, ...] = ()
    candidates: tuple[RestoreCandidate, ...] = ()
    blocked: tuple[str, ...] = ()


def _read_turns(index: Path, *, allow_empty: bool = False) -> list[TurnRecord]:
    if index.resolve() != index or index.stat().st_size > _MAX_INDEX:
        raise ValueError("Checkpoint index is unsafe or too large.")
    raw = read_json_strict(index, {}, expected_type=dict)
    if type(raw.get("version")) is not int or raw.get("version") != 1:
        raise ValueError("Checkpoint index version is not supported.")
    rows = raw.get("turns")
    if not isinstance(rows, list) or not (0 if allow_empty else 1) <= len(rows) <= KEEP_TURNS:
        raise ValueError("There are no retained complete checkpoint records.")
    turns: list[TurnRecord] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Malformed checkpoint record.")
        number = row.get("number")
        if type(number) is not int or number <= 0 or row.get("complete") is not True:
            raise ValueError("A checkpoint is incomplete or malformed.")
        for key in ("before", "after"):
            snapshot = row.get(key)
            if not isinstance(snapshot, dict) or len(snapshot) >= MAX_FILES:
                raise ValueError("A checkpoint file inventory is incomplete.")
            if any(
                not isinstance(path, str) or not path or not isinstance(mark, str)
                for path, mark in snapshot.items()
            ):
                raise ValueError("A checkpoint file mark is malformed.")
        if turns and number != turns[-1].number + 1:
            raise ValueError("The retained checkpoint sequence has a gap.")
        turns.append(TurnRecord.from_json(row))
    return turns


def _hash_now(path: Path) -> str | None:
    """Fresh bounded read (never mutate/checkpoint current content)."""
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    return hashlib.sha256(read_exact_bytes(path, MAX_COPY_BYTES)).hexdigest()


def _safe_path(project: Project, relative: str) -> Path:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in relative) or is_secret_path(relative):
        raise ValueError("Refused project path.")
    path = project.resolve(relative)
    if path != project.root / relative or project.relative(path) != relative:
        raise ValueError("An attachment target changed or is outside the project.")
    return path


def _valid_mark(mark: str | None) -> bool:
    return mark is None or _HASH.fullmatch(mark) is not None


def _stored_copy(objects: Path, digest: str) -> bool:
    target = objects / digest
    return target.resolve() == target and _hash_now(target) == digest


def preview_files_before(
    project: Project,
    index: Path,
    objects: Path,
    checkpoint_number: int,
    *,
    open_turn: bool,
    max_paths: int | None = None,
) -> RestorePreview:
    """File-only readiness evidence, not permission or conversation readiness."""

    def refused(reason: str, blocked: tuple[str, ...] = ()) -> RestorePreview:
        return RestorePreview(False, reason, project.key, checkpoint_number, blocked=blocked)

    if type(checkpoint_number) is not int or checkpoint_number <= 0:
        return refused("Choose a retained checkpoint.")
    if open_turn:
        return refused("Stop or settle the current turn before considering Restore.")
    try:
        turns = _read_turns(index)
    except (CodedError, OSError, ValueError, TypeError, OverflowError, RuntimeError):
        return refused("The checkpoint index is missing, incomplete, or unreadable.")
    start = next((i for i, turn in enumerate(turns) if turn.number == checkpoint_number), None)
    if start is None:
        return refused("That checkpoint is no longer retained.")
    chosen = turns[start:]
    touched = sorted({rel for turn in chosen for rel in turn.changed()})
    if max_paths is not None and len(touched) > max_paths:
        return refused("Too many affected files for this bounded review. Choose a later turn.")
    candidates = []
    blocked = []
    for relative in touched:
        safe_label = "Refused project path"
        try:
            path = _safe_path(project, relative)
            safe_label = scrub(relative)
            marks = [
                mark
                for turn in chosen
                for mark in (turn.before.get(relative), turn.after.get(relative))
            ]
            if not all(_valid_mark(mark) for mark in marks):
                raise ValueError("No verified copy.")
            for previous, following in zip(chosen, chosen[1:], strict=False):
                if previous.after.get(relative) != following.before.get(relative):
                    raise ValueError("This file changed between checkpoints.")
            before = chosen[0].before.get(relative)
            after = chosen[-1].after.get(relative)
            if _hash_now(path) != after:
                raise ValueError("This file changed since the agent turn.")
            if before is not None and not _stored_copy(objects, before):
                raise ValueError("The before-copy is missing or damaged.")
            if before != after:
                candidates.append(RestoreCandidate(relative, before, after))
        except (CodedError, OSError, ValueError, RuntimeError):
            blocked.append(safe_label)
    if blocked:
        return refused(
            "Restore is not safe: an affected file, checkpoint or copy could not be verified.",
            tuple(blocked),
        )
    return RestorePreview(
        True,
        f"Read-only preview: {len(candidates)} affected file(s), nothing changed.",
        project.key,
        checkpoint_number,
        tuple(turn.number for turn in chosen),
        tuple(candidates),
    )


def preview_restore_before(
    project: Project,
    index: Path,
    objects: Path,
    checkpoint_number: int,
    *,
    open_turn: bool,
    conversation_prepared: bool,
) -> RestorePreview:
    """Full preflight additionally requires genuine conversation preparation."""
    if not conversation_prepared:
        return RestorePreview(
            False,
            "Prepare the corresponding conversation turn before Restore.",
            project.key,
            checkpoint_number,
        )
    return preview_files_before(project, index, objects, checkpoint_number, open_turn=open_turn)
