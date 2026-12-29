"""What Quill Inkwell's selection and writing tools keep, in ``inkwell_tools.json``.

Its own file beside ``inkwell.json``, read field by field like every family
settings file: a missing key is its default, an unknown one is ignored, and a
file from a newer build is read and never written back over.

* ``prefix_key`` -- the optional Inkwell key (IW-CMD-1): "" until chosen.
* ``prefix_letters`` -- the letters after it that somebody changed, by command
  id; a command not listed keeps its default letter.
* ``alt_codes`` and ``alt_favourites`` -- your own Alt codes and the codes
  you keep first (IW-SPELL-5).
* ``symbol_recent`` and ``symbol_favourites`` -- the picker's lists (IW-SPELL-6).
* ``saved_prompts`` -- name and text of each saved AI prompt (IW-WRITE-3).
* ``program_notes`` -- your note for each program, by its file name (IW-WRITE-5).
* ``table_separator`` -- what Table Capture puts between values (IW-SEL-2).

wx-free and strict-typed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "SCHEMA_VERSION",
    "TABLE_SEPARATORS",
    "InkwellToolSettings",
    "SavedPrompt",
    "load_tool_settings",
    "save_tool_settings",
    "tool_settings_path",
]

_FILE = "inkwell_tools.json"

#: Bumped only when a field changes meaning; an added field needs no bump.
SCHEMA_VERSION = 1

#: Table Capture's separators: name -> the text put between two values.
TABLE_SEPARATORS: dict[str, str] = {"tab": "\t", "comma": ", ", "space": " ", "bar": " | "}

#: How many recent symbols and favourites are kept.
_RECENT_LIMIT = 20
_FAVOURITE_LIMIT = 50


@dataclass(slots=True)
class SavedPrompt:
    """One saved AI prompt: a name for the list, and the words sent with the text."""

    name: str
    text: str


@dataclass(slots=True)
class InkwellToolSettings:
    prefix_key: str = ""
    prefix_letters: dict[str, str] = field(default_factory=dict)
    alt_codes: dict[str, str] = field(default_factory=dict)
    alt_favourites: list[str] = field(default_factory=list)
    symbol_recent: list[str] = field(default_factory=list)
    symbol_favourites: list[str] = field(default_factory=list)
    saved_prompts: list[SavedPrompt] = field(default_factory=list)
    program_notes: dict[str, str] = field(default_factory=dict)
    table_separator: str = "tab"
    #: Set when the file came from a newer build; never persisted.
    read_only: bool = False

    def note_symbol_used(self, char: str) -> None:
        """Put *char* first in the recent list."""
        if not char:
            return
        self.symbol_recent = [char, *(c for c in self.symbol_recent if c != char)][:_RECENT_LIMIT]

    def toggle_symbol_favourite(self, char: str) -> bool:
        """Add *char* to the favourites, or take it out; True when it is one now."""
        if char in self.symbol_favourites:
            self.symbol_favourites = [c for c in self.symbol_favourites if c != char]
            return False
        self.symbol_favourites = [char, *self.symbol_favourites][:_FAVOURITE_LIMIT]
        return True


def tool_settings_path(data_dir: Path) -> Path:
    return data_dir / _FILE


def _strings(raw: object) -> list[str]:
    return [str(item) for item in raw if str(item)] if isinstance(raw, list) else []


def _string_map(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {str(k).strip(): str(v) for k, v in raw.items() if str(k).strip() and str(v)}


def _prompts(raw: object) -> list[SavedPrompt]:
    prompts: list[SavedPrompt] = []
    if not isinstance(raw, list):
        return prompts
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "") or "").strip()
        text = str(item.get("text", "") or "").strip()
        if name and text:
            prompts.append(SavedPrompt(name, text))
    return prompts


def _version(raw: dict[str, object]) -> int | None:
    value = raw.get("schema_version", SCHEMA_VERSION)
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    return None


def load_tool_settings(data_dir: Path) -> InkwellToolSettings:
    """The saved tool settings, or the defaults; never raises."""
    from quill.core.settings_recovery import read_json_keeping

    raw = read_json_keeping(tool_settings_path(data_dir), app="Quill Inkwell")
    settings = InkwellToolSettings()
    if not isinstance(raw, dict):
        return settings
    settings.prefix_key = str(raw.get("prefix_key", "") or "")
    settings.prefix_letters = {
        k: v.strip() for k, v in _string_map(raw.get("prefix_letters")).items() if v.strip()
    }
    settings.alt_codes = _string_map(raw.get("alt_codes"))
    settings.alt_favourites = _strings(raw.get("alt_favourites"))
    settings.symbol_recent = _strings(raw.get("symbol_recent"))[:_RECENT_LIMIT]
    settings.symbol_favourites = _strings(raw.get("symbol_favourites"))[:_FAVOURITE_LIMIT]
    settings.saved_prompts = _prompts(raw.get("saved_prompts"))
    settings.program_notes = {
        k.lower(): v for k, v in _string_map(raw.get("program_notes")).items()
    }
    separator = str(raw.get("table_separator", "tab") or "tab")
    settings.table_separator = separator if separator in TABLE_SEPARATORS else "tab"
    version = _version(raw)
    settings.read_only = version is not None and version > SCHEMA_VERSION
    return settings


def save_tool_settings(data_dir: Path, settings: InkwellToolSettings) -> None:
    """Write atomically; a file from a newer build is never written over."""
    from quill.core import storage

    if settings.read_only:
        return
    document: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "prefix_key": settings.prefix_key,
        "prefix_letters": dict(settings.prefix_letters),
        "alt_codes": dict(settings.alt_codes),
        "alt_favourites": list(settings.alt_favourites),
        "symbol_recent": list(settings.symbol_recent),
        "symbol_favourites": list(settings.symbol_favourites),
        "saved_prompts": [{"name": p.name, "text": p.text} for p in settings.saved_prompts],
        "program_notes": dict(settings.program_notes),
        "table_separator": settings.table_separator,
    }
    storage.write_json_atomic(tool_settings_path(data_dir), document)
