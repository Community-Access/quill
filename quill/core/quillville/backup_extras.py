"""The parts of a family backup that are not settings files: where, who, what is left.

Three questions the engine (:mod:`quill.core.quillville.backup`) asks and
answers here, so its own module stays about reading and writing the zip:

* **Where is each data folder on this computer?** (:func:`location_dir`) --
  the inventory's ``location`` names, resolved the way each app resolves them.
* **Which accounts will the person sign in to again?** (:func:`accounts_in`) --
  read from the account lists that *do* travel (a Mastodon handle, a WordPress
  site's name, a GitHub login), never from a secret: the names are in the
  settings, the passwords and tokens are in the Windows credential store and stay
  behind. The backup's manifest carries the list, so the restore can say it.
* **What big things did the person make that a backup leaves out?**
  (:func:`left_out`) -- recordings, downloaded episodes, captures, document
  backups: named with their folder and size, so they can be copied by hand.

wx-free and strict-typed; nothing here raises.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

__all__ = [
    "ACCOUNT_LISTS",
    "SECRET_MARKERS",
    "AccountList",
    "LeftOut",
    "accounts_in",
    "app_name",
    "left_out",
    "location_dir",
    "secret_markers_present",
]


_OWN_FOLDERS = {
    "scan": "QUILL Scan",
    "beacon": "QuillBeacon",
    "social": "QuillSocial",
    "capture": "QUILL Capture",
}


def location_dir(location: str) -> Path | None:
    """The folder an inventory *location* names on this computer, or None.

    Never creates a folder: a backup on a computer that has never run QUILL
    Lite must not leave a QuillLite folder behind.
    """
    try:
        from quill.core.data_location_companions import dev_override_active

        if dev_override_active() and location in _OWN_FOLDERS:
            # A developer's (and the test suite's) QUILL_DATA_DIR keeps every
            # app's own folder inside it too, so a backup or a restore run there
            # never reads or writes this computer's real Scan or Beacon folder.
            from quill.core.paths import app_data_dir

            return app_data_dir() / _OWN_FOLDERS[location]
        if location == "shared":
            from quill.core.paths import family_data_dir

            return family_data_dir()
        if location == "capture":
            from quill.core.capture_paths import capture_data_dir

            return capture_data_dir()
        if location == "lite":
            from quill.core.lite.paths import data_file

            return data_file("settings.json").parent
        if location == "scan":
            from quill.io.scanning.scan_paths import config_dir

            return config_dir()
        if location == "dictation":
            from quill.core.windows_dictation.family_store import family_dictation_dir

            return family_dictation_dir()
        if location in ("beacon", "social"):
            from quill.core import release_catalog

            return release_catalog.data_dir(location)
    except Exception:  # noqa: BLE001 - a folder that cannot be found is skipped
        return None
    return None


def app_name(key: str) -> str:
    """How the family names the app *key* aloud."""
    if key == "family":
        return "Shared family settings"
    try:
        from quill.core import release_catalog

        return release_catalog.product(key).name
    except Exception:  # noqa: BLE001 - an unknown key is said as it is
        return key


# -- accounts ------------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class AccountList:
    """A settings file that lists accounts whose passwords stay on the old computer."""

    #: ``<location>/<file>`` as the backup holds it (``shared/mastodon-accounts.json``).
    path: str
    service: str
    #: The keys a list of accounts may sit under; ``""`` for a top-level list.
    lists: tuple[str, ...]
    #: The first of these an account has is the name it is said by.
    names: tuple[str, ...]


ACCOUNT_LISTS: tuple[AccountList, ...] = (
    AccountList(
        "shared/mastodon-accounts.json",
        "Mastodon",
        ("accounts",),
        ("handle", "nickname", "instance_url"),
    ),
    AccountList("shared/wordpress-sites.json", "WordPress", ("sites",), ("name", "site_url")),
    AccountList("shared/github-accounts.json", "GitHub", ("accounts",), ("login",)),
    AccountList(
        "shared/publishing-connections.json",
        "",
        ("connections",),
        ("label", "account_identifier", "site_url"),
    ),
    AccountList("shared/remote_sites.json", "Remote site", ("sites", ""), ("name", "host")),
    AccountList("shared/ssh_sites.json", "SSH site", ("sites", ""), ("name", "label", "host")),
    AccountList(
        "shared/audiobookshelf/servers.json", "Audiobookshelf", ("servers",), ("name", "host")
    ),
    AccountList(
        "shared/radio-my-servers.json", "Streaming server", ("servers", ""), ("name", "host", "url")
    ),
)

#: A publishing connection's provider, said the way its own site says it.
_PROVIDERS = {
    "wordpress": "WordPress",
    "micropub": "Micro.blog",
    "writefreely": "WriteFreely",
    "mastodon": "Mastodon",
    "ghost": "Ghost",
    "medium": "Medium",
    "blogger": "Blogger",
    "tumblr": "Tumblr",
}

#: A secret-only file whose presence means somebody signed in to this.
SECRET_MARKERS: tuple[tuple[str, str], ...] = (
    ("shared/assistant-secret.json", "your AI provider (its key)"),
    ("shared/chatgpt.json", "ChatGPT"),
    ("shared/gateway.json", "the AI gateway"),
    ("shared/speech-providers/", "cloud speech services"),
    ("shared/radio-youtube-signin.json", "YouTube, in Quill Radio"),
)


def _accounts(data: Any, spec: AccountList) -> list[str]:
    rows: list[Any] = []
    for key in spec.lists:
        found = data if key == "" else (data.get(key) if isinstance(data, dict) else None)
        if isinstance(found, list):
            rows = found
            break
    out: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = next((str(row[k]).strip() for k in spec.names if str(row.get(k) or "").strip()), "")
        if not name:
            continue
        service = spec.service or _PROVIDERS.get(
            str(row.get("provider_id") or "").lower(), str(row.get("provider_id") or "Blog").title()
        )
        out.append(f"{service}: {name}")
    return out


def accounts_in(files: Mapping[str, Any]) -> list[str]:
    """The accounts to sign in to again, from *files* (``location/name`` to parsed JSON)."""
    names: list[str] = []
    for spec in ACCOUNT_LISTS:
        if spec.path in files:
            for name in _accounts(files[spec.path], spec):
                if name not in names:
                    names.append(name)
    return names


def secret_markers_present(exists: Callable[[str], bool]) -> list[str]:
    """The services a secret-only file says somebody is signed in to."""
    return [label for path, label in SECRET_MARKERS if exists(path)]


# -- what is left out ------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class LeftOut:
    """Something you made that a backup does not carry, and where it is."""

    app: str
    what: str
    folder: Path
    size: int

    def sentence(self) -> str:
        return f"{self.app}: {self.what}, in {self.folder} ({describe_size(self.size)})"


def describe_size(size: int) -> str:
    value = float(size)
    for unit in ("bytes", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{int(value)} {unit}" if unit == "bytes" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} bytes"


def folder_size(folder: Path, *, limit: int = 200_000) -> int:
    """Bytes under *folder* (0 when it is missing); stops counting after *limit* files."""
    total = 0
    seen = 0
    try:
        for root, _dirs, names in os.walk(folder):
            for name in names:
                seen += 1
                if seen > limit:
                    return total
                try:
                    total += (Path(root) / name).stat().st_size
                except OSError:
                    continue
    except OSError:
        return total
    return total


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _radio_recordings(shared: Path) -> Path | None:
    data = _json(shared / "radio_recording_settings.json")
    root = data.get("destination_root") if isinstance(data, dict) else ""
    if isinstance(root, str) and root.strip():
        return Path(root)
    try:
        from quill.core.radio.recording import _default_dir

        return _default_dir()
    except Exception:  # noqa: BLE001 - no Radio, no recordings folder to name
        return None


def _cast_downloads(shared: Path) -> Path:
    data = _json(shared / "podcasts_library.json")
    settings = data.get("settings") if isinstance(data, dict) else None
    root = settings.get("download_root") if isinstance(settings, dict) else ""
    return Path(root) if isinstance(root, str) and root.strip() else shared / "podcasts"


def _extra_folders(shared: Path) -> list[tuple[str, str, Path | None]]:
    """Folders that are not inventory rows: they live wherever you chose."""
    return [
        ("radio", "your recordings", _radio_recordings(shared)),
        ("cast", "the episodes you downloaded", _cast_downloads(shared)),
    ]


def left_out(
    rows: Iterable[Any], *, folders: Callable[[str], Path | None] = location_dir
) -> list[LeftOut]:
    """Every large or private app-specific row that has something in it."""
    found: list[LeftOut] = []
    seen: set[str] = set()

    def add(app: str, what: str, folder: Path | None) -> None:
        if folder is None:
            return
        key = str(folder).lower()
        if key in seen or not folder.exists():
            return
        size = folder.stat().st_size if folder.is_file() else folder_size(folder)
        if size <= 0:
            return
        seen.add(key)
        found.append(LeftOut(app_name(app), what, folder, size))

    shared = folders("shared")
    if shared is not None:
        for app, what, folder in _extra_folders(shared):
            add(app, what, folder)
    for row in rows:
        if row.decision not in ("large", "app_backup"):
            continue
        base = folders(row.location)
        if base is not None:
            reason = row.why if row.decision == "app_backup" else row.why.split(":")[0]
            add(row.app, reason, base / row.name.rstrip("/"))
    return found
