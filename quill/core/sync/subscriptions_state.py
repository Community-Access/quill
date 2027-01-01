"""What this device remembers between two passes of subscription sync.

Split from :mod:`quill.core.sync.subscriptions_sync` (GATE-11), which decides
what to do with it. Kept in ``listening_subscriptions.json`` in the data folder:
what was written last time, when, first-seen times, removals, carried fields,
which shared folder is which local one, and what is waiting for an answer.

Two repairs happen here, before anything is compared:

* a time far in the future, learned from a device whose clock was wrong, is
  brought back to now, or it would win every comparison until that day came;
* joining a *different* shared folder forgets the removals of the old one.
  Without that, a podcast unfollowed a year ago is unfollowed on every device
  in the new folder.

wx-free, strict-typed.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from quill.core.sync.places_fields import canonical_url, parse_instant

__all__ = [
    "fingerprint",
    "folder_record_id",
    "join_folder",
    "load_state",
    "now_text",
    "present_ids",
    "save_state",
    "subscription_id",
]

STATE_FILE = "listening_subscriptions.json"
_TABLES = (
    "fingerprints",
    "updated",
    "first_seen",
    "tombstones",
    "folder_map",
    "carried",
    # What a "not here" setting has already said, so it is said once (ear.md 6.9).
    "told",
    # Unfollows waiting for the listener, and the answers they gave.
    "held",
    "answers",
)
_TIMES = ("updated", "first_seen", "tombstones")


def now_text() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def subscription_id(url: str) -> str:
    address = canonical_url(url)
    return "sub:" + hashlib.sha256(address.encode("utf-8")).hexdigest()[:16] if address else ""


def folder_record_id(local_folder_id: str) -> str:
    return "folder:" + hashlib.sha256(local_folder_id.encode("utf-8")).hexdigest()[:8]


def fingerprint(row: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode("utf-8")).hexdigest()


def present_ids(library: Any) -> set[str]:
    """The ``sub:`` id of every podcast followed here from a feed."""
    return {
        subscription_id(show.feed_url)
        for show in getattr(library, "shows", [])
        if canonical_url(getattr(show, "feed_url", "") or "")
        and not getattr(show, "is_local", False)
    }


def load_state(data_dir: Path) -> dict[str, Any]:
    try:
        raw = json.loads((data_dir / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    state: dict[str, Any] = {}
    for key in _TABLES:
        value = raw.get(key)
        state[key] = dict(value) if isinstance(value, dict) else {}
    state["share"] = str(raw.get("share", "") or "")
    now = now_text()
    limit = datetime.now(UTC) + timedelta(hours=24)
    for table in _TIMES:
        for key, stamp in state[table].items():
            instant = parse_instant(stamp)
            if instant is not None and instant > limit:
                state[table][key] = now
    return state


def save_state(data_dir: Path, state: dict[str, Any]) -> None:
    from quill.core.storage import write_json_atomic

    write_json_atomic(data_dir / STATE_FILE, {"version": 1, **state})


def join_folder(
    state: dict[str, Any], library: Any, share: str, *, already_there: bool, now: str
) -> None:
    """Note which shared folder this pass uses, starting afresh in a new one.

    *already_there*: this device's own file is in the folder. Then it is the
    same folder by another path (a new drive letter, a renamed parent), and
    nothing is forgotten.
    """
    if not share:
        return
    share = os.path.normcase(os.path.abspath(share))
    if state["share"] != share and not already_there:
        present = present_ids(library)
        local = {folder.id for folder in getattr(library, "folders", [])}
        kept_folders = {folder_record_id(one) for one in local} | {
            record for record, one in state["folder_map"].items() if one in local
        }
        for table in ("tombstones", "told", "held", "answers"):
            state[table] = {}
        state["fingerprints"] = {
            key: value
            for key, value in state["fingerprints"].items()
            if key in present or key in kept_folders
        }
        # An unfollow already in this folder is older than our joining it.
        state["first_seen"] = dict.fromkeys(present, now)
    state["share"] = share
