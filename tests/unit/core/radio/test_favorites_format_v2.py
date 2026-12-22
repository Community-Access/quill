"""radio.favorites version 2 (the arrangement) reads every version 1 file.

data_formats.py records version 2 as readable by version 1 with losses; this is
the other direction: a file written before Favorites had an arrangement loads
its stations unchanged, with the default view, and the new keys round-trip.
"""

from __future__ import annotations

import json
from pathlib import Path

from quill.core.arrange_presentation import Presentation
from quill.core.radio.favorites import (
    FavoriteStation,
    RadioFavoritesStore,
    load_favorites,
    save_favorites,
)
from quill.core.radio.models import RadioStation

_V1_FILE = {
    "folders": ["Morning"],
    "favorites": [
        {"station": {"name": "WQXR", "stream_url": "https://s/wqxr"}, "folder": "Morning"},
        {"station": {"name": "KEXP", "stream_url": "https://s/kexp"}, "custom_name": "Seattle"},
    ],
}


def test_a_version_1_file_loads_every_station_with_the_default_view(tmp_path: Path) -> None:
    (tmp_path / "radio_favorites.json").write_text(json.dumps(_V1_FILE), encoding="utf-8")

    store = load_favorites(tmp_path)

    assert [f.station.name for f in store.favorites] == ["WQXR", "KEXP"]
    assert store.folders == ["Morning"]
    assert store.favorites[1].custom_name == "Seattle"
    assert store.presentation == Presentation()
    assert store.views.saved == () and store.station_views.saved == ()


def test_the_pre_views_arrangement_key_becomes_the_active_view(tmp_path: Path) -> None:
    raw = dict(_V1_FILE, arrangement={"pinned": ["x"], "hidden": ["y"]})
    (tmp_path / "radio_favorites.json").write_text(json.dumps(raw), encoding="utf-8")

    store = load_favorites(tmp_path)

    assert store.presentation.rows.pinned == ("x",)
    assert store.presentation.hidden == ("y",)


def test_pins_hidden_rows_and_saved_views_survive_a_save(tmp_path: Path) -> None:
    store = RadioFavoritesStore(
        favorites=[
            FavoriteStation(station=RadioStation(name=n, stream_url=f"https://s/{n}"))
            for n in ("A", "B")
        ]
    )
    first, second = (f.key for f in store.favorites)
    store.presentation = store.presentation.toggle_pin(first).set_hidden(second, True)
    store.views = store.views.save("Evening")
    save_favorites(tmp_path, store)

    again = load_favorites(tmp_path)

    assert again.presentation.rows.pinned == (first,)
    assert again.presentation.hidden == (second,)
    assert [name for name, _view in again.views.saved] == ["Evening"]
    assert [f.station.name for f in again.favorites] == ["A", "B"]
