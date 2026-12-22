"""Favorites view commands in the Radio catalogue (View menu, beside Sort Favorites)."""

from __future__ import annotations

from quill.core.command_catalogue.spec import CommandSpec, Risk

_N = Risk.NEVER
_R = ("radio",)
_WHERE = "the View menu"

#: NEVER: they change how the Favorites tree is presented, or open a prompt,
#: and none is something a sentence should do on a confident guess.
FAVORITES_VIEW_ROWS: tuple[CommandSpec, ...] = (
    CommandSpec(
        "radio.favorites_show_hidden",
        "Show or Hide Hidden Favorite Stations",
        risk=_N,
        group="Favourites",
        where=_WHERE,
        apps=_R,
    ),
    CommandSpec(
        "radio.favorites_display_name",
        "Set a Favorite Station's Display Name",
        risk=_N,
        group="Favourites",
        where=_WHERE,
        apps=_R,
    ),
    CommandSpec(
        "radio.favorites_view_save",
        "Save the Favorites View",
        risk=_N,
        group="Favourites",
        where=_WHERE,
        apps=_R,
    ),
    CommandSpec(
        "radio.favorites_view_switch",
        "Switch to a Saved Favorites View",
        risk=_N,
        group="Favourites",
        where=_WHERE,
        apps=_R,
    ),
    CommandSpec(
        "radio.favorites_view_reset",
        "Reset the Favorites View",
        risk=_N,
        group="Favourites",
        where=_WHERE,
        apps=_R,
    ),
)
