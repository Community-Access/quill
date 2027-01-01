"""Cast's menus, as each interface profile shows them, on the real frame.

``fixtures/cast_profile_menus.json`` is the agreed list, row by row, for Simple,
Standard and Advanced. ``fixtures/cast_menus_before_regrouping.json`` is the bar
before the rows were grouped: every command on it must still be somewhere.
"""

from __future__ import annotations

import collections
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import interface_profiles as profiles
from tests.unit.apps import cast_menu_rows as cast_rows

wx = pytest.importorskip("wx")

_FIXTURES = Path(__file__).parent / "fixtures"
_AGREED = json.loads((_FIXTURES / "cast_profile_menus.json").read_text(encoding="utf-8"))
_BEFORE = json.loads((_FIXTURES / "cast_menus_before_regrouping.json").read_text(encoding="utf-8"))

#: Rows that come and go with the computer, so no list can name them.
_LOCAL = ("Dictate Here", "Release Channel", "Podcasts: ")


def _plain(row: str) -> str:
    row = row.removesuffix(" [dimmed]").split("\t")[0]
    row = row.replace("&&", "\0").replace("&", "").replace("\0", "&")
    return re.sub(r" \((Ctrl|Alt|Shift|Escape)[^)]*\)$", "", row)


def _leaf(row: str) -> str:
    return row.rpartition(" > ")[2]


def _plain_rows(rows: list[str]) -> list[str]:
    plain = [_plain(row) for row in rows if not row.endswith(cast_rows.SEPARATOR)]
    return [row for row in plain if not _leaf(row).startswith(_LOCAL)]


def _key(row: str) -> str:
    return row.removesuffix(" [dimmed]").partition("\t")[2]


@pytest.fixture
def frame(quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    with cast_rows.real_cast_frame(monkeypatch) as cast:
        cast_rows.add_library(cast, tmp_path)
        yield cast


def _use(frame: Any, profile: str) -> None:
    library = frame._podcast_library
    state = profiles.read(library, frame._cast_menu_mode())
    frame._podcast_history.menu_mode = profiles.switch(library, state, profile)
    frame._build_menu_bar()


def _bar(frame: Any) -> list[str]:
    return cast_rows.bar_rows(frame.frame.GetMenuBar())


@pytest.mark.parametrize("profile", profiles.BUILTINS)
def test_each_profile_has_exactly_its_agreed_rows(frame: Any, profile: str) -> None:
    _use(frame, profile)
    found = {"bar": _bar(frame), **cast_rows.context_rows_of(frame)}
    for scene, agreed in _AGREED[profile].items():
        assert _plain_rows(found[scene]) == agreed, scene


@pytest.mark.parametrize("profile", profiles.BUILTINS)
def test_no_menu_gives_one_letter_two_rows(frame: Any, profile: str) -> None:
    _use(frame, profile)
    twice = []
    for scene, rows in {"bar": _bar(frame), **cast_rows.context_rows_of(frame)}.items():
        letters: dict[str, list[str]] = collections.defaultdict(list)
        for row in rows:
            parent, _, text = row.rpartition(" > ")
            mark = re.search(r"&([^&\s])", text.split("\t")[0].replace("&&", ""))
            if mark:
                letters[f"{scene} {parent}: {mark[1].upper()}"].append(text)
        twice += [(where, rows) for where, rows in letters.items() if len(rows) > 1]
    assert twice == []


def test_every_command_on_the_old_bar_is_on_the_new_one_with_its_key(frame: Any) -> None:
    _use(frame, "advanced")
    now = collections.defaultdict(set)
    for row in _bar(frame):
        now[_leaf(_plain(row))].add(_key(row))
    #: Headings whose rows are all still here, under another heading or on their own.
    taken_apart = {"Library and Inbox", "Spotify", "My Commands", "Quillins"}
    lost = []
    for row in _BEFORE["bar"]:
        name = _leaf(_plain(row))
        if row.endswith(cast_rows.SEPARATOR) or name in taken_apart:
            continue
        if name not in now or _key(row) not in now[name]:
            lost.append(row)
    assert lost == []


def test_every_row_of_a_wider_profile_includes_the_narrower_one() -> None:
    for scene in _AGREED["simple"]:
        rows = [set(_AGREED[profile][scene]) for profile in profiles.BUILTINS]
        moved = {row for row in rows[1] if "AI Accounts and Privacy" in row}  # AI > Accounts
        assert rows[0] <= rows[1], scene
        assert rows[1] - moved <= rows[2], scene


def test_simple_says_nothing_about_favorites_and_keeps_them(frame: Any) -> None:
    show = frame._podcast_library.find_show(cast_rows.SHOW_ID)
    show.is_favorite = True
    _use(frame, "simple")
    rows = [*_bar(frame), *(r for v in cast_rows.context_rows_of(frame).values() for r in v)]
    assert [row for row in rows if "favorite" in _plain(row).lower()] == []
    assert "favorites" not in {place.id for place in frame._visible_places()}
    _use(frame, "standard")
    assert show.is_favorite
    assert "favorites" in {place.id for place in frame._visible_places()}
    assert any("Favorites" in _plain(row) for row in _bar(frame))


def _row(frame: Any, path: str) -> Any:
    menu = None
    bar = frame.frame.GetMenuBar()
    first, *rest = path.split(" > ")
    menu = bar.GetMenu(bar.FindMenu(first))
    for name in rest:
        item = next(i for i in menu.GetMenuItems() if i.GetItemLabelText() == name)
        menu = item.GetSubMenu()
    return item


def _update(frame: Any, item: Any) -> Any:
    event = wx.UpdateUIEvent(item.GetId())
    event.SetEventObject(frame.frame)
    frame.frame.ProcessEvent(event)
    return event


def _choose(frame: Any, item: Any) -> None:
    event = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    event.SetEventObject(frame.frame)
    frame.frame.ProcessEvent(event)


def test_folder_rows_act_on_the_focused_folder_and_say_why_when_there_is_none(
    frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.podcasts import folder_commands

    _use(frame, "standard")
    said: list[str] = []
    played: list[str] = []
    monkeypatch.setattr(frame, "_announce", lambda text, *_a, **_k: said.append(text))
    monkeypatch.setattr(folder_commands, "play_folder", lambda _h, folder: played.append(folder))
    item = _row(frame, "Folder > Play All Unplayed")
    for elsewhere in (None, ("show", cast_rows.SHOW_ID)):
        frame._selected_tree_data = lambda chosen=elsewhere: chosen
        assert not _update(frame, item).GetEnabled()
        assert "Select a folder under Podcasts first." in item.GetHelp()
        _choose(frame, item)
    assert played == [] and len(said) == 2
    assert all("Select a folder under Podcasts first." in text for text in said)
    frame._selected_tree_data = lambda: ("folder", cast_rows.FOLDER_ID)
    assert _update(frame, item).GetEnabled()
    assert item.GetHelp() == ""
    _choose(frame, item)
    assert played == [cast_rows.FOLDER_ID]


def test_unfollow_on_podcasts_is_the_unfollow_button(
    frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use(frame, "simple")
    item = _row(frame, "Podcasts > Unfollow This Podcast...")
    pressed: list[bool] = []
    monkeypatch.setattr(frame, "_on_unfollow_button", lambda *_a: pressed.append(True))
    monkeypatch.setattr(frame, "_unfollow_target", lambda: None)
    assert not _update(frame, item).GetEnabled()
    _choose(frame, item)
    assert pressed == []
    monkeypatch.setattr(frame, "_unfollow_target", lambda: object())
    assert _update(frame, item).GetEnabled()
    _choose(frame, item)
    assert pressed == [True]


def _context(frame: Any, scene: str) -> list[str]:
    return cast_rows.context_rows_of(frame)[scene]


def test_the_ctrl_number_keys_follow_the_listeners_own_order(frame: Any) -> None:
    _use(frame, "standard")
    orders = frame.podcast_quick_actions()
    saved = orders.order("episode")
    mine = ["add_to_playlist", *(one for one in saved if one != "add_to_playlist")]
    assert set(mine) == set(saved), "the action must be a real one"
    orders.set_order("episode", mine)
    try:
        rows = _context(frame, "plain episode, new_episodes, 1 selected")
    finally:
        orders.set_order("episode", saved)
    plain = [row.replace("&", "") for row in rows]
    assert plain[0] == "Add to Playlist...\tCtrl+1"
    assert "Play\tCtrl+2" in plain
    assert not any(row.startswith("More Actions > Add To > Add to Playlist") for row in plain)


def test_the_tree_and_the_list_offer_the_same_menu(frame: Any) -> None:
    """Rows that act on several list rows are the list's alone."""
    _use(frame, "advanced")
    found = cast_rows.context_rows_of(frame)

    def rows(scene: str) -> list[str]:
        return [
            row.removesuffix("...")
            for row in _plain_rows(found[scene])
            if "> Select" not in row and "> Arrange >" not in row
        ]

    assert rows("podcast, list") == rows("show, tree")
    assert rows("plain episode, new_episodes, 1 selected") == rows("plain episode, tree")


def test_a_place_with_nothing_to_offer_says_so_instead_of_an_empty_menu(
    frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.podcasts import context_menus

    _use(frame, "simple")
    said: list[str] = []
    monkeypatch.setattr(frame, "_announce", lambda text, *_a, **_k: said.append(text))
    context_menus.place_menu(frame, "continue_listening")
    assert said == ["Nothing to choose for Continue Listening. Enter opens it."]


def test_checked_inbox_rows_lead_the_episode_menu(
    frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.podcasts import context_menus, inbox_checks

    _use(frame, "simple")
    show = frame._podcast_library.find_show(cast_rows.SHOW_ID)
    frame._selected_episode = lambda: (show, show.episodes[0])
    frame._current_place = "inbox"
    words = ["Add Checked to Play Queue", "Add Checked to Play Queue and Clear the Rest..."]
    try:
        for checked in (False, True):
            monkeypatch.setattr(inbox_checks, "has_checks", lambda _h, on=checked: on)
            menu = context_menus.episode_menu(frame)
            rows = _plain_rows(cast_rows.menu_rows(menu))
            menu.Destroy()
            if checked:
                assert rows[:3] == [*words, "Uncheck All"]
            else:
                assert rows[0] == "Play"
                assert {f"More Actions > {word}" for word in words} <= set(rows)
    finally:
        del frame._selected_episode


def test_now_playing_has_no_favorites_button_in_simple(frame: Any) -> None:
    from quill.ui.podcasts.now_playing_window import NowPlayingWindow

    shown: list[bool] = []
    button = SimpleNamespace(
        Show=shown.append, Enable=lambda _on: None, GetLabel=lambda: "", SetLabel=lambda _t: None
    )
    window = SimpleNamespace(_host=frame, _favorite=button)
    for profile in ("simple", "standard"):
        _use(frame, profile)
        NowPlayingWindow._refresh_favorite(window, None)
    assert shown == [False, True]


def test_a_library_that_loads_late_still_opens_in_its_saved_profile(frame: Any) -> None:
    """The first bar is built before the library, and its saved profile, are read."""
    _use(frame, "advanced")
    library = frame._podcast_library
    profiles.switch(library, profiles.read(library, "advanced"), "simple")
    assert any(row.replace("&", "") == "AI" for row in _bar(frame))
    frame._show_saved_profile()
    assert _plain_rows(_bar(frame)) == _AGREED["simple"]["bar"]
    assert not frame._favorite_toggle_btn.IsShown()


def test_a_hidden_row_still_runs_from_the_palette(frame: Any, monkeypatch) -> None:
    """Simple hides most rows. The palette has each one, without a key, and it works."""
    from quill.apps.podcasts_hidden_rows import PREFIX, register

    _use(frame, "simple")
    register(frame)
    hidden = {command.id: command for command in frame.commands.list() if PREFIX in command.id}
    assert len(hidden) > 50 and not any(command.keybinding for command in hidden.values())
    titles = [command.title.removesuffix("...") for command in frame.commands.list()]
    assert len(titles) == len(set(titles)), sorted(t for t in titles if titles.count(t) > 1)

    said: list[str] = []
    monkeypatch.setattr(type(frame), "_announce", lambda _self, text, *_a, **_k: said.append(text))
    frame.commands.run(PREFIX + "favorites")
    assert frame._current_place == "favorites"
    frame.commands.run(PREFIX + "rename_folder")  # no folder is selected
    assert said[-1].startswith("Rename Folder") and "folder" in said[-1].lower()

    _use(frame, "advanced")
    assert not [command for command in frame.commands.list() if command.id.startswith(PREFIX)]
