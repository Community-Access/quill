"""User presets for one plugin: Player's own, saved as JSON (``winamp.md`` 5.4).

A preset is the plugin's normalized parameter values, plus (optionally) the
plugin's opaque state blob, which carries what parameters cannot -- Airwindows
Consolidated's choice of effect, for one. Files are written with
:func:`quill.core.storage.write_json_atomic`, one per preset, in a folder per
plugin, so a crash mid-save never leaves half a preset.
"""

from __future__ import annotations

import base64
import binascii
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.media.plugin_host.errors import PluginPresetError
from quill.core.storage import read_json, write_json_atomic

SCHEMA = "quill.player.plugin-preset/1"
_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


@dataclass(frozen=True)
class PluginPreset:
    name: str
    plugin_name: str
    values: dict[str, float] = field(default_factory=dict)
    state: bytes | None = None


def preset_filename(name: str) -> str:
    """A Windows-safe file name for preset *name* (never empty, never a device name)."""
    stem = _UNSAFE.sub("_", name).strip(" .") or "Preset"
    if stem.upper().split(".")[0] in {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }:
        stem = f"_{stem}"
    return f"{stem[:120]}.json"


def plugin_folder(root: Path, plugin_name: str) -> Path:
    """Where *plugin_name*'s presets live under *root*."""
    return root / preset_filename(plugin_name).removesuffix(".json")


def save_preset(root: Path, preset: PluginPreset) -> Path:
    """Write *preset*; return its path. Overwrites a preset of the same name."""
    if not preset.name.strip():
        raise PluginPresetError("A preset needs a name.")
    path = plugin_folder(root, preset.plugin_name) / preset_filename(preset.name)
    data: dict[str, object] = {
        "schema": SCHEMA,
        "name": preset.name,
        "plugin": preset.plugin_name,
        "values": {k: float(v) for k, v in preset.values.items()},
    }
    if preset.state is not None:
        data["state"] = base64.b64encode(preset.state).decode("ascii")
    write_json_atomic(path, data, base=root)
    return path


def load_preset(path: Path) -> PluginPreset:
    """Read one preset; :class:`PluginPresetError` names what is wrong with it."""
    data = read_json(path, None)
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise PluginPresetError(f"{path.name} is not a QUILL Player plugin preset.")
    name, plugin, values = data.get("name"), data.get("plugin"), data.get("values")
    if not isinstance(name, str) or not isinstance(plugin, str) or not isinstance(values, dict):
        raise PluginPresetError(f"{path.name} is missing its name, plugin or values.")
    clean: dict[str, float] = {}
    for key, value in values.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise PluginPresetError(f"{path.name} has a value for {key} that is not a number.")
        clean[str(key)] = min(1.0, max(0.0, float(value)))
    state: bytes | None = None
    raw_state = data.get("state")
    if raw_state is not None:
        try:
            state = base64.b64decode(str(raw_state), validate=True)
        except (binascii.Error, ValueError) as error:
            raise PluginPresetError(f"{path.name} has damaged plugin state.") from error
    return PluginPreset(name=name, plugin_name=plugin, values=clean, state=state)


def list_presets(root: Path, plugin_name: str) -> list[PluginPreset]:
    """Every readable preset for *plugin_name*, by name; damaged files are skipped."""
    folder = plugin_folder(root, plugin_name)
    if not folder.is_dir():
        return []
    presets = []
    for path in folder.glob("*.json"):
        try:
            preset = load_preset(path)
        except PluginPresetError:
            continue
        if preset.plugin_name == plugin_name:
            presets.append(preset)
    return sorted(presets, key=lambda p: p.name.casefold())


__all__ = [
    "SCHEMA",
    "PluginPreset",
    "list_presets",
    "load_preset",
    "plugin_folder",
    "preset_filename",
    "save_preset",
]
