"""Named command references only; dispatch always uses the live command registry."""

from __future__ import annotations

from typing import Any

from quill.core.arrange import ordered

KEY = "cast_my_commands"
PINS = "cast_context_command_pins"


def normalize(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, (list, tuple)):
        return ()
    return tuple(dict.fromkeys(item for item in raw if isinstance(item, str) and item))


def selected(library: Any) -> tuple[str, ...]:
    return normalize(getattr(library, "extra_settings", {}).get(KEY))


def save(library: Any, ids: object) -> None:
    values = normalize(ids)
    if values:
        library.extra_settings[KEY] = list(values)
    else:
        library.extra_settings.pop(KEY, None)


def pins(library: Any, context: str) -> tuple[str, ...]:
    values = getattr(library, "extra_settings", {}).get(PINS)
    return normalize(values.get(context)) if isinstance(values, dict) else ()


def pin(library: Any, context: str, key: str) -> None:
    if not context or not key:
        raise ValueError("Choose a command and row context first.")
    raw = library.extra_settings.get(PINS)
    values = dict(raw) if isinstance(raw, dict) else {}
    values[context] = list(ordered((*pins(library, context), key), (key,)))
    library.extra_settings[PINS] = values


def clear(library: Any, context: str) -> None:
    raw = library.extra_settings.get(PINS)
    values = dict(raw) if isinstance(raw, dict) else {}
    values.pop(context, None)
    if values:
        library.extra_settings[PINS] = values
    else:
        library.extra_settings.pop(PINS, None)


def visible_commands(registry: Any, features: Any, ids: tuple[str, ...]) -> list[Any]:
    if not ids:
        return []
    visible = {cmd.id: cmd for cmd in registry.list(features)}
    return [visible[key] for key in ids if key in visible]
