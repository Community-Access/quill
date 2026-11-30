"""Hiding the last shown place is refused: Cast would have nowhere to start."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.podcasts import places as places_model
from quill.ui.podcasts.places_chooser import PlacesChooser


def _chooser(said: list[str], layout: places_model.PlacesLayout) -> PlacesChooser:
    chooser = object.__new__(PlacesChooser)
    chooser._layout = layout
    chooser._enabled = lambda _area: True
    chooser._names = {}
    chooser._announce = said.append
    chooser._label_for = lambda place_id: place_id
    chooser._fill = lambda **_k: None
    chooser._list = SimpleNamespace(GetSelection=lambda: 0)
    return chooser


def test_the_last_shown_place_cannot_be_hidden() -> None:
    rows = places_model.visible(places_model.PlacesLayout(), include_hidden=True)
    only = rows[0].id
    layout = places_model.PlacesLayout(
        places_model.DEFAULT_ORDER, frozenset(r.id for r in rows if r.id != only)
    )
    said: list[str] = []
    chooser = _chooser(said, layout)
    chooser._on("hide")
    assert only not in chooser._layout.hidden
    assert "at least one place" in said[-1]
