"""Winamp's classic key table, as the QUILL Player user guide prints it.

Moved out of :mod:`quill.ui.media.winamp_classic_table` (GATE-11, 2026-12-23),
which keeps the rows; this keeps how they are written down.

Pure data; no wx.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

__all__ = ["table_markdown"]

_WORDS = {
    "same": "Same",
    "alias": "Same, and a second key",
    "different": "Different",
    "none": "No Player equivalent",
}


def _cell(text: str) -> str:
    return text.replace("|", "/")


def table_markdown(rows: Iterable[Any]) -> str:
    """The rows (``ClassicKey``) as one Markdown table."""
    lines = [
        "| Window | Key | Winamp | QUILL Player | Match | Why | Winamp's way |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        if row.switch:
            way = "Can be switched in Preferences > Winamp Keys"
        elif row.fixed:
            way = f"Cannot be switched: {row.fixed}"
        else:
            way = ""
        lines.append(
            f"| {row.window} | {_cell(row.key)} | {_cell(row.winamp)} | {_cell(row.player)} "
            f"| {_WORDS[row.verdict]} | {_cell(row.note)} | {_cell(way)} |"
        )
    return "\n".join(lines)
