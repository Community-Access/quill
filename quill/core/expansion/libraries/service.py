"""Subscribing, checking, updating and removing libraries (IW-LIB-2 to IW-LIB-8).

The one place the rules of section 18 are kept, so the Libraries window and
Inkwell's once-a-minute look at the files are the same code:

* **Subscribe** to a file, a folder, a web address (only with consent, and
  nothing is fetched before it), or one of Inkwell's own libraries. A library
  needing a newer Inkwell, or a feature it lacks, is refused with the reason.
* **Check**: a file or folder is re-read only when its size or time changed;
  a web address at most once a day unless asked (:func:`.web.due`), and the
  day starts at the attempt, so a failing site is not asked again and again.
* **Update**: said with its counts and a What changed list; a pinned library
  notes the newer version and keeps the one it has.
* **Remove**: takes the library's entries away and nothing else -- they were
  never in your file.
* **Conflicts** are worked out on subscribe and on every update, in words.

Reading (I/O, perhaps slow on a network share or a web address) and applying
(state, saves) are separate calls, so a window can read on a worker thread and
apply on its own. :meth:`LibraryService.check` does both, for tests and for
local libraries.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from quill.core.abbreviations import AbbreviationLibrary
from quill.core.expansion.conflicts import incoming_conflicts, subscribed_conflicts
from quill.core.expansion.keys import has_keys
from quill.core.expansion.libraries import store
from quill.core.expansion.libraries.builtin import builtin_library
from quill.core.expansion.libraries.changes import LibraryChange, compare, update_sentence
from quill.core.expansion.libraries.content import (
    LibraryContent,
    library_files,
    parse_library_bytes,
    read_library_path,
)
from quill.core.expansion.libraries.layering import layer_entries, layered_library
from quill.core.expansion.libraries.manifest import LibraryRefusedError
from quill.core.expansion.libraries.store import Subscription
from quill.core.expansion.libraries.web import (
    Getter,
    due,
    fetch_bytes,
    fetch_signed,
    validate_address,
)

__all__ = [
    "LibraryService",
    "Outcome",
    "describe_subscription",
    "set_active",
    "source_stamp",
    "subscribed_problems",
]

#: The running app's service, so the shared edit window can name a clash with a
#: subscribed library on save (IW-ORG-4). Only Quill Inkwell sets it.
_ACTIVE: list[LibraryService] = []


def set_active(service: LibraryService | None) -> None:
    """Make *service* the one :func:`subscribed_problems` consults (``None`` clears)."""
    _ACTIVE[:] = [service] if service is not None else []


def subscribed_problems(entry: object) -> list[str]:
    """Every clash between *entry* and a subscribed library, or none."""
    if not _ACTIVE:
        return []
    try:
        return subscribed_conflicts(entry, _ACTIVE[0].named_entries())
    except Exception:  # noqa: BLE001 - a damaged library never stops a save
        return []


YOURS = "your own abbreviations"


@dataclass(slots=True)
class Outcome:
    """What happened, said in one sentence, with what the window lists after it."""

    status: str
    sentence: str
    subscription: Subscription | None = None
    change: LibraryChange | None = None
    conflicts: list[str] = field(default_factory=list)
    #: How many entries press keys or wait and are held back until allowed.
    held_back: int = 0


def source_stamp(sub: Subscription) -> str:
    """Size and time of a file or folder library's files; ``""`` for the others."""
    if sub.kind not in ("file", "folder"):
        return ""
    parts: list[str] = []
    for path in library_files(Path(sub.source)):
        try:
            info = path.stat()
            parts.append(f"{info.st_size}:{info.st_mtime_ns}")
        except OSError:
            parts.append("missing")
    return "|".join(parts)


def describe_subscription(sub: Subscription, position: int) -> str:
    """The row as it is read: "1. Help desk replies 1.4.0, a web address, updates automatically"."""
    where = {
        "file": "a file",
        "folder": "a folder",
        "web": "a web address",
        "builtin": "built in",
    }.get(sub.kind, sub.kind)
    how = "pinned" if sub.pinned else "updates automatically"
    if sub.kind == "builtin":
        how = "comes with Inkwell"
    extra = f", {sub.waiting_version} is waiting" if sub.waiting_version else ""
    keys = ", keys allowed" if sub.allow_keys else ""
    version = f" {sub.version}" if sub.version else ""
    return f"{position}. {sub.title}{version}, {where}, {how}{extra}{keys}"


def _triggers(count: int) -> str:
    return f"{count} trigger is" if count == 1 else f"{count} triggers are"


def _now() -> datetime:
    return datetime.now(UTC)


class LibraryService:
    """The subscriptions of one data folder, and their kept copies."""

    def __init__(
        self,
        data_dir: Path,
        *,
        get: Getter | None = None,
        now: Callable[[], datetime] | None = None,
        safe_mode: bool = False,
    ) -> None:
        self._data_dir = data_dir
        self._get: Getter = get or fetch_bytes
        self._now = now or _now
        self._safe_mode = safe_mode
        self.subscriptions: list[Subscription] = []
        self._contents: dict[str, LibraryContent] = {}
        #: Raised on every change, so a cached joined library knows to rebuild.
        self.revision = 0

    @property
    def getter(self) -> Getter:
        """The fetch every web read goes through (the reviewed egress site, or a test's)."""
        return self._get

    # -- state -------------------------------------------------------------------

    def load(self) -> None:
        self.subscriptions = store.load_subscriptions(self._data_dir)
        self._contents = {}
        for sub in self.subscriptions:
            content = self._kept(sub)
            if content is not None:
                self._contents[sub.id] = content
        self.revision += 1

    def _kept(self, sub: Subscription) -> LibraryContent | None:
        if sub.kind == "builtin":
            return builtin_library(sub.source)
        return store.load_content(self._data_dir, sub.id)

    def _save(self) -> None:
        store.save_subscriptions(self._data_dir, self.subscriptions)
        self.revision += 1

    def find(self, sub_id: str) -> Subscription | None:
        return next((s for s in self.subscriptions if s.id == sub_id), None)

    def content(self, sub_id: str) -> LibraryContent | None:
        return self._contents.get(sub_id)

    def layers(self) -> list[tuple[Subscription, LibraryContent]]:
        return [(s, self._contents[s.id]) for s in self.subscriptions if s.id in self._contents]

    def layered(self, user: AbbreviationLibrary) -> AbbreviationLibrary:
        """Your library with every subscription after it, in order (IW-LIB-6)."""
        return layered_library(user, self.layers())

    def named_entries(self) -> list[tuple[str, list[object]]]:
        """Each subscribed library's name and entries, for the conflicts said on save."""
        return [(content.manifest.name, list(content.entries)) for _sub, content in self.layers()]

    # -- reading (may be slow: a share, a web address) ---------------------------

    def read_new(
        self, kind: str, source: str, *, consented: bool = False, signed: bool = False
    ) -> tuple[LibraryContent, str]:
        """Read a library not yet subscribed to: ``(content, stamp)``.

        A web address is never fetched without *consented*: the refusal comes
        before the request, which is the whole of the consent rule.
        """
        if kind == "web":
            address = validate_address(source)
            if not consented:
                raise LibraryRefusedError(
                    "Nothing was fetched: Inkwell checks a web address only after you agree."
                )
            if self._safe_mode:
                raise LibraryRefusedError(
                    "Safe Mode is on, so Inkwell does not check web addresses."
                )
            data = fetch_signed(address, self._get) if signed else self._get(address)
            return parse_library_bytes(data), ""
        if kind == "builtin":
            content = builtin_library(source)
            if content is None:
                raise LibraryRefusedError("Inkwell has no library by that name.")
            return content, ""
        path = Path(source)
        probe = Subscription(id="probe", kind=kind, source=str(path))
        return read_library_path(path), source_stamp(probe)

    def read_existing(self, sub: Subscription) -> tuple[LibraryContent, str]:
        if sub.kind == "web":
            return self.read_new("web", sub.source, consented=True, signed=sub.signed)
        return self.read_new(sub.kind, sub.source)

    def due_for_check(self) -> list[Subscription]:
        """What a scheduled look should read now: changed files, and web addresses due."""
        found: list[Subscription] = []
        for sub in self.subscriptions:
            if sub.kind in ("file", "folder"):
                if source_stamp(sub) != sub.stamp:
                    found.append(sub)
            elif sub.kind == "web" and not self._safe_mode and due(sub.last_checked, self._now()):
                found.append(sub)
        return found

    # -- applying (quick; saves) -------------------------------------------------

    def _ahead(self, user: AbbreviationLibrary, sub_id: str) -> list[tuple[str, list[object]]]:
        ahead: list[tuple[str, list[object]]] = [(YOURS, list(user.abbreviations))]
        for sub, content in self.layers():
            if sub.id == sub_id:
                break
            ahead.append((content.manifest.name, list(layer_entries(sub, content))))
        return ahead

    def conflicts_for(self, sub_id: str, user: AbbreviationLibrary) -> list[str]:
        """Every trigger of this library already answered ahead of it, in words."""
        content = self._contents.get(sub_id)
        if content is None:
            return []
        return incoming_conflicts(content.manifest.name, content.entries, self._ahead(user, sub_id))

    def _held_back(self, sub: Subscription, content: LibraryContent) -> int:
        if sub.allow_keys:
            return 0
        return sum(1 for entry in content.entries if has_keys(entry.expansion))

    def add(
        self,
        kind: str,
        source: str,
        content: LibraryContent,
        stamp: str,
        user: AbbreviationLibrary,
        *,
        signed: bool = False,
    ) -> Outcome:
        """Subscribe to a library just read. Last in the order; said with its conflicts."""
        for sub in self.subscriptions:
            if sub.kind == kind and sub.source.casefold() == source.casefold():
                return Outcome("refused", f"You are already subscribed to {sub.title}.", sub)
        sub = Subscription(
            id=store.new_subscription_id(),
            kind=kind,
            source=source,
            name=content.manifest.name,
            version=content.manifest.version,
            stamp=stamp,
            signed=signed,
            last_checked=self._now().isoformat() if kind == "web" else "",
        )
        if kind != "builtin":
            store.save_content(self._data_dir, sub.id, content)
        self.subscriptions.append(sub)
        self._contents[sub.id] = content
        self._save()
        conflicts = self.conflicts_for(sub.id, user)
        count = len(content.entries)
        noun = "entry" if count == 1 else "entries"
        sentence = (
            f"Subscribed to {content.manifest.name} {content.manifest.version}: {count} {noun}."
        )
        if conflicts:
            sentence += f" {_triggers(len(conflicts))} already yours or another library's."
        held = self._held_back(sub, content)
        if held:
            sentence += f" {held} that press keys stay off until you allow them."
        return Outcome("added", sentence, sub, conflicts=conflicts, held_back=held)

    def subscribe(
        self,
        kind: str,
        source: str,
        user: AbbreviationLibrary,
        *,
        consented: bool = False,
        signed: bool = False,
    ) -> Outcome:
        """Read and add in one go (tests, built-in and local libraries)."""
        try:
            content, stamp = self.read_new(kind, source, consented=consented, signed=signed)
        except LibraryRefusedError as error:
            return Outcome("refused", str(error.args[0]))
        return self.add(kind, source, content, stamp, user, signed=signed)

    def mark_checked(self, sub_id: str) -> None:
        sub = self.find(sub_id)
        if sub is not None and sub.kind == "web":
            sub.last_checked = self._now().isoformat()
            self._save()

    def failed(self, sub_id: str, reason: str) -> Outcome:
        """A check that could not read the library: the kept copy goes on working."""
        sub = self.find(sub_id)
        self.mark_checked(sub_id)
        title = sub.title if sub is not None else "The library"
        return Outcome("failed", f"{title} could not be checked: {reason}", sub)

    def apply(
        self,
        sub_id: str,
        content: LibraryContent,
        stamp: str,
        user: AbbreviationLibrary,
        *,
        take_pinned: bool = False,
    ) -> Outcome:
        """Take what a check read: update, note it while pinned, or nothing changed."""
        sub = self.find(sub_id)
        if sub is None:
            return Outcome("refused", "That library is no longer subscribed.")
        if sub.kind == "web":
            sub.last_checked = self._now().isoformat()
        old = self._contents.get(sub_id)
        sub.stamp = stamp
        new_version = content.manifest.version
        change = compare(old.entries if old is not None else [], content.entries)
        if old is not None and new_version == old.manifest.version and change.empty:
            sub.waiting_version = ""
            self._save()
            return Outcome("unchanged", f"{sub.title} is up to date, at {new_version}.", sub)
        if sub.pinned and not take_pinned:
            sub.waiting_version = new_version
            self._save()
            return Outcome(
                "waiting",
                f"{sub.title} {new_version} is available. It is pinned at {sub.version}, "
                "so nothing changed.",
                sub,
                change=change,
            )
        if sub.kind != "builtin":
            store.save_content(self._data_dir, sub.id, content)
        self._contents[sub.id] = content
        sub.name = content.manifest.name
        sub.version = new_version
        sub.waiting_version = ""
        sub.last_change = change.lines()
        self._save()
        conflicts = self.conflicts_for(sub.id, user)
        sentence = update_sentence(sub.title, new_version, change)
        if conflicts:
            sentence += f" {_triggers(len(conflicts))} already taken."
        held = self._held_back(sub, content)
        return Outcome("updated", sentence, sub, change=change, conflicts=conflicts, held_back=held)

    def check(
        self,
        sub_id: str,
        user: AbbreviationLibrary,
        *,
        on_demand: bool = False,
        take_pinned: bool = False,
    ) -> Outcome:
        """Read and apply in one go. A scheduled web check waits for its day."""
        sub = self.find(sub_id)
        if sub is None:
            return Outcome("refused", "That library is no longer subscribed.")
        if sub.kind == "web" and not on_demand and not due(sub.last_checked, self._now()):
            return Outcome("not_due", f"{sub.title} was checked in the last day.", sub)
        try:
            content, stamp = self.read_existing(sub)
        except LibraryRefusedError as error:
            return self.failed(sub_id, str(error.args[0]))
        return self.apply(sub_id, content, stamp, user, take_pinned=take_pinned)

    def remove(self, sub_id: str) -> str:
        sub = self.find(sub_id)
        if sub is None:
            return "That library is no longer subscribed."
        content = self._contents.pop(sub_id, None)
        self.subscriptions = [s for s in self.subscriptions if s.id != sub_id]
        store.remove_content(self._data_dir, sub_id)
        self._save()
        count = len(content.entries) if content is not None else 0
        noun = "entry" if count == 1 else "entries"
        return f"Removed {sub.title} and its {count} {noun}. Your own abbreviations are unchanged."

    def move(self, sub_id: str, delta: int) -> str:
        """Move a subscription earlier (negative) or later in the order; said with its place."""
        index = next((i for i, s in enumerate(self.subscriptions) if s.id == sub_id), -1)
        if index < 0:
            return "That library is no longer subscribed."
        target = index + delta
        sub = self.subscriptions[index]
        if not 0 <= target < len(self.subscriptions):
            edge = "first" if delta < 0 else "last"
            return f"{sub.title} is already {edge}."
        self.subscriptions.insert(target, self.subscriptions.pop(index))
        self._save()
        return (
            f"{sub.title} is now {target + 1} of {len(self.subscriptions)}, after your own entries."
        )

    def set_pinned(self, sub_id: str, pinned: bool) -> str:
        sub = self.find(sub_id)
        if sub is None:
            return "That library is no longer subscribed."
        sub.pinned = pinned
        self._save()
        if pinned:
            return f"{sub.title} is pinned at {sub.version}: an update is noted, never taken."
        return f"{sub.title} updates automatically again."

    def set_allow_keys(self, sub_id: str, allow: bool) -> str:
        sub = self.find(sub_id)
        if sub is None:
            return "That library is no longer subscribed."
        sub.allow_keys = allow
        self._save()
        if allow:
            return f"Entries in {sub.title} that press keys or wait may be used now."
        return f"Entries in {sub.title} that press keys or wait are off."
