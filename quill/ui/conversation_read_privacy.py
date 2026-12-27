"""Only actual parent/model protection and installed ancestor service leases."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from quill.core.announce.presentation_transition import ReplayLease
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_presenting_output import presenting

HELD = "Exit Presenting before opening this unverified message snapshot."


def owners(parent: Any) -> Iterator[Any]:
    seen: set[int] = set()
    for _ in range(32):
        if parent is None or id(parent) in seen:
            return
        seen.add(id(parent))
        yield parent
        get_parent = getattr(parent, "GetParent", None)
        if not callable(get_parent):
            return
        try:
            parent = get_parent()
        except RuntimeError:
            return


def owner_protected(parent: Any) -> bool:
    return any(
        presenting(owner)
        or (
            isinstance(
                service := getattr(owner, "_announcement_service", None), AnnouncementService
            )
            and service.presentation_active
        )
        for owner in owners(parent)
    )


class ReadReviewScope:
    """A read-only dialog snapshot, scoped to real available transition sources."""

    def __init__(self, parent: Any) -> None:
        self.parent = parent
        self.protected = owner_protected(parent)
        self._epochs: dict[AnnouncementService, int] = {}
        for owner in owners(parent):
            service = getattr(owner, "_announcement_service", None)
            if isinstance(service, AnnouncementService):
                self._epochs[service] = service.presentation_epoch
        self._active = True
        self._leases: list[ReplayLease] = []

    @property
    def valid(self) -> bool:
        return (
            self._active
            and all(service.presentation_epoch == epoch for service, epoch in self._epochs.items())
            and (self.protected or not owner_protected(self.parent))
        )

    def bind(self, invalidate: Callable[[], None]) -> None:
        def changed() -> None:
            if self._active:
                self.close()
                invalidate()

        for service, epoch in self._epochs.items():
            if self._active:
                self._leases.append(ReplayLease(service, epoch, changed))
        if not self.valid:
            changed()

    def close(self) -> None:
        self._active = False
        for lease in self._leases:
            lease.close()
        self._leases.clear()
