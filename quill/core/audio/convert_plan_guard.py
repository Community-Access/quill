"""Keep a conversion from planning its own previous outputs as inputs (#2954)."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path


def prior_output_root(entry: Path, dest_dir: Path, *, recurse: bool) -> Path | None:
    """The destination folder to skip while expanding *entry*, or ``None``.

    When the destination lives inside a folder converted recursively, the folder
    scan finds the last run's outputs and converts them again, and again on
    every re-run.  The destination is skipped only in that case: converting a
    folder into itself (``dest == entry``) is the user's explicit choice.
    """
    if not recurse:
        return None
    try:
        dest = dest_dir.resolve()
        if entry.is_dir() and entry.resolve() != dest:
            return dest
    except OSError:
        return None
    return None


def queue_from_paths(paths: Iterable[Path]) -> list[tuple[Path, Path | None]]:
    """Build a plan_jobs queue from bare paths (files as-is, folders as roots)."""
    return [(p, p if p.is_dir() else None) for p in paths]
