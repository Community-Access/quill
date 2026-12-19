"""Per-account issue plan snapshots. Disk data never confers permission to write."""

from __future__ import annotations

import hashlib
import time
from dataclasses import asdict, replace
from pathlib import Path
from threading import RLock

from quill.core.github.issue_tree import MAX_ROWS, IssueNode, Page
from quill.core.paths import machine_local_dir
from quill.core.storage import read_json_or_default, write_json_atomic


class PlanCache:
    def __init__(self, host: str, account: str, repo: str, base: Path | None = None):
        self.lock = RLock()
        self.folder = (base or machine_local_dir()) / "github-plans"
        self.identity = (host.casefold(), account, repo.casefold())
        key = hashlib.sha256(repr(self.identity).encode()).hexdigest()
        self.path = self.folder / (key + ".json")
        self.pages: dict[str, Page] = {}
        self.times: dict[str, float] = {}
        self.places: dict[str, dict[str, object]] = {}
        data = read_json_or_default(self.path, {})
        # Unstamped snapshots have the v1 shape. Never interpret a later schema.
        self.compatible = isinstance(data, dict) and data.get("schema_version", 1) == 1
        if not self.compatible or data.get("identity") != list(self.identity):
            return
        remaining = MAX_ROWS
        try:
            for parent, entry in data["pages"].items():
                if remaining <= 0:
                    break
                nodes = []
                for raw in entry["nodes"][:remaining]:
                    raw.update(
                        labels=(),
                        assignees=(),
                        ancestors=(),
                        permission="",
                        can_close=False,
                        can_reopen=False,
                    )
                    nodes.append(IssueNode(**raw))
                self.pages[parent] = Page(tuple(nodes), entry["cursor"])
                remaining -= len(nodes)
            if isinstance(data.get("places"), dict):
                self.places = data["places"]
        except (TypeError, ValueError, KeyError, AttributeError):
            self.pages.clear()

    def fresh(self, parent: str) -> bool:
        return parent in self.times and time.monotonic() - self.times[parent] < 60

    def invalidate(self, *parents: str) -> None:
        for parent in parents:
            self.times.pop(parent, None)

    def put(self, parent: str, page: Page) -> None:
        with self.lock:
            self._keep(parent, page)

    def set_place(
        self, key: str, mode: str, focused: tuple[str, ...], expanded: set[tuple[str, ...]]
    ) -> None:
        with self.lock:
            self.places[key] = {"mode": mode, "focus": focused, "expanded": sorted(expanded)}
            self.save()

    def place(self, key: str) -> tuple[str, tuple[str, ...], set[tuple[str, ...]]]:
        data = self.places.get(key, {})
        if not isinstance(data, dict):
            return "", (), set()

        def path(value: object) -> tuple[str, ...]:
            if (
                isinstance(value, (tuple, list))
                and len(value) <= 9
                and all(isinstance(p, str) for p in value)
            ):
                return tuple(value)
            return ()

        entries = data.get("expanded")
        expanded = {path(p) for p in entries[:MAX_ROWS]} if isinstance(entries, list) else set()
        return str(data.get("mode", "")), path(data.get("focus")), expanded

    def _keep(self, parent: str, page: Page) -> None:
        self.pages.pop(parent, None)
        self.pages[parent] = page
        self.times[parent] = time.monotonic()
        count = sum(len(value.nodes) for value in self.pages.values())
        while count > MAX_ROWS or len(self.pages) > MAX_ROWS:
            oldest = next(iter(self.pages))
            count -= len(self.pages.pop(oldest).nodes)
            self.times.pop(oldest, None)
        self.save()

    def save(self) -> None:
        if not self.compatible:
            return
        current = read_json_or_default(self.path, {})
        if not isinstance(current, dict) or current.get("schema_version", 1) != 1:
            self.compatible = False
            return
        pages = {
            k: {
                "nodes": [
                    asdict(
                        replace(
                            row,
                            body="",
                            author="",
                            labels=(),
                            assignees=(),
                            issue_fields=None,
                            permission="",
                            can_close=False,
                            can_reopen=False,
                        )
                    )
                    for row in v.nodes
                ],
                "cursor": v.cursor,
            }
            for k, v in self.pages.items()
        }
        write_json_atomic(
            self.path,
            {"schema_version": 1, "identity": self.identity, "pages": pages, "places": self.places},
            base=self.folder,
        )
