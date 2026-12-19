"""Delete OCR Temporary Files: what may go, and an honest count of what went (#4699 D130).

The command used to ``rmtree`` everything in the app-data ``ocr_jobs`` folder
with no confirmation, including a job a conversion was still writing, and
announced every attempt as deleted even when Windows refused one. This module
plans the deletion (leaving anything touched in the last few minutes, which
may belong to a conversion still running) and reports removed and failed
items separately, so the UI can confirm first and then say what happened.
wx-free.
"""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "ACTIVE_WINDOW_SECONDS",
    "CleanupPlan",
    "CleanupResult",
    "delete_planned",
    "plan_cleanup",
]

#: An item changed this recently may belong to a conversion still running.
ACTIVE_WINDOW_SECONDS = 15 * 60


@dataclass(slots=True)
class CleanupPlan:
    deletable: list[Path] = field(default_factory=list)
    kept_active: list[Path] = field(default_factory=list)


@dataclass(slots=True)
class CleanupResult:
    removed: int = 0
    failed: list[str] = field(default_factory=list)


def _newest_change(path: Path) -> float:
    """The latest modification time of *path* and, for a folder, anything in it."""
    newest = path.lstat().st_mtime
    if path.is_dir() and not path.is_symlink():
        for child in path.rglob("*"):
            try:
                newest = max(newest, child.lstat().st_mtime)
            except OSError:
                continue
    return newest


def plan_cleanup(jobs_dir: Path, *, now: float | None = None) -> CleanupPlan:
    """Split *jobs_dir*'s entries into deletable leftovers and possibly-active jobs."""
    plan = CleanupPlan()
    try:
        entries = sorted(jobs_dir.iterdir())
    except OSError:
        return plan
    cutoff = (time.time() if now is None else now) - ACTIVE_WINDOW_SECONDS
    for entry in entries:
        try:
            recent = _newest_change(entry) >= cutoff
        except OSError:
            recent = True  # cannot tell: leave it rather than guess
        (plan.kept_active if recent else plan.deletable).append(entry)
    return plan


def delete_planned(plan: CleanupPlan) -> CleanupResult:
    """Delete the plan's deletable entries; never follow a link out of the folder."""
    result = CleanupResult()
    for entry in plan.deletable:
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
            result.removed += 1
        except OSError:
            result.failed.append(entry.name)
    return result
