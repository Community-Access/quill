"""QuillVille's own preferences.

Small on purpose (``quillville-hub.md`` section 8):

* ``check_automatically`` -- Options > Check for Updates Automatically. **On**
  by default: the background check reads the catalogue and the releases
  listing, nothing about the person is sent, and the tray says once when
  updates are found.
* ``check_interval_hours`` -- how often that check runs, 12 by default, held
  between 1 and 168.
* ``install_automatically`` -- Options > Install Updates Automatically. **Off**
  by default: with it on, updates are installed for apps that are not running.
* ``seen_app_keys`` -- the apps this person has seen in the list, so an app
  only a newer catalogue knows is marked **New** until it has been seen once.
* ``last_checked`` -- when the list was last checked (ISO-8601, UTC), for the
  status bar; "" when never.
* ``welcome_shown`` -- the welcome (``qv.md`` 1a) has run once, finished or
  skipped; Help > Welcome Again runs it again whatever this says.
* ``default_edition`` -- the welcome's "installed or portable?": ``installed``,
  ``portable``, or "" for "the same as QuillVille's own edition".
* ``portable_folder`` -- where portable apps go; "" is beside QuillVille's own
  folder (the only place a portable QuillVille ever puts them).
* ``app_editions`` -- one app's own edition, set by Install with Installer or
  Install as Portable, over ``default_edition``.
* ``default_channel`` -- the welcome's Stable or Beta: ``beta`` puts each app
  QuillVille installs on Beta, unless that app already has a channel of its own.
* ``show_status_bar`` -- View > Status Bar. **On** by default.

Persisted with the atomic write, stamped with a schema version; a file from a
newer build is read and never written back (the template is
:mod:`quill.core.transcribe.settings`). wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "DEFAULT_INTERVAL_HOURS",
    "EDITIONS",
    "SCHEMA_VERSION",
    "SETTINGS_FILE",
    "QuillVilleSettings",
    "load_settings",
    "mark_seen",
    "new_app_keys",
    "save_settings",
    "settings_path",
]

SETTINGS_FILE = "quillville.json"
#: Bumped when a field changes meaning, never merely when one is added.
SCHEMA_VERSION = 1
DEFAULT_INTERVAL_HOURS = 12
_MIN_INTERVAL_HOURS = 1
_MAX_INTERVAL_HOURS = 168
#: The two editions an app can be installed as.
EDITIONS = ("installed", "portable")
_CHANNELS = ("stable", "beta")


@dataclass(slots=True)
class QuillVilleSettings:
    check_automatically: bool = True
    check_interval_hours: int = DEFAULT_INTERVAL_HOURS
    install_automatically: bool = False
    seen_app_keys: list[str] = field(default_factory=list)
    last_checked: str = ""
    welcome_shown: bool = False
    default_edition: str = ""
    portable_folder: str = ""
    app_editions: dict[str, str] = field(default_factory=dict)
    default_channel: str = "stable"
    show_status_bar: bool = True
    #: Set when the file came from a newer build: read, never written back.
    read_only: bool = False


def settings_path(data_dir: Path) -> Path:
    return data_dir / SETTINGS_FILE


def _interval(value: object) -> int:
    try:
        hours = int(str(value))
    except (TypeError, ValueError):
        return DEFAULT_INTERVAL_HOURS
    return min(max(hours, _MIN_INTERVAL_HOURS), _MAX_INTERVAL_HOURS)


def load_settings(data_dir: Path) -> QuillVilleSettings:
    """The saved settings, each field checked and defaulted on its own."""
    from quill.core.storage import read_json

    raw = read_json(settings_path(data_dir), default={})
    settings = QuillVilleSettings()
    if not isinstance(raw, dict):
        return settings
    check = raw.get("check_automatically", True)
    settings.check_automatically = check if isinstance(check, bool) else True
    settings.check_interval_hours = _interval(
        raw.get("check_interval_hours", DEFAULT_INTERVAL_HOURS)
    )
    install = raw.get("install_automatically", False)
    settings.install_automatically = install if isinstance(install, bool) else False
    seen = raw.get("seen_app_keys", [])
    if isinstance(seen, list):
        settings.seen_app_keys = sorted({
            str(key) for key in seen if isinstance(key, str) and key.isalnum()
        })
    last = raw.get("last_checked", "")
    settings.last_checked = last.strip() if isinstance(last, str) else ""
    shown = raw.get("welcome_shown", False)
    settings.welcome_shown = shown if isinstance(shown, bool) else False
    edition = raw.get("default_edition", "")
    settings.default_edition = edition if edition in EDITIONS else ""
    folder = raw.get("portable_folder", "")
    settings.portable_folder = folder.strip() if isinstance(folder, str) else ""
    editions = raw.get("app_editions", {})
    if isinstance(editions, dict):
        settings.app_editions = {
            str(key): value
            for key, value in editions.items()
            if isinstance(key, str) and key.isalnum() and value in EDITIONS
        }
    channel = raw.get("default_channel", "stable")
    settings.default_channel = channel if channel in _CHANNELS else "stable"
    shown_bar = raw.get("show_status_bar", True)
    settings.show_status_bar = shown_bar if isinstance(shown_bar, bool) else True
    try:
        version = int(raw.get("schema_version", SCHEMA_VERSION) or SCHEMA_VERSION)
    except (TypeError, ValueError):
        version = SCHEMA_VERSION
    settings.read_only = version > SCHEMA_VERSION
    return settings


def save_settings(data_dir: Path, settings: QuillVilleSettings) -> None:
    """Persist, stamped with the schema version. A failed write is reported and re-raised."""
    from quill.core import storage
    from quill.core.persistence_outcome import guarded_write

    if settings.read_only:
        return
    path = settings_path(data_dir)
    guarded_write(
        "QuillVille's settings",
        path,
        lambda: storage.write_json_atomic(
            path,
            {
                "schema_version": SCHEMA_VERSION,
                "check_automatically": settings.check_automatically,
                "check_interval_hours": _interval(settings.check_interval_hours),
                "install_automatically": settings.install_automatically,
                "seen_app_keys": sorted(set(settings.seen_app_keys)),
                "last_checked": settings.last_checked,
                "welcome_shown": settings.welcome_shown,
                "default_edition": settings.default_edition,
                "portable_folder": settings.portable_folder,
                "app_editions": dict(sorted(settings.app_editions.items())),
                "default_channel": settings.default_channel,
                "show_status_bar": settings.show_status_bar,
            },
        ),
    )


def new_app_keys(settings: QuillVilleSettings, remote_only: frozenset[str]) -> frozenset[str]:
    """The apps to mark New: known only to the remote catalogue and not yet seen."""
    return frozenset(remote_only - set(settings.seen_app_keys))


def mark_seen(settings: QuillVilleSettings, keys: frozenset[str] | set[str]) -> bool:
    """Remember *keys* as seen; True when anything changed (so the caller saves)."""
    before = set(settings.seen_app_keys)
    after = before | set(keys)
    if after == before:
        return False
    settings.seen_app_keys = sorted(after)
    return True
