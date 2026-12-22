"""Per-place presentation preferences stored with the library, not the device."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

KEY = "cast_place_views"
SORTS = ("", "date_newest", "date_oldest", "title_az", "title_za", "duration_longest", "duration_shortest", "unplayed_first", "season_episode")
GROUPS = ("", "flat", "grouped")


@dataclass(frozen=True, slots=True)
class PlaceView:
    counts: bool = True
    positions: bool = True
    sort: str = ""
    grouping: str = ""
    finished: bool = True

    @classmethod
    def read(cls, value: object) -> PlaceView:
        if not isinstance(value, dict):
            return cls()
        return cls(
            counts=value.get("counts") is not False,
            positions=value.get("positions") is not False,
            sort=value.get("sort") if value.get("sort") in SORTS else "",
            grouping=value.get("grouping") if value.get("grouping") in GROUPS else "",
            finished=value.get("finished") is not False,
        )

    def write(self, old: object = None) -> dict[str, Any]:
        result = dict(old) if isinstance(old, dict) else {}
        for key, value in (("counts", self.counts), ("positions", self.positions), ("finished", self.finished)):
            if value:
                result.pop(key, None)
            else:
                result[key] = False
        for key, value in (("sort", self.sort), ("grouping", self.grouping)):
            if value:
                result[key] = value
            else:
                result.pop(key, None)
        return result


def state(library: Any, scope: str) -> PlaceView:
    raw = getattr(library, "extra_settings", {}).get(KEY)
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


def columns(library: Any, scope: str, default: Any) -> Any:
    """Read the per-place override, retaining the app's global default otherwise."""
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import EPISODES

    raw = getattr(library, "extra_settings", {}).get(KEY)
    raw = raw.get(scope) if isinstance(raw, dict) else None
    raw = raw.get("columns") if isinstance(raw, dict) else None
    if not isinstance(raw, dict):
        return default.copy()
    return ColumnLayouts.from_dict({EPISODES.id: EPISODES}, raw)


def save_columns(library: Any, scope: str, layout: Any) -> None:
    from quill.core.podcasts.list_columns import EPISODES

    if not scope:
        raise ValueError("Choose a place first.")
    raw = library.extra_settings.get(KEY)
    values = dict(raw) if isinstance(raw, dict) else {}
    existing = values.get(scope)
    entry = dict(existing) if isinstance(existing, dict) else {}
    entry["columns"] = {EPISODES.id: layout.to_dict()[EPISODES.id]}
    values[scope] = entry
    library.extra_settings[KEY] = values
