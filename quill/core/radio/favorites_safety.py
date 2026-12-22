"""Keep Radio favorites safe on disk: the rolling backup and unread-file recovery.

Split from :mod:`quill.core.radio.favorites` (GATE-11). The backup ring is
#1186; the recovery is #3396, where a file that failed to read at launch was
overwritten by the first save from an empty store.
"""

from __future__ import annotations

import datetime
import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.radio.favorites import RadioFavoritesStore

_FILE_NAME = "radio_favorites.json"

_log = logging.getLogger(__name__)

#: Directory (under the data dir's ``backups``) and retention for the rolling
#: favorites backup. Radio favorites are not a versioned store, so this is the
#: only safety net against an accidental reorder/edit (#1186).
_BACKUP_DIRNAME = "radio-favorites"
_BACKUP_KEEP = 20


def backup_favorites_file(data_dir: Path, new_payload: dict) -> None:
    """Snapshot the prior favorites file when a save actually changes it.

    Keeps a small ring of timestamped copies of the *previous* state under
    ``{data_dir}/backups/radio-favorites`` so a listener (or support) can roll
    back a bad change -- radio favorites have no versioned-store backup of their
    own (#1186). Only snapshots when ``new_payload`` differs from the stored
    file, so an unchanged re-save adds nothing. Best-effort: a backup failure
    must never block the actual save.
    """
    src = data_dir / _FILE_NAME
    try:
        if not src.is_file():
            return
        old_bytes = src.read_bytes()
        try:
            unchanged = json.loads(old_bytes) == new_payload
        except ValueError:
            unchanged = False  # corrupt prior file: keep it, it may be recoverable
        if unchanged:
            return
        backups_dir = data_dir / "backups" / _BACKUP_DIRNAME
        backups_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        (backups_dir / f"radio_favorites-{stamp}.json").write_bytes(old_bytes)
        for old in sorted(backups_dir.glob("radio_favorites-*.json"))[:-_BACKUP_KEEP]:
            old.unlink(missing_ok=True)
    except OSError:
        return


def recover_unread_file(
    data_dir: Path,
    store: RadioFavoritesStore,
    parse: Callable[[object], RadioFavoritesStore],
) -> bool:
    """Before saving over a file that could not be read, try it again (#3396).

    Returns whether the save may go ahead. If the file now reads, its
    favorites are kept and the ones added since are placed after them. If it
    is damaged, it is copied aside so nothing is lost. If it still cannot be
    opened (a lock), the save is skipped and tried again next time.
    """
    path = data_dir / _FILE_NAME
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        store.read_failed = False
        return True
    except OSError as error:
        _log.warning("Radio favorites still unreadable; not saving over them: %s", error)
        return False
    try:
        on_disk = parse(json.loads(data.decode("utf-8")))
    except ValueError:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        try:
            (data_dir / f"radio_favorites.unreadable-{stamp}.json").write_bytes(data)
        except OSError as error:
            _log.warning("Could not set aside damaged radio favorites: %s", error)
            return False
        store.read_failed = False
        return True
    known = {favorite.key for favorite in on_disk.favorites}
    on_disk.favorites.extend(f for f in store.favorites if f.key not in known)
    for folder in store.folders:
        if folder not in on_disk.folders:
            on_disk.folders.append(folder)
    store.favorites[:] = on_disk.favorites
    store.folders[:] = on_disk.folders
    # The unread store could not know existing pins/hidden rows. Preserve the disk overlay.
    store.views = on_disk.views
    store.station_views = on_disk.station_views
    store.read_failed = False
    return True
