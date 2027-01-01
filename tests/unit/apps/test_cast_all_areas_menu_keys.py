"""QUILL Cast's menu bar with every feature area on: no key is claimed twice.

Cast builds most of its rows through ``_area_row`` (an area switched off in
Customize Features is simply not built) and ``_advanced_row`` (Simple menus
leave the row out). So the menu bar a gate happens to build is one of many,
and the shape that matters is the *largest*: every area on, Advanced Features
on. Built that way on 2026-12-14, it had Add Personal Audio and Chapter List
both on Ctrl+Alt+L -- one of the pair silently never fired, and nothing said
so, because ``test_menu_accelerators.py`` does not walk Cast at all and Cast's
documented-menus gate compares documents with the menus rather than the
menus with each other.

Three checks over that bar:

* no chord is claimed by two rows anywhere on it (compared canonically, as the
  Keyboard Manager does, so modifier order cannot hide a pair);
* every chord is one ``wx.AcceleratorEntry`` can parse, since wx drops the rest
  with a warning and leaves the menu advertising a key that does nothing;
* within any one menu (each submenu on its own), no access letter is claimed
  twice -- pressing a shared letter only moves to the row, so the
  one-key-at-a-time path stops a key short.

Not ``machine_global``: everything that would reach outside the process is
patched out before the frame is built, as in ``test_documented_menus_cast.py``.
"""

from __future__ import annotations

import collections
import re
from pathlib import Path

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


class _SilentEngine:
    """Stands in for the announcement engine, which probes the live reader."""

    def __init__(self, *_a, **_k) -> None:
        pass

    def __getattr__(self, _name):
        return lambda *_a, **_k: None


@pytest.fixture
def cast_all_areas_bar(quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch):
    """Cast's real menu bar with every area on and Advanced Features on."""
    from tests.unit.apps.conftest import _close_cast_frame

    app = wx.GetApp() or shared_wx_app()  # held: an unreferenced App is collected
    from quill.apps.podcasts import PodcastsAppFrame

    for name in (
        "_check_at_launch",
        "_start_folder_watching",
        "_maybe_resume_last_episode",
        "_maybe_check_updates_on_startup",
        "_cast_launch_notices",
        "_reload_global_hotkeys",
        "_say_launch_digest",
        "_register_media_keys",
        "_ensure_tray_icon",
        "_announce",
    ):
        monkeypatch.setattr(PodcastsAppFrame, name, lambda self, *a, **kw: None)
    monkeypatch.setattr(PodcastsAppFrame, "_register_tray_hotkey", lambda self, _chord: True)
    monkeypatch.setattr("quill.ui.app_shell.AnnouncementEngine", _SilentEngine)
    monkeypatch.setattr("quill.ui.app_shell.init_app_sound", lambda *_a, **_k: None)
    monkeypatch.setattr("quill.ui.app_sounds.apply", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "quill.platform.windows.launch_heal.heal_in_background", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.podcasts.first_run_dialog.maybe_run_first_run", lambda h: False)
    monkeypatch.setattr("quill.ui.podcasts.interface_profiles.offer_once", lambda _host: None)
    monkeypatch.setattr("quill.ui.sync_places_command.sync_at_launch", lambda h: False)
    monkeypatch.setattr(
        "quill.ui.data_folder_dialog.surface_data_folder_startup", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.updates.started.confirm_for_shell", lambda *_a, **_k: None)

    previous_loop = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    frame = PodcastsAppFrame()
    try:
        # Every area on: a profile stores only what it takes away.
        frame._cast_app_features().disabled.clear()
        frame._podcast_history.menu_mode = "advanced"
        frame._build_menu_bar()
        yield frame.frame.GetMenuBar()
    finally:
        assert app is not None
        from quill.ui.dialog_contract import set_transition_announcement_policy

        set_transition_announcement_policy(None)
        try:
            _close_cast_frame(frame, loop=loop)
        finally:
            wx.EventLoop.SetActive(previous_loop)


def _rows(menu, path, out) -> None:
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        label = item.GetItemLabel()
        where = f"{path} > {label.split(chr(9))[0].replace('&', '')}"
        sub = item.GetSubMenu()
        if sub is not None:
            _rows(sub, where, out)
            continue
        out.append((where, label))


def _all_rows(bar) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for index in range(bar.GetMenuCount()):
        _rows(bar.GetMenu(index), bar.GetMenuLabel(index).replace("&", ""), out)
    return out


def _menus(bar):
    """Every menu on the bar, each submenu on its own, with where it is."""
    out = []

    def walk(menu, path):
        out.append((path, menu))
        for item in menu.GetMenuItems():
            sub = item.GetSubMenu()
            if sub is not None:
                walk(sub, f"{path} > {item.GetItemLabel().split(chr(9))[0].replace('&', '')}")

    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index), bar.GetMenuLabel(index).replace("&", ""))
    return out


def _access_key(label: str) -> str:
    match = re.search(r"(?<!&)&([^&\s])", label.split(chr(9))[0].replace("&&", ""))
    return match.group(1).lower() if match else ""


def test_no_chord_is_claimed_twice_with_every_area_on(cast_all_areas_bar) -> None:
    from quill.core.keymap_query import canonical_binding

    claimed: dict[str, list[str]] = collections.defaultdict(list)
    for where, label in _all_rows(cast_all_areas_bar):
        _text, tab, key = label.partition(chr(9))
        if tab and key.strip():
            claimed[canonical_binding(key.strip()) or key.strip()].append(where)
    duplicated = {key: rows for key, rows in claimed.items() if len(rows) > 1}
    assert duplicated == {}, f"Cast chords claimed twice: {duplicated}"


def test_every_chord_with_every_area_on_is_one_wx_can_bind(cast_all_areas_bar) -> None:
    unparsable = []
    for where, label in _all_rows(cast_all_areas_bar):
        _text, tab, key = label.partition(chr(9))
        if not tab or not key.strip():
            continue
        entry = wx.AcceleratorEntry()
        if not entry.FromString(label):
            unparsable.append(f"{where} ({key})")
    assert unparsable == [], "wx cannot bind these: " + "; ".join(unparsable)


def test_no_access_letter_is_shared_within_one_menu_with_every_area_on(
    cast_all_areas_bar,
) -> None:
    shared = []
    for path, menu in _menus(cast_all_areas_bar):
        letters: dict[str, list[str]] = collections.defaultdict(list)
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            key = _access_key(item.GetItemLabel())
            if key:
                letters[key].append(item.GetItemLabel().split(chr(9))[0].replace("&", ""))
        shared += [f"{path}: {key!r} on {rows}" for key, rows in letters.items() if len(rows) > 1]
    assert shared == [], "one letter, two rows: " + "; ".join(shared)


#: A row gesture written in its label, "Add to Collectio&n... (Alt+Shift+U)":
#: the View > Arrange rows that ui/podcasts/arrange.handle_key answers itself.
_ROW_GESTURE = re.compile(r"\((Alt\+Shift\+[A-Z0-9])\)\s*$")


def test_app_sounds_and_add_to_collection_each_keep_a_key_of_their_own(
    cast_all_areas_bar,
) -> None:
    """Alt+Shift+M is App Sounds, the family's key in every app (rule 2).

    Until 2026-12-26 it was also Add to Collection, and in Places, the tree and
    the episode lists the Arrange row gesture answered first, so App Sounds
    never fired there. Add to Collection is Alt+Shift+U now.
    """
    from quill.ui.podcasts import place_shortcuts

    labels = {where: label for where, label in _all_rows(cast_all_areas_bar)}
    assert labels["Playback > Sound > App Sounds"].endswith("\tAlt+Shift+M")
    collection = [w for w in labels if w.startswith("View > Arrange > Add to Collection...")]
    assert collection == ["View > Arrange > Add to Collection... (Alt+Shift+U)"], collection
    assert place_shortcuts.GESTURES[ord("U")] == "collection"
    assert ord("M") not in place_shortcuts.GESTURES


def test_no_row_gesture_takes_a_chord_a_menu_row_shows(cast_all_areas_bar) -> None:
    """A row gesture is answered before the menu bar in a list, so a menu row on
    the same chord silently never fires there -- the shape of the App Sounds
    clash, which the chord check above could not see because the gesture is
    written in parentheses rather than after a tab."""
    from quill.core.keymap_query import canonical_binding

    rows = _all_rows(cast_all_areas_bar)
    chords = {
        canonical_binding(key.strip()) or key.strip(): where
        for where, label in rows
        for _text, tab, key in [label.partition(chr(9))]
        if tab and key.strip()
    }
    taken = []
    for where, label in rows:
        match = _ROW_GESTURE.search(label.split(chr(9))[0])
        if match:
            chord = canonical_binding(match.group(1)) or match.group(1)
            if chord in chords:
                taken.append(f"{where} ({match.group(1)}) takes {chords[chord]}")
    assert taken == [], "; ".join(taken)


def test_no_menu_label_carries_an_appended_access_letter(cast_all_areas_bar) -> None:
    """ "Browse Podcasts... (&G)" showed and read as "Browse Podcasts (G)": a
    letter the title does not contain, beside the chord that is the row's real
    route. Where no letter of the title is free the row has no access letter
    (GATE-14); where one is, it is marked in the title."""
    appended = re.compile(r"\(&[^&\s]\)")
    stray = [
        where
        for where, label in _all_rows(cast_all_areas_bar)
        if appended.search(label.split(chr(9))[0])
    ]
    assert stray == [], "appended access letters: " + "; ".join(stray)
    labels = {where: label for where, label in _all_rows(cast_all_areas_bar)}
    assert labels["Episode > Now Playing..."].startswith("Now &Playing...\t")
    assert labels["Podcasts > Browse Podcasts..."].startswith("&Browse Podcasts...\t")
    assert labels["Podcasts > Open Episode Link..."].startswith("Open Episode &Link...\t")
