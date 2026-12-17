"""Read a WordPress local store for a change, never as "empty" after a failure.

The history, queue and record stores under ``<data>/wordpress`` each rewrite
their whole file on every change. Read with ``read_json``'s default, a locked
or damaged file became an empty list, and the change wrote that list back over
the user's history, queued sends or Undo Site Fix records (#3139, #3269,
family #3843). This is the one strict read they share, built on
:func:`quill.core.storage.read_json_strict` and
:func:`quill.core.storage.quarantine_damaged`:

* a missing file is the empty value;
* a damaged file (not JSON, not UTF-8, the wrong shape) is moved aside as
  ``<name>.bad-<n>`` and the store starts fresh, so its bytes are kept;
* a file that could not be read (a sharing violation) raises
  :class:`~quill.core.storage.StoreUnreadableError` and nothing is written.

``CHANGE_LOCK`` serialises the read-modify-write of these stores, so two
background tasks (two sites) cannot lose each other's update.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from quill.core.storage import StoreUnreadableError, quarantine_damaged, read_json_strict

__all__ = ["CHANGE_LOCK", "read_for_change"]

#: Held around every read-modify-write of a store that uses :func:`read_for_change`.
CHANGE_LOCK = threading.RLock()


def read_for_change(path: Path, shape: type[list[Any]] | type[dict[str, Any]]) -> Any:
    """The store at *path* (a ``list`` or ``dict``, per *shape*) to change and save.

    Raises :class:`StoreUnreadableError` when the file exists but could not be
    read, or is damaged and could not be moved aside.
    """
    try:
        raw = read_json_strict(path, shape())
    except StoreUnreadableError as exc:
        if not exc.damaged or quarantine_damaged(path) is None:
            raise
        return shape()
    if isinstance(raw, shape):
        return raw
    if quarantine_damaged(path) is None:
        raise StoreUnreadableError(f"{path.name} is damaged; it was left as it is.", damaged=True)
    return shape()
