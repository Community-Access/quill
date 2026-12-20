"""Named pinned playback slots shared by Radio, Cast, and Player."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.storage import read_json, write_json_atomic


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


PINNED_FILENAME = "pinned_playback.json"


def pinned_slots_path(data_dir: Path) -> Path:
    return data_dir / PINNED_FILENAME


def load_pinned_slots(data_dir: Path) -> tuple[PinnedSlot, ...]:
    raw = read_json(pinned_slots_path(data_dir), [])
    if not isinstance(raw, list):
        return ()
    slots: list[PinnedSlot] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        target_type = str(row.get("target_type") or "").strip()
        target_id = str(row.get("target_id") or "").strip()
        if name and target_type and target_id:
            slots.append(
                PinnedSlot(
                    name=name,
                    target_type=target_type,
                    target_id=target_id,
                    global_hotkey=str(row.get("global_hotkey") or "").strip(),
                    enabled=bool(row.get("enabled", True)),
                )
            )
    return tuple(slots)


def save_pinned_slots(data_dir: Path, slots: tuple[PinnedSlot, ...] | list[PinnedSlot]) -> bool:
    payload = [
        {
            "name": slot.name,
            "target_type": slot.target_type,
            "target_id": slot.target_id,
            "global_hotkey": slot.global_hotkey,
            "enabled": slot.enabled,
        }
        for slot in slots
    ]
    try:
        write_json_atomic(pinned_slots_path(data_dir), payload)
    except (OSError, TypeError, ValueError):
        return False
    return True


def resolve_pinned_slot(slot: PinnedSlot | None, owner_available: bool) -> PinnedSlotResolution:
    if slot is None:
        return PinnedSlotResolution(None, False, "This pinned slot is empty.")
    if not slot.enabled:
        return PinnedSlotResolution(slot, False, f"{slot.name} is unavailable.")
    if not owner_available:
        return PinnedSlotResolution(slot, False, f"{slot.name} is unavailable right now.")
    return PinnedSlotResolution(slot, True, f"Starting {slot.name}.")
