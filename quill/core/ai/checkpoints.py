"""A private safety net under every agent turn; Undo Last Turn (code.md 4.5) -- wx-free.

A turn can touch many files, so one Control Z in one document is not enough.
Before a turn first changes anything -- an accepted review, or a command it
runs -- QUILL notes every visible file in the project; afterwards it notes
them again. **Undo Last Turn** puts back every file that turn changed and
removes every file it created, across the whole project, then says what it
did.

**It refuses rather than loses work.** When the person has edited one of
those files since the turn, undo stops and names it: "cli.py has changed
since the agent's turn. Undo would lose your edits."

**It removes only what the turn made.** Undo deletes a file only when the
record shows it was not there before the turn. A file that was there but could
not be copied -- over :data:`MAX_COPY_BYTES`, or unreadable at that moment --
is noted with its size and time instead of its content, so a turn that shrinks
it can never make it look new (#4689 row 14). Undo leaves such a file exactly
as it is and says so. The same holds when the project has more files than one
snapshot covers, and for a record written before this was tracked: where QUILL
cannot tell, it keeps the file.

**The person's repository is untouched.** The store is content-addressed
copies in QUILL's own app data (the ``restore_points.py`` approach, decision
5), keyed by a hash of the project's path. It never touches ``.git``, works
the same with or without git, and is never sent anywhere. Only the last
:data:`KEEP_TURNS` turns per project are kept; older copies are swept.

Secret files are never copied: the walk is :meth:`Project.files`, which hides
them, so a checkpoint can never become a second home for a key.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from quill.core.ai.change_set import write_bytes_atomic
from quill.core.error_codes import CodedError
from quill.core.storage import read_json, write_json_atomic

from quill.core.ai.checkpoint_capture import read_exact_bytes
from quill.core.ai.project import Project
from quill.core.ai.restore_identity import TurnAnchor

if TYPE_CHECKING:
    from quill.core.ai.checkpoint_preview import RestorePreview

__all__ = [
    "KEEP_TURNS",
    "CheckpointError",
    "CheckpointStore",
    "TurnRecord",
    "UndoReport",
]

#: Turns kept per project, newest last.
KEEP_TURNS = 10
#: A file bigger than this is not copied (and so is never undone).
MAX_COPY_BYTES = 5 * 1024 * 1024
#: The most files one snapshot covers.
MAX_FILES = 5000

# project-relative path -> sha256 of its bytes, or an "uncopied:" mark for a
# file that exists but whose content is not in the store.
Snapshot = dict[str, str]

_UNCOPIED = "uncopied:"


def _is_copy(mark: str | None) -> bool:
    """True when *mark* names content the store holds."""
    return mark is not None and not mark.startswith(_UNCOPIED)


class CheckpointError(CodedError):
    """A checkpoint could not be written or read."""

    code = "QUILL-AI-CHECKPOINT-FAILED"


@dataclass
class TurnRecord:
    number: int
    started: float
    before: Snapshot = field(default_factory=dict)
    after: Snapshot = field(default_factory=dict)
    #: True when ``before`` names every file that existed (copied or marked),
    #: so a path missing from it was made by the turn. False for a record
    #: written before marks existed, and for a project past :data:`MAX_FILES`.
    complete: bool = False
    # Additive v1 metadata: old files remain undoable but are not safe evidence
    # for cross-turn restore. Only a bound record receives a durable UUID.
    checkpoint_id: str = ""
    session_id: str = ""
    instruction_record_id: str = ""
    after_complete: bool = False
    closed: bool = False

    def changed(self) -> list[str]:
        """Every path this turn changed, created or removed."""
        paths = set(self.before) | set(self.after)
        return sorted(p for p in paths if self.before.get(p) != self.after.get(p))

    def to_json(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "started": self.started,
            "before": self.before,
            "after": self.after,
            "complete": self.complete,
            "checkpoint_id": self.checkpoint_id,
            "session_id": self.session_id,
            "instruction_record_id": self.instruction_record_id,
            "after_complete": self.after_complete,
            "closed": self.closed,
        }

    @classmethod
    def from_json(cls, raw: dict[str, Any]) -> TurnRecord:
        return cls(
            number=int(raw.get("number", 0)),
            started=float(raw.get("started", 0.0)),
            before={str(k): str(v) for k, v in dict(raw.get("before", {})).items()},
            after={str(k): str(v) for k, v in dict(raw.get("after", {})).items()},
            complete=raw.get("complete") is True,
            checkpoint_id=raw["checkpoint_id"] if isinstance(raw.get("checkpoint_id"), str) else "",
            session_id=raw["session_id"] if isinstance(raw.get("session_id"), str) else "",
            instruction_record_id=raw["instruction_record_id"]
            if isinstance(raw.get("instruction_record_id"), str)
            else "",
            after_complete=raw.get("after_complete") is True,
            closed=raw.get("closed") is True,
        )


@dataclass(frozen=True, slots=True)
class UndoReport:
    ok: bool
    sentence: str
    restored: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    edited_since: tuple[str, ...] = ()
    #: Files undo left exactly as they are, because nothing proves the turn
    #: made them and there is no copy to put back.
    kept: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CheckpointReadView:
    """No live store, hash cache, mutable open checkpoint, or write operation."""

    project_root: Path
    index: Path
    objects: Path

    def review_records(self) -> tuple[TurnRecord, ...]:
        from quill.core.ai.checkpoint_preview import _read_turns

        try:
            self.index.lstat()
        except FileNotFoundError:
            return ()
        return tuple(_read_turns(self.index, allow_empty=True))

    def preview_files_before(self, checkpoint_number: int) -> RestorePreview:
        from quill.core.ai.checkpoint_preview import preview_files_before

        return preview_files_before(
            Project(self.project_root),
            self.index,
            self.objects,
            checkpoint_number,
            open_turn=False,
            max_paths=64,
        )


class CheckpointStore:
    """The checkpoints of one project, in ``<data>/ai/checkpoints/<project key>``."""

    def __init__(self, project: Project, data_dir: Path) -> None:
        self._project = project
        self._dir = Path(data_dir) / "ai" / "checkpoints" / project.key
        self._objects = self._dir / "objects"
        self._index = self._dir / "turns.json"
        self._hash_cache: dict[str, tuple[int, int, str]] = {}
        self._open: TurnRecord | None = None
        self._anchor: TurnAnchor | None = None
        self.last_bound_capture_complete = False

    @property
    def folder(self) -> Path:
        return self._dir

    # -- hashing and copying -------------------------------------------------- #

    def _hash(self, rel: str, path: Path) -> str | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        # The file exists from here on. Whatever stops the copy, the snapshot
        # must still say it was there: a missing entry reads as "the turn made
        # this", and undo removes what the turn made.
        uncopied = f"{_UNCOPIED}{stat.st_size}:{stat.st_mtime_ns}"
        if stat.st_size > MAX_COPY_BYTES:
            return uncopied
        cached = self._hash_cache.get(rel)
        if (
            self._anchor is None
            and cached
            and cached[0] == stat.st_mtime_ns
            and cached[1] == stat.st_size
        ):
            return cached[2]
        try:
            data = read_exact_bytes(path, MAX_COPY_BYTES) if self._anchor else path.read_bytes()
        except (OSError, ValueError):
            return uncopied
        digest = hashlib.sha256(data).hexdigest()
        stored = self._objects / digest
        if self._anchor is not None:
            try:
                if stored.resolve() != stored:
                    return uncopied
                if stored.exists():
                    if (
                        hashlib.sha256(read_exact_bytes(stored, MAX_COPY_BYTES)).hexdigest()
                        != digest
                    ):
                        return uncopied
                else:
                    write_bytes_atomic(stored, data)
            except (OSError, ValueError):
                return uncopied
        elif not stored.exists():
            self._objects.mkdir(parents=True, exist_ok=True)
            temp = stored.with_suffix(".tmp")
            temp.write_bytes(data)
            temp.replace(stored)
        self._hash_cache[rel] = (stat.st_mtime_ns, stat.st_size, digest)
        return digest

    def snapshot(self) -> Snapshot:
        """Every visible file's content hash, copying any new content into the store."""
        return self._snapshot()[0]

    def _snapshot(self) -> tuple[Snapshot, bool]:
        """The snapshot, and whether it names every visible file."""
        found: Snapshot = {}
        files = self._project.files(MAX_FILES)
        for rel, path in files:
            digest = self._hash(rel, path)
            if digest is not None:
                found[rel] = digest
        complete = len(files) < MAX_FILES
        if self._anchor is not None:
            complete = (
                complete
                and len(found) == len(files)
                and all(_is_copy(mark) for mark in found.values())
            )
        return found, complete

    # -- turns ------------------------------------------------------------------ #

    def turns(self) -> list[TurnRecord]:
        raw = read_json(self._index, default={})
        items = raw.get("turns", []) if isinstance(raw, dict) else []
        return [TurnRecord.from_json(item) for item in items if isinstance(item, dict)]

    def _save(self, turns: list[TurnRecord]) -> None:
        kept = turns[-KEEP_TURNS:]
        try:
            write_json_atomic(self._index, {"version": 1, "turns": [t.to_json() for t in kept]})
        except OSError as error:
            raise CheckpointError(f"The checkpoint could not be saved: {error}") from error
        self._sweep(kept)

    def _sweep(self, kept: list[TurnRecord]) -> None:
        live = {d for t in kept for d in (*t.before.values(), *t.after.values()) if _is_copy(d)}
        if not self._objects.is_dir():
            return
        for stored in self._objects.iterdir():
            if stored.name not in live:
                try:
                    stored.unlink()
                except OSError:
                    pass

    def bind_turn(self, anchor: TurnAnchor) -> None:
        """Declare the exact next model turn before any actual project changes."""
        if self._open is not None or self._anchor is not None:
            raise CheckpointError("An earlier checkpoint turn has not settled.")
        if not anchor.session_id or not anchor.instruction_record_id:
            raise CheckpointError("The conversation turn has no stable identity.")
        if any(
            row.session_id == anchor.session_id
            and row.instruction_record_id == anchor.instruction_record_id
            for row in self.turns()
        ):
            raise CheckpointError("This conversation turn already has a checkpoint.")
        self._anchor = anchor
        self.last_bound_capture_complete = False

    def abandon_unopened_binding(self, anchor: TurnAnchor) -> bool:
        """Release only a matching initialization that captured no files."""
        if self._anchor != anchor or self._open is not None:
            return False
        self._anchor = None
        self.last_bound_capture_complete = False
        return True

    def ensure_turn(self) -> TurnRecord:
        """Start the current turn's record, once, just before its first change."""
        if self._open is None:
            turns = self.turns()
            number = (turns[-1].number + 1) if turns else 1
            before, complete = self._snapshot()
            self._open = TurnRecord(
                number=number,
                started=time.time(),
                before=before,
                after=dict(before),
                complete=complete,
                checkpoint_id=uuid4().hex if self._anchor else "",
                session_id=self._anchor.session_id if self._anchor else "",
                instruction_record_id=self._anchor.instruction_record_id if self._anchor else "",
            )
        return self._open

    @property
    def open_turn(self) -> TurnRecord | None:
        return self._open

    def record_after(self) -> None:
        """Note the project as it is now, as the open turn's result."""
        if self._open is None:
            return
        self._open.after, self._open.after_complete = self._snapshot()
        if self._anchor is not None and not self._open.after_complete:
            self._open.complete = False
        prior = self.turns()
        turns = [t for t in prior if t.number != self._open.number]
        if self._open.changed():
            self._save([*turns, self._open])
        elif self._anchor is not None and len(turns) != len(prior):
            # Preserve the baseline while an active turn can edit again. Only
            # remove the retained entry after its final exact no-op close.
            self._save(turns if self._open.closed else [*turns, self._open])

    def close_turn(self) -> TurnRecord | None:
        """End the turn: the next change starts a new one."""
        turn = self._open
        if turn is not None:
            turn.closed = True
            self.record_after()
        if self._anchor is not None:
            self.last_bound_capture_complete = turn is None or (
                turn.complete and turn.after_complete
            )
        self._open = None
        self._anchor = None
        return turn if turn is not None and turn.changed() else None

    def read_view(self) -> CheckpointReadView:
        """Capture immutable file locations only after the actual owner settles."""
        if self._open is not None or self._anchor is not None:
            raise CheckpointError("The current turn has not settled.")
        return CheckpointReadView(self._project.root, self._index, self._objects)

    def review_records(self) -> tuple[TurnRecord, ...]:
        return self.read_view().review_records()

    def preview_files_before(self, checkpoint_number: int) -> RestorePreview:
        """File-only readiness; says nothing about conversation or authorization."""
        from quill.core.ai.checkpoint_preview import preview_files_before

        return preview_files_before(
            self._project,
            self._index,
            self._objects,
            checkpoint_number,
            open_turn=self._open is not None or self._anchor is not None,
        )

    def preview_restore_before(
        self, checkpoint_number: int, *, conversation_prepared: bool = False
    ) -> RestorePreview:
        """Validate a retained restore range without reading secrets or writing."""
        from quill.core.ai.checkpoint_preview import preview_restore_before

        return preview_restore_before(
            self._project,
            self._index,
            self._objects,
            checkpoint_number,
            open_turn=self._open is not None or self._anchor is not None,
            conversation_prepared=conversation_prepared,
        )

    # -- undo -------------------------------------------------------------------- #

    def last_turn(self) -> TurnRecord | None:
        turns = self.turns()
        return turns[-1] if turns else None

    def undo_last(self) -> UndoReport:
        """Put back everything the last recorded turn changed, or say why not."""
        if self._anchor is not None:
            return UndoReport(False, "Settle the current restore-bound turn first.")
        if self._open is not None:
            self.close_turn()
        turns = self.turns()
        if not turns:
            return UndoReport(False, "There is no agent turn to undo in this project.")
        turn = turns[-1]
        changed = turn.changed()
        edited: list[str] = []
        for rel in changed:
            path = self._project.root / rel
            if self._mark_now(path, turn.after.get(rel)) != turn.after.get(rel):
                edited.append(rel)
        if edited:
            names = ", ".join(edited[:3]) + (" and others" if len(edited) > 3 else "")
            verb = "has" if len(edited) == 1 else "have"
            return UndoReport(
                False,
                f"{names} {verb} changed since the agent's turn. Undo would lose your edits.",
                edited_since=tuple(edited),
            )
        restored: list[str] = []
        removed: list[str] = []
        kept: list[str] = []
        gone: list[str] = []
        for rel in changed:
            path = self._project.resolve(rel)
            digest = turn.before.get(rel)
            if digest is None:
                if turn.complete:
                    # The record names every file that existed, and this is
                    # not one of them: the turn made it.
                    path.unlink(missing_ok=True)
                    removed.append(rel)
                elif path.exists():
                    kept.append(rel)
                continue
            if not _is_copy(digest):
                # It was there before the turn, and there is no copy of how
                # it was. Deleting it is the one thing undo must never do.
                (kept if path.exists() else gone).append(rel)
                continue
            write_bytes_atomic(path, (self._objects / digest).read_bytes())
            restored.append(rel)
        self._hash_cache.clear()
        self._save(turns[:-1])
        return UndoReport(
            True,
            _undo_sentence(turn.number, restored, removed, kept, gone),
            tuple(restored),
            tuple(removed),
            kept=tuple(kept),
        )

    def before_text(self, turn: TurnRecord, rel: str) -> str:
        """A file as it was before *turn*, for the comparison the refusal offers."""
        digest = turn.before.get(rel)
        if digest is None or not _is_copy(digest):
            return ""
        return (self._objects / digest).read_bytes().decode("utf-8", errors="replace")

    @classmethod
    def _mark_now(cls, path: Path, expected: str | None) -> str | None:
        """The file's mark now, in the form *expected* was recorded in."""
        if expected is not None and not _is_copy(expected):
            try:
                stat = path.stat()
            except OSError:
                return None
            return f"{_UNCOPIED}{stat.st_size}:{stat.st_mtime_ns}"
        return cls._current_hash(path)

    @staticmethod
    def _current_hash(path: Path) -> str | None:
        try:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            return None


def _undo_sentence(
    number: int,
    restored: list[str],
    removed: list[str],
    kept: list[str] | None = None,
    gone: list[str] | None = None,
) -> str:
    parts: list[str] = []
    if restored:
        names = " and ".join(restored) if len(restored) <= 2 else f"{len(restored)} files"
        parts.append(
            f"{names} is back as it was" if len(restored) == 1 else f"{names} are back as they were"
        )
    if removed:
        names = " and ".join(removed) if len(removed) <= 2 else f"{len(removed)} new files"
        parts.append(f"removed {names}")
    body = "; ".join(parts) if parts else "nothing needed changing"
    sentence = f"Undid turn {number}. {body[0].upper()}{body[1:]}."
    if kept:
        names = " and ".join(kept) if len(kept) <= 2 else f"{len(kept)} files"
        verb = "was" if len(kept) == 1 else "were"
        it = "it is" if len(kept) == 1 else "they are"
        sentence += (
            f" {names} {verb} left as {it} now: QUILL has no copy from before the turn, "
            "and never deletes a file it cannot show the turn made."
        )
    if gone:
        names = " and ".join(gone) if len(gone) <= 2 else f"{len(gone)} files"
        verb = "was" if len(gone) == 1 else "were"
        sentence += (
            f" {names} {verb} removed during the turn and cannot be brought back: "
            "QUILL had no copy, because of the size or because it could not be read."
        )
    return sentence
