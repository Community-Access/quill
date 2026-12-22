"""Per-place presentation preferences stored with the library, not the device."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

KEY = "cast_place_views"
SORTS = (
    "",
    "date_newest",
    "date_oldest",
    "title_az",
    "title_za",
    "duration_longest",
    "duration_shortest",
    "unplayed_first",
    "season_episode",
)
GROUPS = ("", "flat", "grouped", "folder", "day")
DATE_STYLES = ("", "short", "long")
DURATION_STYLES = ("", "short", "long")


@dataclass(frozen=True, slots=True)
class PlaceView:
    counts: bool = True
    positions: bool = True
    sort: str = ""
    grouping: str = ""
    finished: bool = True
    date_style: str = ""
    duration_style: str = ""

    @classmethod
    def read(cls, value: object) -> PlaceView:
        if not isinstance(value, dict):
            return cls()

        def choice(key: str, allowed: Collection[str]) -> str:
            raw = value.get(key)
            return raw if isinstance(raw, str) and raw in allowed else ""

        return cls(
            counts=value.get("counts") is not False,
            positions=value.get("positions") is not False,
            sort=choice("sort", SORTS),
            grouping=choice("grouping", GROUPS),
            finished=value.get("finished") is not False,
            date_style=choice("date_style", DATE_STYLES),
            duration_style=choice("duration_style", DURATION_STYLES),
        )

    def write(self, old: object = None) -> dict[str, Any]:
        result = dict(old) if isinstance(old, dict) else {}
        for key, value in (
            ("counts", self.counts),
            ("positions", self.positions),
            ("finished", self.finished),
        ):
            if value:
                result.pop(key, None)
            else:
                result[key] = False
        for key, text in (
            ("sort", self.sort),
            ("grouping", self.grouping),
            ("date_style", self.date_style),
            ("duration_style", self.duration_style),
        ):
            if text:
                result[key] = text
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


def row_format(view: PlaceView, values: dict[str, str], episode: Any) -> dict[str, str]:
    """Apply optional wording without changing the stored feed or episode."""
    from quill.core.podcasts.published_date import parse_published
    from quill.core.podcasts.row_speech import format_length, format_published

    if not (view.date_style or view.duration_style):
        return values
    result = dict(values)
    if view.date_style:
        date = parse_published(episode.published)
        if view.date_style == "long":
            result["published"] = f"{date.day} {date.strftime('%B')} {date.year}" if date else ""
        elif view.date_style == "short":
            result["published"] = format_published(episode.published)
    if view.duration_style:
        seconds = episode.duration_seconds
        if view.duration_style == "long":
            result["duration"] = format_length(seconds)
        elif view.duration_style == "short" and seconds > 0:
            hours, remainder = divmod(seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            result["duration"] = (
                f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"
            )
    return result


def speech_layout(library: Any, scope: str, default: Any = None) -> Any:
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import EPISODES

    raw = getattr(library, "extra_settings", {}).get(KEY)
    raw = raw.get(scope) if isinstance(raw, dict) else None
    raw = raw.get("speech") if isinstance(raw, dict) else None
    if not isinstance(raw, dict):
        return default.copy() if default is not None else None
    return ColumnLayouts.from_dict({EPISODES.id: EPISODES}, raw)


def save_speech(library: Any, scope: str, layout: Any | None) -> None:
    from quill.core.podcasts.list_columns import EPISODES

    if not scope:
        raise ValueError("Choose a place first.")
    raw = library.extra_settings.get(KEY)
    values = dict(raw) if isinstance(raw, dict) else {}
    existing = values.get(scope)
    entry = dict(existing) if isinstance(existing, dict) else {}
    if layout is None:
        entry.pop("speech", None)
    else:
        entry["speech"] = {EPISODES.id: layout.to_dict()[EPISODES.id]}
    if entry:
        values[scope] = entry
    else:
        values.pop(scope, None)
    if values:
        library.extra_settings[KEY] = values
    else:
        library.extra_settings.pop(KEY, None)


def spoken_row(layout: Any, values: dict[str, str]) -> str:
    from quill.core.media.list_columns import preview_row
    from quill.core.podcasts.list_columns import EPISODES

    return preview_row(layout.columns(EPISODES.id), values)
