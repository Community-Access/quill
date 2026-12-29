"""What this computer is subscribed to, and the copy of each library it keeps.

Two kinds of file in the data folder, both written atomically:

* ``inkwell_libraries.json`` -- the subscriptions, **in precedence order**
  (the first wins after your own entries, IW-LIB-6), each with where it comes
  from, whether it is pinned, whether its keys are allowed, and when a web
  address was last checked;
* ``inkwell-libraries/<id>.json`` -- the copy of each library as it was last
  taken, so it keeps working offline and an update can say what changed.

A damaged subscriptions file is kept aside and read as no subscriptions, so
it never stops expansion; a damaged copy is read as "check again".

wx-free, strict-typed.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.abbreviations import Abbreviation
from quill.core.expansion.libraries.content import LibraryContent
from quill.core.expansion.libraries.manifest import manifest_from_mapping, manifest_to_mapping

__all__ = [
    "CACHE_DIR",
    "KINDS",
    "STORE_FILE",
    "STORE_VERSION",
    "Subscription",
    "load_content",
    "load_subscriptions",
    "new_subscription_id",
    "remove_content",
    "save_content",
    "save_subscriptions",
]

STORE_FILE = "inkwell_libraries.json"
CACHE_DIR = "inkwell-libraries"
STORE_VERSION = 1

#: Where a library comes from: a file, a folder, a web address, or one of
#: Inkwell's own (``builtin``, by key).
KINDS: tuple[str, ...] = ("file", "folder", "web", "builtin")

_SAFE_ID = re.compile(r"^[a-z0-9-]{1,64}$")


def new_subscription_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass(slots=True)
class Subscription:
    id: str
    kind: str
    #: A path, an https address, or a built-in key.
    source: str
    #: The library's name and version when it was last taken.
    name: str = ""
    version: str = ""
    #: Pinned: a newer version is noted (``waiting_version``), never taken.
    pinned: bool = False
    #: Entries that press keys or wait may expand (IW-LIB-8); off until allowed.
    allow_keys: bool = False
    #: When a web address was last checked, as an ISO time; "" for never.
    last_checked: str = ""
    #: What the files looked like when last read (size and time), for a file
    #: or folder: unchanged means nothing is read.
    stamp: str = ""
    #: A newer version seen while pinned.
    waiting_version: str = ""
    #: The last update's What changed list, one line each.
    last_change: list[str] = field(default_factory=list)
    #: The library's address is signed by QUILL (the community page).
    signed: bool = False

    @property
    def title(self) -> str:
        return self.name or self.source


def _sub_from(raw: dict[str, object]) -> Subscription | None:
    kind = str(raw.get("kind", ""))
    sub_id = str(raw.get("id", ""))
    source = str(raw.get("source", "") or "")
    if kind not in KINDS or not _SAFE_ID.match(sub_id) or not source:
        return None
    change = raw.get("last_change")
    return Subscription(
        id=sub_id,
        kind=kind,
        source=source,
        name=str(raw.get("name", "") or ""),
        version=str(raw.get("version", "") or ""),
        pinned=bool(raw.get("pinned", False)),
        allow_keys=bool(raw.get("allow_keys", False)),
        last_checked=str(raw.get("last_checked", "") or ""),
        stamp=str(raw.get("stamp", "") or ""),
        waiting_version=str(raw.get("waiting_version", "") or ""),
        last_change=[str(line) for line in change] if isinstance(change, list) else [],
        signed=bool(raw.get("signed", False)),
    )


def _sub_to(sub: Subscription) -> dict[str, object]:
    return {
        "id": sub.id,
        "kind": sub.kind,
        "source": sub.source,
        "name": sub.name,
        "version": sub.version,
        "pinned": sub.pinned,
        "allow_keys": sub.allow_keys,
        "last_checked": sub.last_checked,
        "stamp": sub.stamp,
        "waiting_version": sub.waiting_version,
        "last_change": list(sub.last_change),
        "signed": sub.signed,
    }


def load_subscriptions(data_dir: Path) -> list[Subscription]:
    """Every subscription, in precedence order. A damaged file is kept aside."""
    from quill.core.storage import read_json

    path = data_dir / STORE_FILE
    if not path.exists():
        return []
    damaged = object()
    raw = read_json(path, default=damaged)
    rows = raw.get("subscriptions") if isinstance(raw, dict) else None
    if not isinstance(rows, list):
        from quill.core.storage import quarantine_damaged

        quarantine_damaged(path)
        return []
    found: list[Subscription] = []
    for row in rows:
        sub = _sub_from(row) if isinstance(row, dict) else None
        if sub is not None and all(s.id != sub.id for s in found):
            found.append(sub)
    return found


def save_subscriptions(data_dir: Path, subscriptions: list[Subscription]) -> None:
    from quill.core.storage import write_json_atomic

    write_json_atomic(
        data_dir / STORE_FILE,
        {"version": STORE_VERSION, "subscriptions": [_sub_to(s) for s in subscriptions]},
        sort_keys=False,
    )


def _content_path(data_dir: Path, sub_id: str) -> Path:
    if not _SAFE_ID.match(sub_id):
        raise ValueError("not a subscription id")
    return data_dir / CACHE_DIR / f"{sub_id}.json"


def save_content(data_dir: Path, sub_id: str, content: LibraryContent) -> None:
    from quill.core.abbreviations_store import entry_to_dict
    from quill.core.storage import write_json_atomic

    path = _content_path(data_dir, sub_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(
        path,
        {
            "version": STORE_VERSION,
            "manifest": manifest_to_mapping(content.manifest),
            "abbreviations": [entry_to_dict(entry) for entry in content.entries],
        },
    )


def load_content(data_dir: Path, sub_id: str) -> LibraryContent | None:
    """The kept copy of a library, or ``None`` when there is none to trust."""
    from quill.core.abbreviations_store import entry_from_dict
    from quill.core.storage import read_json

    try:
        path = _content_path(data_dir, sub_id)
    except ValueError:
        return None
    raw = read_json(path, default=None)
    if not isinstance(raw, dict) or not isinstance(raw.get("manifest"), dict):
        return None
    rows = raw.get("abbreviations")
    entries: list[Abbreviation] = []
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                try:
                    entries.append(entry_from_dict(row))
                except (TypeError, ValueError):
                    continue
    return LibraryContent(manifest=manifest_from_mapping(raw["manifest"]), entries=entries)


def remove_content(data_dir: Path, sub_id: str) -> None:
    try:
        _content_path(data_dir, sub_id).unlink(missing_ok=True)
    except (OSError, ValueError):
        return
