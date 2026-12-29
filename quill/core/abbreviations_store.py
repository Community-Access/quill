"""Reading and writing ``abbreviations.json`` -- the on-disk schema, in one place.

Extracted from :mod:`quill.core.abbreviations` when per-application scoping
arrived and that module reached its GATE-11 ceiling. The cut is a real seam:
everything here is about the **file**, and everything left behind is about what
an abbreviation *does*. They change for different reasons -- a new expansion
variable does not touch the schema, and a new stored field does not touch
matching.

Three rules the format keeps, stated where the format is written:

* **Every field defaults.** A v1 file has none of the v2 keys and loads
  unchanged.
* **A field nobody set is not written.** ``apps`` appears only on an entry
  somebody actually scoped, so a library nobody has scoped stays byte-for-byte
  what it was.
* **Keep damaged files.** Retain readable entries or fall back to the
  built-in defaults when the list is unusable. Inkwell names the recovery
  copy once. Before the first save, check it still matches the original.

Re-exported from ``quill.core.abbreviations`` so every existing import keeps
working.

wx-free, strict-typed.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.storage import write_json_atomic

if TYPE_CHECKING:
    from quill.core.abbreviations import Abbreviation, AbbreviationLibrary


def _one_of(value: object, allowed: tuple[str, ...], default: str) -> str:
    """*value* when it is one of *allowed*, else *default* (unknown values in a
    hand-edited file degrade to the safe setting rather than breaking the load)."""
    text = str(value) if value is not None else ""
    return text if text in allowed else default


def _app_names(value: object) -> tuple[str, ...]:
    """A stored ``apps`` list as normalised executable stems.

    Normalised on the way in rather than at match time: the file may be
    hand-edited, "Outlook.exe" and "outlook" are the same application, and
    comparing them on every keystroke would be doing this work thousands of
    times to reach the same answer.
    """
    if not isinstance(value, (list, tuple)):
        return ()
    names: list[str] = []
    for raw in value:
        name = str(raw or "").strip().lower()
        if name.endswith(".exe"):
            name = name[: -len(".exe")]
        if name and name not in names:
            names.append(name)
    return tuple(names)


def _aliases(value: object) -> tuple[str, ...]:
    """A stored list of extra triggers: strings, no blanks, no repeats."""
    if not isinstance(value, (list, tuple)):
        return ()
    found: list[str] = []
    for raw in value:
        trigger = str(raw or "").strip()
        if trigger and not any(c.isspace() for c in trigger) and trigger not in found:
            found.append(trigger)
    return tuple(found)


#: An entry's own delivery (IW-ORG-3); a group's is "type" or "paste" alone.
DELIVERY_MODES: tuple[str, ...] = ("inherit", "type", "paste")


def _group_delivery(value: object) -> dict[str, str]:
    """A stored ``group_delivery`` map, keeping only real groups and modes."""
    if not isinstance(value, dict):
        return {}
    return {
        str(group).strip(): str(mode)
        for group, mode in value.items()
        if str(group).strip() and mode in ("type", "paste")
    }


def _as_int(value: object) -> int:
    return int(value) if isinstance(value, int) and not isinstance(value, bool) else 0


def entry_from_dict(raw: dict[str, object]) -> Abbreviation:
    """One stored entry, every field defaulting: the library file and an export alike.

    Shared with Manage Abbreviations' Import, so an exported file brings every
    per-entry setting back rather than only the typed and expanded text.
    """
    from quill.core.abbreviations import SOUND_MODES, SPEAK_MODES, TRIGGER_MODES, Abbreviation

    return Abbreviation(
        id=str(raw.get("id") or uuid.uuid4()),
        abbreviation=str(raw.get("abbreviation", "")),
        expansion=str(raw.get("expansion", "")),
        case_sensitive=bool(raw.get("case_sensitive", False)),
        enabled=bool(raw.get("enabled", True)),
        description=str(raw.get("description", "")),
        # v2 per-entry settings. Every one defaults, so a v1 file
        # (which has none of these keys) loads unchanged.
        category=str(raw.get("category", "")),
        speak_mode=_one_of(raw.get("speak_mode"), SPEAK_MODES, "silent"),
        sound=_one_of(raw.get("sound"), SOUND_MODES, "inherit"),
        trailing_space=bool(raw.get("trailing_space", False)),
        triggers=_one_of(raw.get("triggers"), TRIGGER_MODES, "both"),
        usage_count=_as_int(raw.get("usage_count")),
        last_used=str(raw.get("last_used", "")),
        apps=_app_names(raw.get("apps")),
        aliases=_aliases(raw.get("aliases")),
        pattern=bool(raw.get("pattern", False)),
        anywhere=bool(raw.get("anywhere", False)),
        immediate=bool(raw.get("immediate", False)),
        deny_apps=_app_names(raw.get("deny_apps")),
        delivery=_one_of(raw.get("delivery"), DELIVERY_MODES, "inherit"),
    )


def entry_to_dict(a: Abbreviation) -> dict[str, object]:
    """One entry as it is stored, and as Export writes it (the same shape)."""
    return {
        "id": a.id,
        "abbreviation": a.abbreviation,
        "expansion": a.expansion,
        "case_sensitive": a.case_sensitive,
        "enabled": a.enabled,
        "description": a.description,
        "category": a.category,
        "speak_mode": a.speak_mode,
        "sound": a.sound,
        "trailing_space": a.trailing_space,
        "triggers": a.triggers,
        "usage_count": a.usage_count,
        "last_used": a.last_used,
        # Written only when set, so a library nobody has scoped
        # stays byte-for-byte what it was.
        **({"apps": list(a.apps)} if a.apps else {}),
        **({"aliases": list(a.aliases)} if a.aliases else {}),
        **({"pattern": True} if a.pattern else {}),
        **({"anywhere": True} if a.anywhere else {}),
        **({"immediate": True} if a.immediate else {}),
        **({"deny_apps": list(a.deny_apps)} if a.deny_apps else {}),
        **({"delivery": a.delivery} if a.delivery != "inherit" else {}),
    }


def load_abbreviation_library(data_dir: Path | None = None) -> AbbreviationLibrary:
    from quill.core import paths
    from quill.core.abbreviations import (
        _ABBREVIATIONS_FILE,
        AbbreviationLibrary,
        _make_default_library,
    )
    from quill.core.storage import read_json

    base = data_dir if data_dir is not None else paths.app_data_dir()
    path = base / _ABBREVIATIONS_FILE
    if not path.exists():
        return _make_default_library()
    # read_json returns its default (not a raise) on a corrupt/unreadable file.
    # Use a sentinel so a present-but-corrupt file degrades to the built-in
    # defaults rather than an empty library (passing default={} would look like
    # a valid-but-empty payload and silently wipe the user's abbreviations).
    corrupt = object()
    try:
        data = read_json(path, default=corrupt)
    except Exception:  # noqa: BLE001
        data = corrupt
    rows = data.get("abbreviations") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return _recover(path, _make_default_library(), defaults=True)
    version = data.get("version", 1)
    damaged = not isinstance(version, int) or isinstance(version, bool)
    abbreviations: list[Abbreviation] = []
    for raw in rows:
        if not isinstance(raw, dict):
            damaged = True
            continue
        try:
            abbreviations.append(entry_from_dict(raw))
        except Exception:  # noqa: BLE001 - keep the other entries and the original bytes
            damaged = True
    if rows and not abbreviations:
        return _recover(path, _make_default_library(), defaults=True)
    library = AbbreviationLibrary(
        version=version if type(version) is int else 1, abbreviations=abbreviations
    )
    groups = data.get("disabled_groups")
    if isinstance(groups, list):
        library.disabled_groups = [g.strip() for g in groups if isinstance(g, str) and g.strip()]
    library.group_delivery = _group_delivery(data.get("group_delivery"))
    return _recover(path, library, defaults=False) if damaged else library


def _recover(path: Path, library: AbbreviationLibrary, *, defaults: bool) -> AbbreviationLibrary:
    """Keep the exact input and queue Inkwell's one recovery notice."""
    from quill.core.settings_recovery import keep_damaged

    def said(copy: Path | None) -> str:
        message = (
            "Your abbreviation library could not be read, so Quill Inkwell started "
            "with its built-in abbreviations."
            if defaults
            else "Quill Inkwell recovered the readable parts of your abbreviation library."
        )
        if copy is None:
            return (
                f"{message} Your original file is still in {path.parent}. "
                "It could not be copied, so saving over it is blocked."
            )
        return f"{message} Your library was kept as {copy.name}, in {copy.parent}."

    copy = keep_damaged(path, app="Quill Inkwell", what="abbreviations", sentence=said)
    library._recovery = path.resolve(), copy
    return library


def save_abbreviation_library(library: AbbreviationLibrary, data_dir: Path | None = None) -> None:
    from quill.core import paths
    from quill.core.abbreviations import _ABBREVIATIONS_FILE, SCHEMA_VERSION

    base = data_dir if data_dir is not None else paths.app_data_dir()
    path = base / _ABBREVIATIONS_FILE
    recovery = library._recovery
    if recovery is not None and recovery[0] == path.resolve():
        copy = recovery[1]
        if copy is None or path.read_bytes() != copy.read_bytes():
            raise OSError(
                "Cannot safely replace the abbreviation library. Reopen it before saving."
            )
    payload: dict[str, object] = {
        "version": SCHEMA_VERSION,
        "abbreviations": [entry_to_dict(a) for a in library.abbreviations],
    }
    if library.disabled_groups:
        # Only when a group is off, so a file nobody switched a group in reads
        # exactly as it did; an older build ignores the key and expands all.
        payload["disabled_groups"] = sorted(library.disabled_groups, key=str.casefold)
    if library.group_delivery:
        # Only when a group has its own delivery, for the same reason.
        payload["group_delivery"] = dict(sorted(library.group_delivery.items()))
    write_json_atomic(path, payload)
    if recovery is not None and recovery[0] == path.resolve():
        library._recovery = None


def save_abbreviation_library_or_reload(
    library: AbbreviationLibrary,
    data_dir: Path | None = None,
) -> bool:
    """Save, or reload disk state and report failure without raising."""
    try:
        save_abbreviation_library(library, data_dir)
    except OSError:
        reloaded = load_abbreviation_library(data_dir)
        library.version = reloaded.version
        library.abbreviations = reloaded.abbreviations
        library.disabled_groups = reloaded.disabled_groups
        library.group_delivery = reloaded.group_delivery
        return False
    return True
