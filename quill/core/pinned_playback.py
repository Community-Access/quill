"""Named pinned playback slots shared by Radio, Cast, and Player."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PinnedSlot:
    name: str
    target_type: str
    target_id: str
    global_hotkey: str = ""
    enabled: bool = True


@dataclass(frozen=True, slots=True)
class PinnedSlotResolution:
    slot: PinnedSlot | None
    available: bool
    sentence: str


def resolve_pinned_slot(slot: PinnedSlot | None, owner_available: bool) -> PinnedSlotResolution:
    if slot is None:
        return PinnedSlotResolution(None, False, "This pinned slot is empty.")
    if not slot.enabled:
        return PinnedSlotResolution(slot, False, f"{slot.name} is unavailable.")
    if not owner_available:
        return PinnedSlotResolution(slot, False, f"{slot.name} is unavailable right now.")
    return PinnedSlotResolution(slot, True, f"Starting {slot.name}.")
