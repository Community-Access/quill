"""Install an engine pack beside the live one, then swap it in (review #3322).

pip used to install ``--upgrade --target`` straight into the live pack folder,
which :func:`~quill.core.speech.engine_install.activate_engine_packs` has
already put on ``sys.path``. A dropped network, the 30-minute timeout, or a
DLL the running app holds open stopped pip half way, with part of the tree
replaced and nothing to restore; the pack still "found" its module, so the
next start imported a mixed-version tree.

Now pip writes into a fresh sibling folder (``<pack>.new``). Only when it
succeeded and the module is really there is the staged folder marked complete
and swapped in: the old pack is renamed aside, the new one renamed into
place, and the old one deleted -- or put back if the second rename failed. A
pack this process holds open cannot be renamed on Windows; then the verified
update waits beside it and takes its place at the next start
(:func:`settle_staged_packs`). A failed or interrupted install never touches
the working pack, and an unfinished staging folder is only ever deleted.
"""

from __future__ import annotations

import importlib.machinery
import logging
import os
import shutil
from collections.abc import Iterable
from pathlib import Path

from quill.core.speech.engine_install import EngineInstallError

_LOG = logging.getLogger(__name__)

#: Written into a staging folder once its install verified; a staging folder
#: without it is an interrupted install and is only ever deleted.
STAGED_COMPLETE = ".quill-staged-complete"


class EnginePackUpdatePending(EngineInstallError):
    """The new pack is installed and verified, but the old one is in use."""

    code = "QUILL-SPEECH-ENGINE-UPDATE-PENDING"


def staging_dir(dest: Path) -> Path:
    return dest.with_name(dest.name + ".new")


def retired_dir(dest: Path) -> Path:
    return dest.with_name(dest.name + ".old")


def _discard(folder: Path) -> None:
    shutil.rmtree(folder, ignore_errors=True)


def begin_staging(dest: Path) -> Path:
    """A fresh, empty sibling folder for pip to install into; returns it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    staging = staging_dir(dest)
    _discard(staging)
    staging.mkdir(parents=True)
    return staging


def promote(dest: Path, module: str) -> None:
    """Verify the staged install of *module*, then swap it in for *dest*.

    Raises :class:`EngineInstallError` when the staged folder does not hold
    the module (the previous pack is unchanged), and
    :class:`EnginePackUpdatePending` when the previous pack is in use.
    """
    staging = staging_dir(dest)
    if importlib.machinery.PathFinder.find_spec(module, [str(staging)]) is None:
        _discard(staging)
        raise EngineInstallError(
            f"The download finished but {module} is not in it. The previous version, "
            "if any, is unchanged."
        )
    try:
        (staging / STAGED_COMPLETE).write_text("ok", encoding="utf-8")
        swap_in(staging, dest)
    except OSError as exc:
        if not (staging / STAGED_COMPLETE).is_file():
            _discard(staging)
            raise EngineInstallError(f"Could not finish the install: {exc}") from exc
        _LOG.warning("Engine pack %s is in use; the update waits for a restart: %s", dest, exc)
        raise EnginePackUpdatePending(
            "The update is downloaded and checked. It takes effect the next time the "
            "app starts; the current version keeps working until then."
        ) from exc


def swap_in(staging: Path, dest: Path) -> None:
    """Replace *dest* with *staging*; *dest* survives any failure unchanged."""
    retired = retired_dir(dest)
    _discard(retired)
    had_old = dest.exists()
    if had_old:
        os.replace(dest, retired)
    try:
        os.replace(staging, dest)
    except OSError:
        if had_old:
            os.replace(retired, dest)
        raise
    (dest / STAGED_COMPLETE).unlink(missing_ok=True)
    _discard(retired)  # best effort: a file still mapped is cleared next start


def settle_staged_packs(packs: Iterable[Path]) -> None:
    """At startup: promote verified updates that waited, drop interrupted ones."""
    for pack in packs:
        staging = staging_dir(pack)
        try:
            if not staging.is_dir():
                _discard(retired_dir(pack))
            elif not (staging / STAGED_COMPLETE).is_file():
                _discard(staging)
            else:
                swap_in(staging, pack)
        except OSError:
            _LOG.warning("Could not promote the waiting update for %s", pack, exc_info=True)
