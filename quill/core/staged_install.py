"""Install a tool folder all-or-nothing: extract beside it, then swap it in.

The managed-tool installers (FFmpeg, Piper) used to extract straight into the
folder the resolver searches. A damaged member, a full disk or a refused
archive part-way through left a half-written install -- and had already
overwritten the working copy the user had before (#4699 D116).

The shape here is the one every such installer should share:

1. :func:`new_staging_dir` makes an empty, hidden sibling of the install
   folder (same volume, so the final rename is one ``os.replace``);
2. the caller extracts and validates *into that staging folder only*;
3. :func:`promote_staged_dir` moves the previous install aside, renames the
   staging folder into place, and only then deletes the previous copy. If the
   rename fails, the previous install is put back.

On any failure before promotion the caller calls :func:`discard_staging_dir`
and the last known-good install is exactly as it was. wx-free.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import uuid
from pathlib import Path

__all__ = ["discard_staging_dir", "new_staging_dir", "promote_staged_dir"]


def _staging_prefix(dest: Path) -> str:
    return f".{dest.name}.staging-"


def new_staging_dir(dest: Path) -> Path:
    """An empty staging folder beside *dest* (created; its parent too).

    Leftover staging folders from an install that was killed part-way are
    removed first: they never held a promoted install, so nothing is lost.
    """
    parent = dest.parent
    parent.mkdir(parents=True, exist_ok=True)
    prefix = _staging_prefix(dest)
    try:
        leftovers = [p for p in parent.iterdir() if p.name.startswith(prefix)]
    except OSError:
        leftovers = []
    for stale in leftovers:
        shutil.rmtree(stale, ignore_errors=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))


def discard_staging_dir(staging: Path) -> None:
    """Remove a staging folder that will not be promoted (best effort)."""
    shutil.rmtree(staging, ignore_errors=True)


def promote_staged_dir(staging: Path, dest: Path) -> None:
    """Replace *dest* with the complete, validated *staging* folder.

    Raises :class:`OSError` if the swap cannot be made; *dest* then still holds
    the previous install (or does not exist, if there was none), and *staging*
    is left for the caller to discard.
    """
    previous: Path | None = None
    if dest.exists():
        previous = dest.with_name(f".{dest.name}.previous-{uuid.uuid4().hex[:8]}")
        os.replace(dest, previous)
    try:
        os.replace(staging, dest)
    except OSError:
        if previous is not None:
            os.replace(previous, dest)
        raise
    if previous is not None:
        shutil.rmtree(previous, ignore_errors=True)
