"""Every app's menu bar with every optional area on: no key is claimed twice.

QUILL Cast's menus clashed only with every Customize Features area switched on
(``test_cast_all_areas_menu_keys.py``, 2026-12-14): the bar a gate happens to
build is the default one, and an area that is off is simply not built, so a
clash between two optional rows hides from every other gate. This holds the
rest of the family to the same check, on the *largest* bar each app can show:

* **QUILL**: every feature of every profile on (``FeatureManager.state_for``
  answers ``on``), the experimental GLOW and Table Studio rows on, and the
  advanced AI experience;
* **QUILL Lite**: every area of its command table on;
* **Quill Radio** and **Quill Weather**: every Customize Features area on
  (``AppFeatureSettings``), and Radio's ``future.*`` rows (Spotify, YouTube
  sign-in, the Quillins menu) on;
* **QUILL Scan**: Show beta features on;
* **Quill Converter**: Preferences > Auphonic (beta) on, which puts the four
  Auphonic rows and their keys in the Convert menu;
* every other app (Studio, the Media Player, Inkwell, Beacon,
  Capture, QuillVille, Transcribe, Social, Quill Press, Quill GitHub and the
  two Workbench windows): the same feature switch, which reaches any row
  gated on a shared feature, so a row added behind a switch later is covered
  without anyone remembering to come here.

QUILL Cast keeps its own test (it also turns Advanced menus on).

Three checks on each bar, as in Cast's: no chord on two rows (compared
canonically, as the Keyboard Manager does), every chord one wx can parse, and
no access letter twice within one menu.
"""

from __future__ import annotations

import collections
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from tests.unit.apps.test_scan_menus import window as scan_window  # noqa: F401
from tests.unit.docs.menu_claims import MenuItem, items_from_wx_menu_bar
from tests.unit.ui.test_family_settings_and_palette_keys import (  # noqa: F401
    _SHELLS,
    beacon_items,
    beacon_menu_bar,
    capture_items,
    converter_items,
    github_workbench_items,
    inkwell_items,
    quillville_items,
    quillville_menu_bar,
    radio_items,
    radio_menu_bar,
    shell_items,
    social_items,
    social_menu_bar,
    weather_items,
    wordpress_workbench_items,
)
from tests.unit.ui.test_menu_accelerators import _isolated_profile  # noqa: F401

wx = pytest.importorskip("wx")

#: Every app this walks, with the fixture its bar comes from.
APPS = (
    "quill",
    "lite",
    "radio",
    "weather",
    "scan",
    "studio",
    "player",
    "inkwell",
    "converter",
    "beacon",
    "capture",
    "quillville",
    "transcribe",
    "social",
    "press",
    "github",
    "github_workbench",
    "wordpress_workbench",
)


@pytest.fixture
def everything_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every shared feature and every Customize Features area answers "on"."""
    from quill.core import features as features_mod
    from quill.core.app_features import AppFeatureSettings

    monkeypatch.setattr(
        features_mod.FeatureManager,
        "state_for",
        lambda self, _feature_id: features_mod.FEATURE_STATE_ON,
    )
    monkeypatch.setattr(AppFeatureSettings, "is_enabled", lambda self, _area_id: True)


@pytest.fixture
def quill_everything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[MenuItem]:
    from tests.unit.docs.test_documented_menus_quill import _build

    return _build(tmp_path / "quill", monkeypatch, everything=True)


@pytest.fixture
def lite_everything() -> list[MenuItem]:
    from tests.unit.docs.test_documented_menus_lite import _everything

    return _everything()


@pytest.fixture
def scan_everything(scan_window) -> list[MenuItem]:  # noqa: F811
    scan_window.options = replace(scan_window.options, beta_features=True)
    scan_window.show_beta_rows()
    assert scan_window.beta_shown
    return items_from_wx_menu_bar(scan_window.GetMenuBar())


@pytest.fixture
def converter_everything(
    quill_data_dir, monkeypatch: pytest.MonkeyPatch
) -> Iterator[list[MenuItem]]:
    """Quill Converter with Auphonic (beta) checked, the way Preferences checks it."""
    from tests.wx_session import shared_wx_app

    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps import converter as converter_app
    from quill.apps.converter_preferences import set_auphonic_beta

    monkeypatch.setattr(converter_app, "_find_ffmpeg", lambda: None)
    app = shared_wx_app()
    frame = converter_app.QuillConverterFrame(safe_mode=True)
    monkeypatch.setattr(frame, "_announce", lambda *_a, **_k: None)
    try:
        set_auphonic_beta(frame, True)
        assert frame._auphonic_shown
        yield items_from_wx_menu_bar(frame.frame.GetMenuBar())
    finally:
        frame._ipc_timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()
        del app


_OWN = {
    "quill": "quill_everything",
    "lite": "lite_everything",
    "scan": "scan_everything",
    "converter": "converter_everything",
}


def _items(app: str, request: pytest.FixtureRequest) -> list[MenuItem]:
    if app in _OWN:
        return request.getfixturevalue(_OWN[app])
    if app in _SHELLS:
        return request.getfixturevalue("shell_items")(app)
    return request.getfixturevalue(f"{app}_items")


@pytest.fixture(params=APPS)
def all_areas(request: pytest.FixtureRequest, everything_on) -> Iterator[tuple[str, list]]:  # type: ignore[no-untyped-def]
    yield request.param, _items(request.param, request)


def _plain(title: str) -> str:
    return title.replace("&", "")


def _rows(items: list[MenuItem]) -> list[MenuItem]:
    """The rows that run something: leaves, not the submenu titles above them."""
    parents = {item.path[:-1] for item in items}
    return [item for item in items if len(item.path) > 1 and item.path not in parents]


def _access_key(title: str) -> str:
    match = re.search(r"(?<!&)&([^&\s])", title.replace("&&", ""))
    return match.group(1).lower() if match else ""


def test_no_chord_is_claimed_twice_with_every_area_on(all_areas) -> None:
    from quill.core.keymap_query import canonical_binding

    app, items = all_areas
    claimed: dict[str, list[str]] = collections.defaultdict(list)
    for item in _rows(items):
        if item.key:
            where = " > ".join(_plain(part) for part in item.path)
            claimed[canonical_binding(item.key) or item.key].append(where)
    duplicated = {key: rows for key, rows in claimed.items() if len(rows) > 1}
    assert duplicated == {}, f"{app}: chords claimed twice: {duplicated}"


def test_every_chord_with_every_area_on_is_one_wx_can_bind(all_areas) -> None:
    app, items = all_areas
    unparsable = []
    for item in _rows(items):
        if not item.key:
            continue
        entry = wx.AcceleratorEntry()
        if not entry.FromString(f"x\t{item.key}"):
            unparsable.append(f"{' > '.join(item.path)} ({item.key})")
    assert unparsable == [], f"{app}: wx cannot bind these: " + "; ".join(unparsable)


#: Menus whose access letters are not held here, and why: ``(app, menu)``.
#: Everywhere else, every app's every menu is.
MENUS_OUT_OF_LETTERS = {
    ("radio", "Station"): "longer than the alphabet (38 rows with every area on), "
    "so letters are shared by design (test_menu_accelerators._UNIQUE_LETTER_APPS)",
    ("radio", "Playback"): "longer than the alphabet (34 rows with every area on)",
    ("radio", "Help"): "26 rows, none of which has a J or a Z in its name, and every "
    "row must carry a letter (test_menu_accelerators), so two must share",
}

#: The two Workbench windows build their bars from a table
#: (``quill.core.workbench.menus``); their letters are read from its structure,
#: because the flattened rows the other checks use lose the submenus.
_TABLES = {
    "github_workbench": "quill.core.github.workbench_window_menu",
    "wordpress_workbench": "quill.core.wordpress.workbench_window_menu",
}


def _table_letter_items(app: str) -> list[MenuItem]:
    import importlib

    from quill.core.workbench.menus import MenuRow, MenuSub

    items: list[MenuItem] = []
    for menu in importlib.import_module(_TABLES[app]).WINDOW_MENU:
        items.append(MenuItem((menu.title,), ""))
        for row in menu.rows:
            if isinstance(row, MenuRow):
                items.append(MenuItem((menu.title, row.label), row.key))
            elif isinstance(row, MenuSub):
                items.append(MenuItem((menu.title, row.title), ""))
                items.extend(
                    MenuItem((menu.title, row.title, inner.label), inner.key)
                    for inner in row.rows
                    if inner is not None
                )
    return items


def test_menus_out_of_letters_say_why() -> None:
    assert {app for app, _menu in MENUS_OUT_OF_LETTERS} <= set(APPS)
    assert all(reason for reason in MENUS_OUT_OF_LETTERS.values())


@pytest.mark.parametrize("app", sorted(_TABLES))
def test_a_workbench_table_passes_its_own_gate(app: str) -> None:
    import importlib

    from quill.core.workbench.menus import problems

    assert problems(importlib.import_module(_TABLES[app]).WINDOW_MENU) == []


def test_no_access_letter_is_shared_within_one_menu_with_every_area_on(all_areas) -> None:
    app, items = all_areas
    if app in _TABLES:
        items = _table_letter_items(app)
    siblings: dict[tuple[str, ...], dict[str, list[str]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )
    for item in items:
        key = _access_key(item.path[-1])
        if key:
            siblings[item.path[:-1]][key].append(_plain(item.path[-1]))
    shared = []
    for path, letters in siblings.items():
        where = " > ".join(_plain(p) for p in path)
        if (app, where) in MENUS_OUT_OF_LETTERS:
            continue
        for key, rows in letters.items():
            if len(rows) > 1:
                shared.append(f"{where or '(menu bar)'}: {key!r} on {rows}")
    assert shared == [], f"{app}: one letter, two rows: " + "; ".join(shared)
