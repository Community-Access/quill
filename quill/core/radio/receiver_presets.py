"""Stable named frequency presets for remote receivers."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from quill.core.storage import read_json_strict, write_json_atomic


@dataclass(frozen=True, slots=True)
class StoredReceiverPreset:
    receiver_identity: str
    name: str
    frequency_mhz: Decimal
    mode: str
    filter_hz: int | None = None


def presets_path(data_dir: Path) -> Path:
    return data_dir / "radio_receiver_presets.json"


def load_presets(data_dir: Path) -> tuple[StoredReceiverPreset, ...]:
    try:
        raw = read_json_strict(presets_path(data_dir), [], expected_type=list)
    except Exception:
        return ()
    kept: list[StoredReceiverPreset] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        try:
            frequency = Decimal(str(row["frequency_mhz"]))
            preset = StoredReceiverPreset(
                receiver_identity=str(row["receiver_identity"]),
                name=str(row["name"]),
                frequency_mhz=frequency,
                mode=str(row.get("mode") or "FM"),
                filter_hz=int(row["filter_hz"]) if row.get("filter_hz") is not None else None,
            )
        except (KeyError, TypeError, ValueError):
            continue
        if preset.name and preset.receiver_identity:
            kept.append(preset)
    return tuple(kept)


def save_preset(
    data_dir: Path,
    preset: StoredReceiverPreset,
) -> bool:
    presets = [
        item
        for item in load_presets(data_dir)
        if item.name != preset.name or item.receiver_identity != preset.receiver_identity
    ]
    presets.append(preset)
    payload = [
        {
            "receiver_identity": item.receiver_identity,
            "name": item.name,
            "frequency_mhz": str(item.frequency_mhz),
            "mode": item.mode,
            "filter_hz": item.filter_hz,
        }
        for item in sorted(presets, key=lambda item: (item.receiver_identity, item.name.casefold()))
    ]
    try:
        write_json_atomic(presets_path(data_dir), payload)
    except (OSError, TypeError, ValueError):
        return False
    return True
