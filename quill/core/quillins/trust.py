"""Quillin trust rules shared by the editor and the companion-app host (#2490).

Three things the loader and both hosts must agree on:

* a worker gets the capabilities its **stored grants** allow, never more than
  its manifest declares (:func:`effective_granted_capabilities`);
* a user-folder Quillin may not claim the id of one QUILL ships: it is refused,
  so it can never take over the shipped Quillin's folder or its exemption from
  the third-party lock (:func:`collision_errors`, :func:`index_installed_by_id`);
* installing over an existing copy copies first and swaps after, so a failed
  copy leaves the working version in place (:func:`copy_then_swap`).

No ``wx``; imports nothing from the loader, which imports this module.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import uuid
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from quill.core.quillins.model import CONSENT_GATED_CAPABILITIES, ExtensionManifest

_log = logging.getLogger(__name__)

#: Shown under Problems in the Quillins Manager. Logged, never announced: the
#: Manager is where the user goes to find out why a Quillin is missing (GATE-13).
BUNDLED_ID_COLLISION_ERROR = (
    "This Quillin uses the same name as one built into QUILL, so it was not loaded"
)


class _HasId(Protocol):
    @property
    def id(self) -> str: ...


def effective_granted_capabilities(
    manifest: ExtensionManifest, stored: tuple[str, ...]
) -> tuple[str, ...]:
    """The capabilities a Quillin's worker may use: its stored grants, within its manifest.

    A grant the manifest no longer declares is dropped. Consent-gated
    capabilities (``fs.*``, ``net``, core settings writes) the manifest declares
    are kept even without a stored grant, because each use is asked at run time
    by the consent prompt -- the bundled pre-grant leaves them out for exactly
    that reason, and withholding them here would turn every prompt into a refusal.
    """

    allowed = set(stored) | CONSENT_GATED_CAPABILITIES
    return tuple(cap for cap in dict.fromkeys(manifest.capabilities) if cap in allowed)


def bundled_ids(directory_root: Path) -> frozenset[str]:
    """Every id a bundled Quillin under ``directory_root`` claims, whatever its targets."""

    if not directory_root.is_dir():
        return frozenset()
    ids: set[str] = set()
    for child in directory_root.iterdir():
        try:
            raw = json.loads((child / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(raw, dict) and isinstance(raw.get("id"), str):
            ids.add(raw["id"])
    return frozenset(ids)


def collision_errors(
    extension_id: str, directory: Path, shipped: frozenset[str]
) -> tuple[str, ...]:
    """The refusal for a user-folder Quillin that claims a bundled id, else nothing."""

    if extension_id not in shipped:
        return ()
    _log.warning("Quillin in %s claims bundled id %r; not loaded", directory, extension_id)
    return (BUNDLED_ID_COLLISION_ERROR,)


def index_installed_by_id[E: _HasId](items: Iterable[E]) -> dict[str, E]:
    """Map id -> entry, keeping the *first* entry for an id.

    Both hosts list bundled Quillins first, so a user-folder Quillin with a
    bundled id can never replace the bundled entry's folder.
    """

    index: dict[str, E] = {}
    for item in items:
        index.setdefault(item.id, item)
    return index


def copy_then_swap(source_dir: Path, dest: Path) -> None:
    """Copy ``source_dir`` beside ``dest``, then swap it in for any existing copy.

    Dot names keep both temporary folders out of discovery.
    """

    token = uuid.uuid4().hex
    staging = dest.parent / f".{dest.name}.new-{token}"
    try:
        shutil.copytree(source_dir, staging)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    retired: Path | None = None
    if dest.exists():
        retired = dest.parent / f".{dest.name}.old-{token}"
        os.replace(dest, retired)
    try:
        os.replace(staging, dest)
    except BaseException:
        if retired is not None:
            os.replace(retired, dest)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if retired is not None:
        shutil.rmtree(retired, ignore_errors=True)
