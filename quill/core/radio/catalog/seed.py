"""The bundled seed: a complete catalog before the first network request.

The release build ships ``seed.db.xz`` plus a manifest inside the package
(both editions - installer and portable; Jeff, 2026-08-15). On first run, or
after an app update whose seed is newer than the profile catalog's lineage,
the seed is verified against its SHA-256 and imported as a fresh generation.
The next live refresh replays any newer deltas - correct precisely because
the catalog is derived data.

An absent or damaged seed is never fatal and never silent-fatal either: the
app raises :class:`SeedMissingError` to its caller, which degrades to live
browsing and lets the first refresh build the catalog from the network
instead. A dev checkout without a seed therefore behaves like 3.0.0 until
the first refresh completes - and then it has a catalog anyway.
"""

from __future__ import annotations

import hashlib
import json
import lzma
import sqlite3
import time
from pathlib import Path

from quill.core.radio.catalog import SeedMissingError
from quill.core.radio.catalog.store import SCHEMA_VERSION, CatalogStore, current_generation

SEED_NAME = "seed.db.xz"
MANIFEST_NAME = "seed-manifest.json"


def seed_dir() -> Path:
    """Where the packaged seed lives: ``quill/data/radio-catalog``."""
    return Path(__file__).resolve().parents[3] / "data" / "radio-catalog"


def seed_version(directory: Path | None = None) -> str:
    """The shipped seed's build stamp, or "" when no seed is packaged."""
    root = directory if directory is not None else seed_dir()
    try:
        manifest = json.loads((root / MANIFEST_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(manifest.get("built_at", ""))


def import_seed(store: CatalogStore, *, directory: Path | None = None, force: bool = False) -> bool:
    """Install the packaged seed as a new generation, verifying its hash.

    Returns True when a generation was imported, False when the profile
    catalog is already at (or past) the shipped seed's lineage. Raises
    :class:`SeedMissingError` when no usable seed is packaged.
    """
    root = directory if directory is not None else seed_dir()
    packed = root / SEED_NAME
    manifest_path = root / MANIFEST_NAME
    if not packed.is_file() or not manifest_path.is_file():
        raise SeedMissingError("No station catalog seed is packaged with this build.")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError) as error:
        raise SeedMissingError("The seed manifest could not be read.") from error
    if not isinstance(manifest, dict):
        raise SeedMissingError("The seed manifest is invalid.")
    expected = str(manifest.get("sha256", ""))
    built_at = str(manifest.get("built_at", ""))
    if not expected or not built_at:
        raise SeedMissingError("The seed manifest is incomplete.")

    if not force and store.exists():
        try:
            have = store.meta("seed_version")
        except Exception:  # noqa: BLE001 - a corrupt store means import anyway
            have = ""
        if have >= built_at:
            return False

    data = packed.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        # A mismatched seed is a truncated or tampered install; importing it
        # would put unverified data in front of the listener.
        raise SeedMissingError("The packaged seed failed its integrity check.")
    try:
        raw = lzma.decompress(data)
    except lzma.LZMAError as error:
        raise SeedMissingError("The packaged seed could not be unpacked.") from error

    store.root.mkdir(parents=True, exist_ok=True)
    next_gen = (current_generation(store.root) or 0) + 1
    target = store.root / f"catalog.{next_gen}.db"
    tmp = target.with_suffix(".db.importing")
    try:
        tmp.write_bytes(raw)
        _prepare(tmp, built_at)
        tmp.replace(target)
        store._commit_generation(next_gen)
    finally:
        tmp.unlink(missing_ok=True)
    return True


def _prepare(path: Path, built_at: str) -> None:
    """Validate and stamp the candidate before moving CURRENT, even on rebuild."""
    con = sqlite3.connect(path)
    try:
        try:
            version = con.execute(
                "SELECT value FROM catalog_meta WHERE key='schema_version'"
            ).fetchone()
            if version != (str(SCHEMA_VERSION),) or con.execute(
                "PRAGMA quick_check"
            ).fetchone() != ("ok",):
                raise SeedMissingError("The packaged catalog is incompatible or damaged.")
        except sqlite3.DatabaseError as error:
            raise SeedMissingError("The packaged catalog cannot be read.") from error
        con.execute(
            "INSERT OR REPLACE INTO catalog_meta(key, value) VALUES ('seed_version', ?)",
            (built_at,),
        )
        con.execute(
            "INSERT OR REPLACE INTO catalog_meta(key, value) VALUES ('imported_at', ?)",
            (f"{time.time():.0f}",),
        )
        con.commit()
    finally:
        con.close()


def rebuild_from_seed(store: CatalogStore) -> None:
    """Replace the catalog only after verifying a fresh copy of the shipped seed."""
    import_seed(store, force=True)
