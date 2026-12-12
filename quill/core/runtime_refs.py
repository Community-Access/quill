"""Shared Python runtime reference counting -- who still needs each runtime.

The QuillVille suite shares ONE versioned Python runtime (embeddable CPython +
wxPython + the shared packages) instead of every app carrying its own copy (see
``docs/design/2026-07-21-quillville-installer-and-shared-runtime-program.md``,
Part A). This tracks which installed apps require each runtime *version*, so a
runtime is installed once, reused by every app pinned to it, and only becomes
removable when the last app that needs it is uninstalled.

It is the runtime twin of :mod:`quill.core.components` (which does the same for
ffmpeg/mpv/models/voices): same file-backed, wx-free, idempotent, never-crash
design, keyed by a runtime version string (e.g. ``"3.13.1"``) rather than a
component id. State lives in ``runtime.state.json`` in the shared data dir.

**Keyed by slot since release channels (2026-10).** An installer now registers
an app under its runtime *slot* -- ``3.13`` (Stable), ``3.13-beta`` or
``3.13-dev`` (``quill.core.updater.runtime_slots``) -- because a Beta runtime is
its own folder that must be removed when its last app leaves, without touching
Stable's. Keys written by older installers (``3.13.1``) belong to the Stable
slot: :func:`slot_of` says so, and :func:`slot_referenced` counts them, so an
uninstaller never removes a folder an older app still runs from.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from quill.core.file_lock import guarded_write
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

_FILE_NAME = "runtime.state.json"


def _state_path(data_dir: Path) -> Path:
    return data_dir / _FILE_NAME


def _load(data_dir: Path) -> dict[str, list[str]]:
    """The refs map: ``runtime_version -> sorted app_ids that require it``."""
    raw = read_json_strict(_state_path(data_dir), {"refs": {}})
    entries = raw.get("refs") if isinstance(raw, dict) else None
    if not isinstance(entries, dict):
        raise StoreUnreadableError(
            "Invalid runtime reference map. Keeping all slots.", damaged=True
        )
    refs: dict[str, list[str]] = {}
    for version, apps in entries.items():
        if (
            not version.strip()
            or not isinstance(apps, list)
            or any(not isinstance(app, str) or not app.strip() for app in apps)
        ):
            raise StoreUnreadableError(
                "Invalid runtime reference. Keeping all slots.", damaged=True
            )
        refs[version] = sorted(set(apps))
    return refs


def _save(data_dir: Path, refs: dict[str, list[str]]) -> None:
    # Drop versions with no remaining app so the file never accretes junk.
    clean = {version: apps for version, apps in refs.items() if apps}
    write_json_atomic(_state_path(data_dir), {"refs": clean})


def register(data_dir: Path, app_id: str, runtime_version: str) -> None:
    """Record that *app_id* currently runs on exactly *runtime_version*.

    Idempotent -- safe to call on every launch. This app's ref is added to
    *runtime_version* and removed from any other version it previously used, so
    the refs always reflect the app's live runtime (e.g. after an upgrade that
    moved it onto a newer CPython).
    """
    wanted = str(runtime_version)
    if not wanted.strip() or not app_id.strip():
        raise ValueError("Runtime and app identifiers are required")
    with guarded_write(_state_path(data_dir), require_lock=True, stale_after_s=60):
        refs = _load(data_dir)
        if app_id in refs.get(wanted, []) and not any(
            app_id in apps for key, apps in refs.items() if key != wanted
        ):
            return
        refs[wanted] = sorted({*refs.get(wanted, []), app_id})
        for version in list(refs):
            if version != wanted and app_id in refs[version]:
                refs[version] = [app for app in refs[version] if app != app_id]
        _save(data_dir, refs)


def register_running_app(app_id: str, runtime_version: str) -> None:
    """Register the running app's runtime version in the shared store.

    The one line an app calls at launch -- the ``app_data_dir()`` lookup and the
    never-crash guard live here. Best-effort: a bad data dir or read-only disk
    must never stop the app from starting.
    """
    try:
        from quill.core.paths import app_data_dir

        register(app_data_dir(), app_id, runtime_version)
    except Exception:  # noqa: BLE001 - registering refs must never block launch
        pass


def unregister(data_dir: Path, app_id: str, *, slot: str | None = None) -> bool:
    """Drop this app's refs. Only a verified last departure permits slot deletion.

    An older uninstaller can run after the same app has moved to another slot.
    Leave that newer registration intact. Missing evidence never means delete.
    """
    with guarded_write(_state_path(data_dir), require_lock=True, stale_after_s=60):
        refs = _load(data_dir)
        changed = False
        for version, apps in refs.items():
            if slot is not None and slot_of(version) != slot_of(slot):
                continue
            if app_id in apps:
                refs[version] = [app for app in apps if app != app_id]
                changed = True
        if not changed:
            return False
        _save(data_dir, refs)
        return slot is not None and not any(
            apps and slot_of(version) == slot_of(slot) for version, apps in refs.items()
        )


def all_refs(data_dir: Path) -> dict[str, list[str]]:
    """Every runtime version and the installed apps on it (a copy)."""
    return _load(data_dir)


def apps_requiring(data_dir: Path, runtime_version: str) -> list[str]:
    """The installed apps that still run on *runtime_version* (sorted)."""
    return _load(data_dir).get(str(runtime_version), [])


def is_referenced(data_dir: Path, runtime_version: str) -> bool:
    """True while at least one installed app still needs *runtime_version*."""
    return bool(apps_requiring(data_dir, runtime_version))


def slot_of(key: str) -> str:
    """The slot a refs key belongs to: ``3.13.1`` -> ``3.13``; ``3.13-beta`` stays."""
    text = str(key).strip()
    if "-" in text:
        return text
    parts = text.split(".")
    return ".".join(parts[:2]) if len(parts) >= 2 else text


def slot_referenced(data_dir: Path, slot_or_version: str) -> bool:
    """True while any installed app runs from the slot *slot_or_version* names."""
    wanted = slot_of(slot_or_version)
    return any(apps and slot_of(key) == wanted for key, apps in _load(data_dir).items())


def unreferenced(data_dir: Path, candidates: Iterable[str]) -> list[str]:
    """Of *candidates*, the runtime versions no installed app needs -- removable."""
    refs = _load(data_dir)
    return sorted(
        version for version in {str(candidate) for candidate in candidates} if not refs.get(version)
    )
