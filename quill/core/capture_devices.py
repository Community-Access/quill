"""Capture-only device visibility. Names and list positions are not identity."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

DeviceKind = Literal["microphone", "camera"]
DeviceKey = tuple[str, str]


@dataclass(frozen=True)
class CaptureDevice:
    kind: DeviceKind
    identity: str
    label: str

    @property
    def key(self) -> DeviceKey:
        return self.kind, self.identity


def load_hidden_devices(value: object) -> dict[DeviceKey, CaptureDevice]:
    if not isinstance(value, list):
        return {}
    return {
        (kind, identity): CaptureDevice(kind, identity, label)
        for row in value
        if isinstance(row, dict)
        if (kind := row.get("kind")) in ("microphone", "camera")
        if isinstance(identity := row.get("identity"), str) and identity
        if isinstance(label := row.get("label"), str) and label
    }


def dump_hidden_devices(hidden: Mapping[DeviceKey, CaptureDevice]) -> list[dict[str, str]]:
    return [
        {"kind": item.kind, "identity": item.identity, "label": item.label}
        for _, item in sorted(hidden.items())
    ]


def visible_devices(
    devices: Iterable[CaptureDevice], hidden: Mapping[DeviceKey, CaptureDevice], kind: DeviceKind
) -> list[CaptureDevice]:
    """Retain first occurrence of an endpoint; never deduplicate a friendly name."""
    unique = {item.key: item for item in reversed(tuple(devices)) if item.kind == kind}
    return sorted(
        (item for key, item in unique.items() if key not in hidden),
        key=lambda item: (item.label.casefold(), item.identity),
    )


def camera_monikers(text: str) -> list[CaptureDevice]:
    """Use FFmpeg's exact DirectShow alternative names as selectors and IDs."""
    import re

    lines = text.splitlines()
    devices = []
    for index, line in enumerate(lines[:-1]):
        name = re.search(r'"([^"]+)"\s+\(video\)\s*$', line)
        if not name:
            continue
        alternative = re.search(r'Alternative name "([^"]+)"\s*$', lines[index + 1])
        if alternative:
            devices.append(CaptureDevice("camera", alternative[1], name[1]))
    return devices


def restore_selection(devices: Iterable[CaptureDevice], selected: DeviceKey | None) -> int:
    """Zero is Off. No previous device means no implicit replacement."""
    return next((i for i, device in enumerate(devices, 1) if device.key == selected), 0)


#: The identity of the "Windows default microphone" row (missing.md, 2026-12-11).
#: Never a real endpoint ID, which always starts "{0.0.1".
WINDOWS_DEFAULT = "windows-default"


def windows_default_row(inventory: Iterable[CaptureDevice], default_id: str) -> CaptureDevice:
    """The row that stands for whichever microphone Windows has as its default.

    Choosing it is a choice the person makes, unlike a silent fallback: Check
    says which device it is now, and the request pins that device, so a
    recording never switches if Windows changes its default during the take.
    """
    current = resolve_windows_default(inventory, default_id)
    now = f"now: {current.label}" if current is not None else "none connected now"
    return CaptureDevice("microphone", WINDOWS_DEFAULT, f"Windows default microphone ({now})")


def resolve_windows_default(
    inventory: Iterable[CaptureDevice], default_id: str
) -> CaptureDevice | None:
    """The real microphone the Windows default is right now, or ``None``."""
    if not default_id:
        return None
    return next((d for d in inventory if d.kind == "microphone" and d.identity == default_id), None)
