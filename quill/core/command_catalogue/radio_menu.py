"""Catalogue rows for Radio menu items that carry no other command row.

Split from ``radio.py`` so that file, a flat table already at its size budget,
does not grow (GATE-11). Each row is NEVER: connecting an account and opening
the extension manager are not things a spoken request may do.
"""

from __future__ import annotations

from quill.core.command_catalogue.spec import CommandSpec, Risk

__all__ = ["RADIO_MENU_ROWS"]

_N = Risk.NEVER
_R = ("radio",)

RADIO_MENU_ROWS: tuple[CommandSpec, ...] = (
    CommandSpec(
        "radio.connect_youtube_account",
        "Connect YouTube Account",
        risk=_N,
        group="Stations",
        where="the Station menu",
        apps=_R,
    ),
    CommandSpec(
        "radio.disconnect_youtube_account",
        "Disconnect YouTube Account",
        risk=_N,
        group="Stations",
        where="the Station menu",
        apps=_R,
    ),
    CommandSpec(
        "tools.quillins_manager",
        "Manage Quillins",
        risk=_N,
        group="Tools",
        where="the Quillins menu",
        apps=_R,
    ),
)
