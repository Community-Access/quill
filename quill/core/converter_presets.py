"""Named, local Converter recipes, stored separately from account settings."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any

from quill.core import storage
from quill.core.converter_settings import ConverterSettings, settings_path

_FIELDS = (
    "fmt",
    "audio_preset",
    "video_preset",
    "effect",
    "chapters",
    "custom_effects",
    "start_s",
    "end_s",
    "on_existing",
    "adv_bitrate",
    "adv_rate",
    "adv_channels",
    "adv_depth",
    "adv_polish",
    "recurse",
)


@dataclass(frozen=True, slots=True)
class SavedPreset:
    name: str
    settings: dict[str, Any]


def snapshot(settings: ConverterSettings) -> dict[str, Any]:
    """Keep conversion choices, but not a destination, credentials, or queue."""
    data = settings.to_json()
    return {key: deepcopy(data[key]) for key in _FIELDS}


def _same_shape(reference: object, value: object) -> bool:
    if isinstance(reference, dict):
        return (
            isinstance(value, dict)
            and reference.keys() == value.keys()
            and all(_same_shape(item, value[key]) for key, item in reference.items())
        )
    if isinstance(reference, bool):
        return isinstance(value, bool)
    if isinstance(reference, float):
        if not isinstance(value, (float, int)) or isinstance(value, bool):
            return False
        try:
            return isfinite(value)
        except OverflowError:
            return False
    return type(reference) is type(value)


def _validate(name: object, values: object) -> SavedPreset:
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise ValueError("A preset needs a name of at most 80 characters.")
    if any(ord(char) < 32 for char in name):
        raise ValueError("A preset name cannot contain control characters.")
    if not isinstance(values, dict) or set(values) != set(_FIELDS):
        raise ValueError(f"Preset {name!r} has an invalid settings record.")
    if not _same_shape(snapshot(ConverterSettings()), values):
        raise ValueError(f"Preset {name!r} has invalid settings.")
    parsed = ConverterSettings.from_json(values)
    if snapshot(parsed) != values:
        raise ValueError(f"Preset {name!r} has invalid settings.")
    return SavedPreset(name.strip(), deepcopy(values))


class PresetStore:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.path = (data_dir or settings_path().parent) / "converter-presets.json"

    def load(self) -> list[SavedPreset]:
        data = storage.read_json_strict(self.path, {"schema": 1, "presets": []})
        if (
            not isinstance(data, dict)
            or set(data) != {"schema", "presets"}
            or type(data.get("schema")) is not int
            or data["schema"] != 1
        ):
            raise ValueError(
                "The saved presets file has an unsupported format and was not changed."
            )
        raw = data.get("presets")
        if not isinstance(raw, list):
            raise ValueError("The saved presets file is invalid and was not changed.")
        presets: list[SavedPreset] = []
        names: set[str] = set()
        for item in raw:
            if not isinstance(item, dict) or set(item) != {"name", "settings"}:
                raise ValueError("The saved presets file is invalid and was not changed.")
            preset = _validate(item.get("name"), item.get("settings"))
            if preset.name.casefold() in names:
                raise ValueError("The saved presets file has duplicate names and was not changed.")
            names.add(preset.name.casefold())
            presets.append(preset)
        return presets

    def save(self, name: str, settings: ConverterSettings) -> None:
        preset = _validate(name, snapshot(settings))
        presets = self.load()
        if any(existing.name.casefold() == preset.name.casefold() for existing in presets):
            raise ValueError("A preset with that name already exists; choose a different name.")
        self._write([*presets, preset])

    def delete(self, name: str) -> None:
        presets = self.load()
        remaining = [preset for preset in presets if preset.name != name]
        if len(remaining) == len(presets):
            raise ValueError("That preset no longer exists.")
        self._write(remaining)

    def _write(self, presets: list[SavedPreset]) -> None:
        storage.write_json_atomic(
            self.path,
            {"schema": 1, "presets": [{"name": p.name, "settings": p.settings} for p in presets]},
        )
