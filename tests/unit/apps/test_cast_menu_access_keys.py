"""No two rows in one of QUILL Cast's built menus claim the same access key (#3147).

Windows does not press a duplicated mnemonic: it moves focus between the rows
that claim it and waits for Enter, so the letter stops being a shortcut for
every one of them and nothing says so. The source-level gate beside this one
(``tests/unit/ui/test_menu_item_access_keys.py``) sees only literals appended to
a local ``wx.Menu()`` inside one function. Cast's Podcasts and Episode menus are
filled through ``_area_row`` / ``_advanced_row`` and by helpers in four other
modules that receive the menu as a parameter, so that gate passed while Alt+E, L
landed on three rows.

This one asks the menus themselves. It builds the real ``PodcastsAppFrame`` over
an empty data folder and reads every menu and submenu of the bar it ends up
with, on the release gates of a public build, in both shapes a listener can
have: Simple menus and Advanced menus. That takes in the Help menu too, where
the rows shared with Quill Radio (``quill.ui.support_menu``) meet Cast's own.
The frame is never shown; ``cast_menus`` patches out everything that would
reach outside the process.
"""

from __future__ import annotations

import pytest

from tests.unit.docs.test_documented_menus_cast import (  # the real-frame fixture
    _SilentEngine,  # noqa: F401
    cast_menus,  # noqa: F401
)

wx = pytest.importorskip("wx")


def _mnemonic(label: str) -> str:
    """The access key a label claims, upper-cased, or ``""``. ``&&`` is a literal."""
    index = label.find("&")
    while index != -1 and label[index : index + 2] == "&&":
        index = label.find("&", index + 2)
    if index == -1 or index + 1 >= len(label):
        return ""
    return label[index + 1].upper()


def _clashes(items) -> list[str]:  # type: ignore[no-untyped-def]
    """Every access key two rows of one menu both claim, as readable lines."""
    by_menu: dict[tuple[str, ...], dict[str, list[str]]] = {}
    for item in items:
        if len(item.path) < 2:
            continue  # a menu-bar title: the bar gate's business
        letter = _mnemonic(item.path[-1])
        if letter:
            by_menu.setdefault(item.path[:-1], {}).setdefault(letter, []).append(item.path[-1])
    return sorted(
        f"{' > '.join(menu)}: Alt+{letter} is claimed by {sorted(set(labels))}"
        for menu, letters in by_menu.items()
        for letter, labels in letters.items()
        if len(set(labels)) > 1
    )


def test_no_built_cast_menu_claims_one_access_key_twice(cast_menus) -> None:  # noqa: F811
    found = {
        "Simple menus": _clashes(cast_menus.simple),
        "Advanced menus": _clashes(cast_menus.advanced),
    }
    assert not any(found.values()), "\n".join(
        f"{mode}:\n  " + "\n  ".join(lines) for mode, lines in found.items() if lines
    )


def test_the_scan_reads_the_rows_the_source_gate_cannot_see(cast_menus) -> None:  # noqa: F811
    """A scan that found no rows would pass everything."""
    labels = {item.path for item in cast_menus.advanced}
    # One row from each route the source-level gate is blind to: _area_row,
    # _advanced_row, and a helper in another module that is handed the menu.
    assert ("&Episode", "Chapter &List...") in labels
    assert ("&Podcasts", "&Import OPML...") in labels
    assert ("&Podcasts", "Carry My Place Between Machines...") in labels
    # And the shared Help rows, which arrive from ``quill.ui.support_menu``.
    assert ("&Help", "Activit&y...") in labels


def test_the_access_key_is_read_from_the_label() -> None:
    assert _mnemonic("Vi&deo") == "D"
    assert _mnemonic("Save && Close") == ""
    assert _mnemonic("Save && E&xit") == "X"
    assert _mnemonic("No key here") == ""
