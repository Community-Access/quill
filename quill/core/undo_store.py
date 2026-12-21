"""The editor's undo history: in memory only, newest 200 steps per document.

Undo text is never written to disk (#4713 Row 30, Jeff's decision): the history
holds full copies of what you typed, and a copy on disk outlives the document it
came from. Earlier builds saved it to ``undo/<hash>.json`` in the data folder;
:func:`purge_legacy_undo_file` removes any such file left behind.
"""

from __future__ import annotations

from hashlib import sha1
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.retention_limits import MAX_UNDO_STEPS

#: Snapshots held for MAX_UNDO_STEPS steps: n steps back needs n + 1 states (the
#: current text and the n before it).
MAX_SNAPSHOTS = MAX_UNDO_STEPS + 1

#: Safety ceiling on total characters held for one document's history. The step
#: count is the policy; this only stops 200 copies of a very large file from
#: exhausting memory, and degrades by keeping fewer steps.
MAX_HISTORY_CHARS = 100_000_000


def bound_history(
    history: list[str], limit: int = MAX_SNAPSHOTS, max_chars: int = MAX_HISTORY_CHARS
) -> list[str]:
    """The newest snapshots that fit in both budgets, oldest first.

    Always returns at least the newest snapshot when there is one, even if that
    single snapshot is larger than *max_chars*: a history of nothing would mean
    Ctrl+Z does nothing at all, which is a worse answer than one large entry.
    """
    bounded = history[-max(limit, 1) :]
    if not bounded:
        return []
    kept: list[str] = []
    total = 0
    for snapshot in reversed(bounded):
        if kept and total + len(snapshot) > max_chars:
            break
        kept.append(snapshot)
        total += len(snapshot)
    kept.reverse()
    return kept


def reanchor(history: list[str], index: int) -> tuple[list[str], int]:
    """Bound *history* and report where *index* now points.

    The bound drops snapshots from the **front**, so a cursor into the list
    moves by however many went; getting that wrong would make the next Ctrl+Z
    restore text from somewhere else in the history.
    """
    bounded = bound_history(history)
    return bounded, max(0, index - (len(history) - len(bounded)))


def purge_legacy_undo_file(path: Path) -> None:
    """Delete the on-disk undo history an earlier build wrote for *path*."""
    target = _legacy_undo_path(path)
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass  # a locked leftover is disk waste, not a failure


def _legacy_undo_path(path: Path) -> Path:
    digest = sha1(str(path.resolve()).encode("utf-8")).hexdigest()
    return app_data_dir() / "undo" / f"{digest}.json"
