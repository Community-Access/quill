"""Per-Quillin namespaced settings storage.

Each Quillin receives an isolated JSON store at::

    %APPDATA%\\Quill\\quillin_settings\\<quillin-id>.json

Writes are atomic (temp-file + os.replace). Reads return a shallow copy so
callers cannot mutate the in-memory cache. The store survives app restarts and
is kept even when a Quillin is disabled; only an explicit delete call or an
uninstall that chooses "Delete settings" removes it.

This module imports no ``wx`` and no platform code so it can be used from
``quill/core`` and from Quillin host code without import cycles.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from quill.core.file_lock import guarded_write
from quill.core.paths import app_data_dir
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

_ID_PATTERN = re.compile(r"^[a-z0-9]+([._-][a-z0-9]+)*$")
_SETTINGS_SUBDIR = "quillin_settings"


def _settings_dir() -> Path:
    return app_data_dir() / _SETTINGS_SUBDIR


def _settings_path(quillin_id: str) -> Path:
    if not _ID_PATTERN.match(quillin_id):
        raise ValueError(f"Invalid Quillin id: {quillin_id!r}")
    return _settings_dir() / f"{quillin_id}.json"


def _read(path: Path) -> tuple[dict[str, object], dict[str, object]]:
    """Retain envelope metadata and distinguish a missing store from damage."""
    data = read_json_strict(path, {})
    if isinstance(data, dict):
        if "schema_version" not in data:
            return {"schema_version": 1}, data
        values = data.get("settings")
        if isinstance(values, dict):
            return data, values
    raise StoreUnreadableError(
        f"{path.name} has an invalid settings format and was left unchanged.", damaged=True
    )


def load_settings(quillin_id: str) -> dict[str, object]:
    """A read-only lookup can fall back to defaults even when a save cannot."""
    try:
        return _read(_settings_path(quillin_id))[1]
    except StoreUnreadableError:
        return {}


@contextmanager
def _edit(quillin_id: str, *, always_write: bool = True) -> Iterator[dict[str, object]]:
    path = _settings_path(quillin_id)
    with guarded_write(path, require_lock=True):
        envelope, values = _read(path)
        if envelope["schema_version"] != 1:
            raise StoreUnreadableError(
                f"{path.name} uses an unsupported version and was left unchanged."
            )
        before = values.copy() if not always_write else None
        yield values
        if before != values:
            envelope["settings"] = values
            write_json_atomic(path, envelope)


def get_setting(quillin_id: str, key: str, default: object = None) -> object:
    """Return the stored value for *key* in *quillin_id*'s settings, or *default*."""
    return load_settings(quillin_id).get(key, default)


def save_settings(quillin_id: str, settings: dict[str, object]) -> None:
    """Atomically persist *settings* for *quillin_id*, replacing all prior data."""
    with _edit(quillin_id) as current:
        current.clear()
        current.update(copy.deepcopy(settings))


def set_setting(quillin_id: str, key: str, value: object) -> None:
    """Update a single *key* in *quillin_id*'s settings store."""
    with _edit(quillin_id) as current:
        current[key] = value


def reset_setting(quillin_id: str, key: str, default: object = None) -> None:
    """Reset *key* to *default* (removes the key if *default* is None)."""
    with _edit(quillin_id) as current:
        if default is None:
            current.pop(key, None)
        else:
            current[key] = default


def reset_all_settings(quillin_id: str) -> None:
    """Delete all stored settings for *quillin_id* (equivalent to the manifest defaults)."""
    path = _settings_path(quillin_id)
    if path.is_file():
        path.unlink()


def delete_settings_file(quillin_id: str) -> bool:
    """Remove the settings file entirely. Returns True if a file was deleted."""
    path = _settings_path(quillin_id)
    if path.is_file():
        path.unlink()
        return True
    return False


def apply_defaults(quillin_id: str, manifest_defaults: dict[str, object]) -> None:
    """Write *manifest_defaults* for any key not yet present in the stored settings.

    Called once when a Quillin is first loaded so fresh installs start with
    manifest-declared defaults without overwriting values the user has already changed.
    """
    if manifest_defaults:
        with _edit(quillin_id, always_write=False) as current:
            for key, value in manifest_defaults.items():
                if key not in current:
                    current[key] = copy.deepcopy(value)


def settings_path_for(quillin_id: str) -> Path:
    """Return the Path where *quillin_id*'s settings are stored (may not exist yet)."""
    return _settings_path(quillin_id)
