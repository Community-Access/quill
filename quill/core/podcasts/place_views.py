"""Per-place presentation preferences stored with the library, not the device."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

KEY = "cast_place_views"


@dataclass(frozen=True, slots=True)
class PlaceView:
    counts: bool = True
    positions: bool = True

    @classmethod
    def read(cls, value: object) -> PlaceView:
        if not isinstance(value, dict):
            return cls()
        return cls(
            counts=value.get("counts") is not False,
            positions=value.get("positions") is not False,
        )

    def write(self, old: object = None) -> dict[str, Any]:
        result = dict(old) if isinstance(old, dict) else {}
        for key, value in (("counts", self.counts), ("positions", self.positions)):
            if value:
                result.pop(key, None)
            else:
                result[key] = False
        return result


def state(library: Any, scope: str) -> PlaceView:
    raw = library.extra_settings.get(KEY)
    return PlaceView.read(raw.get(scope)) if isinstance(raw, dict) else PlaceView()


def save(library: Any, scope: str, view: PlaceView) -> None:
    if not scope:
        raise ValueError("Choose a place first.")
    raw = library.extra_settings.get(KEY)
    values = dict(raw) if isinstance(raw, dict) else {}
    entry = view.write(values.get(scope))
    if entry:
        values[scope] = entry
    else:
        values.pop(scope, None)
    if values:
        library.extra_settings[KEY] = values
    else:
        library.extra_settings.pop(KEY, None)
