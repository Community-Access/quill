"""JSON encoding and decoding for Radio favorites; no filesystem writes."""

from __future__ import annotations

import math
import re
from typing import TYPE_CHECKING

from quill.core.arrange_presentation import NamedView, Presentation, ViewCollection
from quill.core.audio_enhance import clamp_eq_gain
from quill.core.radio.models import RadioStation
from quill.core.radio.station_tags import tags_from_json
from quill.core.radio.timeshift import normalise_station_minutes

if TYPE_CHECKING:
    from quill.core.radio.favorites import RadioFavoritesStore


def _coerce_float(value: object, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value) if value.strip() else default
        except ValueError:
            return default
    else:
        return default
    # NaN or infinity in a hand-edited or damaged file skips the field rather
    # than raising out of the whole load (#3396).
    return number if math.isfinite(number) else default


def _parse_favorites(raw: object) -> RadioFavoritesStore:
    """Build a store from the decoded JSON of a favorites file."""
    from quill.core.radio.favorites import FavoriteStation, RadioFavoritesStore

    entries = raw.get("favorites") if isinstance(raw, dict) else None
    store = RadioFavoritesStore()
    if isinstance(raw, dict):
        store.views = (
            ViewCollection.read(raw.get("arrangement_views"))
            if "arrangement_views" in raw
            else ViewCollection(NamedView(Presentation.read(raw.get("arrangement"))))
        )
        store.station_views = ViewCollection.read(raw.get("station_views"))
        raw_folders = raw.get("folders")
        for path in raw_folders if isinstance(raw_folders, list) else []:
            if isinstance(path, str) and path.strip():
                store.folders.append(path.strip().strip("/"))
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        station_data = entry.get("station")
        if not isinstance(station_data, dict):
            continue
        station = RadioStation.from_dict(station_data)
        if station is None:
            continue
        volume = int(_coerce_float(entry.get("volume_percent", -1), -1.0))
        store.favorites.append(
            FavoriteStation(
                station=station,
                folder=str(entry.get("folder", "")),
                custom=bool(entry.get("custom", False)),
                custom_name=str(entry.get("custom_name", "")),
                volume_percent=volume if 0 <= volume <= 100 else -1,
                has_sound_enhancement_override=bool(
                    entry.get("has_sound_enhancement_override", False)
                ),
                eq_bass_db=clamp_eq_gain(_coerce_float(entry.get("eq_bass_db"), 0.0)),
                eq_mid_db=clamp_eq_gain(_coerce_float(entry.get("eq_mid_db"), 0.0)),
                eq_treble_db=clamp_eq_gain(_coerce_float(entry.get("eq_treble_db"), 0.0)),
                compressor_enabled=bool(entry.get("compressor_enabled", False)),
                channel_mode=(
                    str(entry.get("channel_mode"))
                    if entry.get("channel_mode") in ("stereo", "mono", "left", "right")
                    else "stereo"
                ),
                night_mode_enabled=bool(entry.get("night_mode_enabled", False)),
                optilab_enabled=bool(entry.get("optilab_enabled", False)),
                optilab_mode=(
                    str(entry.get("optilab_mode"))
                    if entry.get("optilab_mode") in ("off", "podcast", "stream", "limiter")
                    else "off"
                ),
                optilab_input_db=_coerce_float(entry.get("optilab_input_db"), 0.0),
                optilab_auto_adapt=max(
                    0, min(100, int(_coerce_float(entry.get("optilab_auto_adapt"), 0.0)))
                ),
                optilab_exact=bool(entry.get("optilab_exact", False)),
                optilab_exact_live=bool(entry.get("optilab_exact_live", False)),
                timeshift_minutes=normalise_station_minutes(entry.get("timeshift_minutes", -1)),
                user_tags=tags_from_json(entry.get("user_tags")),
                portable_id=(
                    entry["portable_id"]
                    if isinstance(entry.get("portable_id"), str)
                    and re.fullmatch(r"[a-f0-9]{64}", entry["portable_id"])
                    else ""
                ),
            )
        )
    return store


def _payload(store: RadioFavoritesStore) -> dict:
    """The JSON a favorites file holds for *store*."""
    return {
        "folders": list(store.folders),
        "arrangement": store.presentation.write(),
        "arrangement_views": store.views.write(),
        "station_views": store.station_views.write(),
        "favorites": [
            {
                "station": favorite.station.to_dict(),
                "folder": favorite.folder,
                "custom": favorite.custom,
                "custom_name": favorite.custom_name,
                "volume_percent": favorite.volume_percent,
                "has_sound_enhancement_override": favorite.has_sound_enhancement_override,
                "eq_bass_db": favorite.eq_bass_db,
                "eq_mid_db": favorite.eq_mid_db,
                "eq_treble_db": favorite.eq_treble_db,
                "compressor_enabled": favorite.compressor_enabled,
                "channel_mode": favorite.channel_mode,
                "night_mode_enabled": favorite.night_mode_enabled,
                "optilab_enabled": favorite.optilab_enabled,
                "optilab_mode": favorite.optilab_mode,
                "optilab_input_db": favorite.optilab_input_db,
                "optilab_auto_adapt": favorite.optilab_auto_adapt,
                "optilab_exact": favorite.optilab_exact,
                "optilab_exact_live": favorite.optilab_exact_live,
                "timeshift_minutes": favorite.timeshift_minutes,
                "user_tags": list(favorite.user_tags),
                **({"portable_id": favorite.portable_id} if favorite.portable_id else {}),
            }
            for favorite in store.favorites
        ],
    }
