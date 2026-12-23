"""Preferences > Winamp Keys: each switch, both ways, and the command it displaces.

For every switch: off, the key does QUILL Player's thing; on, Winamp's; and the
command the key used to run still has a working key, shown on its menu row.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.apps import player_winamp_switches as sw
from quill.ui.media import winamp_classic as wc
from quill.ui.media import winamp_classic_table as table

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

_ALL = frozenset(switch.name for switch in sw.SWITCHES)


def test_every_different_row_is_switchable_or_says_why_not() -> None:
    names = {switch.name for switch in sw.SWITCHES}
    for row in table.CLASSIC_KEYS:
        if row.verdict == "different":
            assert bool(row.switch) != bool(row.fixed), row.key
        if row.switch:
            assert row.switch in names, row.key


def test_every_switch_is_in_the_table() -> None:
    used = {row.switch for row in table.CLASSIC_KEYS if row.switch}
    assert used == {switch.name for switch in sw.SWITCHES}


@pytest.mark.parametrize(
    "row", [r for r in table.CLASSIC_KEYS if r.winamp_check], ids=lambda r: f"{r.window}: {r.key}"
)
def test_a_switched_key_does_winamps_thing_only_when_switched(row: table.ClassicKey) -> None:
    _kind, token, ctrl, shift, alt, context, action = row.winamp_check
    on = sw.resolve_switch(
        token, ctrl=ctrl, shift=shift, alt=alt, context=context, winamp=frozenset({row.switch})
    )
    assert on == action
    others = _ALL - {row.switch}
    off = sw.resolve_switch(token, ctrl=ctrl, shift=shift, alt=alt, context=context, winamp=others)
    assert off is None  # off, the key falls through to the Player's own meaning


def test_the_switches_change_only_where_they_say() -> None:
    ways = _ALL
    assert sw.resolve_switch("O", ctrl=True, context=wc.DECK, winamp=ways) is None
    assert sw.resolve_switch("S", ctrl=True, context=wc.PLAYLIST, winamp=ways) is None
    assert sw.resolve_switch("A", ctrl=True, context=wc.PLAYLIST, winamp=ways) is None
    assert sw.resolve_switch("UP", context=wc.PLAYLIST, winamp=ways) is None
    assert sw.resolve_switch("Z", ctrl=True, shift=True, winamp=ways) is None


def test_the_settings_are_declared_and_default_to_the_players_way() -> None:
    from quill.core.app_settings_index import PLAYER_SETTINGS
    from quill.core.media.config import MEDIA_DEFAULTS

    keys = {entry.key for entry in PLAYER_SETTINGS}
    for switch in sw.SWITCHES:
        assert switch.setting in keys
        assert MEDIA_DEFAULTS[switch.pref] is False
    assert {"player.winamp_keys", "player.stop_fade_seconds", "player.fade_on_stop"} <= keys
    assert MEDIA_DEFAULTS[sw.FADE_SECONDS_KEY] == 2.0
    assert MEDIA_DEFAULTS[sw.FADE_ON_STOP_KEY] is False


def test_one_switch_sets_them_all_and_clears_them_all() -> None:
    from quill.apps.player_preferences import _chosen_ways

    none = [0] * len(sw.SWITCHES)
    assert _chosen_ways(none, False, True) == _ALL
    assert _chosen_ways([1] * len(sw.SWITCHES), True, False) == frozenset()
    one = [1] + [0] * (len(sw.SWITCHES) - 1)
    assert _chosen_ways(one, False, False) == {sw.SWITCHES[0].name}


# -- in the real window ----------------------------------------------------------


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):  # type: ignore[no-untyped-def]
    from tests.unit.docs._app_menu_bar import real_app_shell

    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        spoken: list[str] = []
        app._speak_announcement = lambda message, **_kw: spoken.append(str(message))
        app.spoken = spoken
        yield app


def _press(app: Any, code: int, focus: Any, monkeypatch: pytest.MonkeyPatch, **mods: bool) -> None:
    import wx

    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: focus))
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(code)
    event.SetControlDown(mods.get("ctrl", False))
    event.SetShiftDown(mods.get("shift", False))
    event.SetAltDown(mods.get("alt", False))
    app._on_winamp_char_hook(event)


def _labels(app: Any) -> dict[str, str]:
    rows: dict[str, str] = {}

    def walk(menu: Any) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
            elif not item.IsSeparator():
                label, _tab, key = item.GetItemLabel().partition("\t")
                rows.setdefault(label.replace("&", ""), key)

    bar = app.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    return rows


def _all_keys(app: Any) -> list[str]:
    keys: list[str] = []

    def walk(menu: Any) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
            elif not item.IsSeparator() and item.IsEnabled():
                key = item.GetItemLabel().partition("\t")[2]
                if key:
                    keys.append(key.lower())

    bar = app.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    return keys


def test_all_switches_on_the_menu_still_claims_each_key_once(player) -> None:  # type: ignore[no-untyped-def]
    import wx

    player._set_winamp_ways(_ALL)
    keys = _all_keys(player)
    assert len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)
    labels = _labels(player)
    assert labels["Undo"] == sw.UNDO_MOVED_TO
    assert labels["Add Bookmark"] == sw.BOOKMARK_MOVED_TO
    for key in (sw.UNDO_MOVED_TO, sw.BOOKMARK_MOVED_TO):
        entry = wx.AcceleratorEntry()
        assert entry.FromString(key), key  # wx can parse it, so it really fires
    assert "ctrl+z" not in keys and "ctrl+b" not in keys
    player._set_winamp_ways(frozenset())
    labels = _labels(player)
    assert labels["Undo"] == "Ctrl+Z" and labels["Add Bookmark"] == "Ctrl+B"


def test_the_switches_are_saved(player) -> None:  # type: ignore[no-untyped-def]
    player._set_winamp_ways(frozenset({"ctrl_z", "x_books"}))
    assert sw.saved_winamp_ways() == {"ctrl_z", "x_books"}
    assert "Undo is Alt+Backspace" in player.spoken[-1]


def _tracks(app: Any, tmp_path: Path) -> None:
    from quill.core.media.player_playlist import track_item

    items = []
    for name in ("Alpha", "Bravo", "Charlie"):
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        items.append(track_item(path))
    app._replace_playlist(items, whole_book=False, current=-1)


def test_ctrl_z_undoes_until_switched_then_plays_the_first_track(
    player, monkeypatch, tmp_path
) -> None:  # type: ignore[no-untyped-def]
    _tracks(player, tmp_path)
    played: list[int] = []
    monkeypatch.setattr(player, "_play_row", played.append)
    monkeypatch.setattr(player, "_playlist_has_focus", lambda: True)
    _press(player, ord("Z"), player._playlist_view, monkeypatch, ctrl=True)
    assert played == []  # off: the menu's Undo has it
    player._set_winamp_ways(frozenset({"ctrl_z"}))
    _press(player, ord("Z"), player._playlist_view, monkeypatch, ctrl=True)
    assert played == [0]
    assert player._undo_key() == "Alt+Backspace"
    assert _labels(player)["Undo"] == "Alt+Backspace"  # Undo keeps a key, shown


def test_ctrl_b_adds_a_bookmark_until_switched_then_plays_the_last_track(
    player, monkeypatch, tmp_path
) -> None:  # type: ignore[no-untyped-def]
    _tracks(player, tmp_path)
    played: list[int] = []
    monkeypatch.setattr(player, "_play_row", played.append)
    _press(player, ord("B"), player._deck, monkeypatch, ctrl=True)
    assert played == []
    player._set_winamp_ways(frozenset({"ctrl_b"}))
    _press(player, ord("B"), player._deck, monkeypatch, ctrl=True)
    assert played == [2]
    assert _labels(player)["Add Bookmark"] == "Ctrl+Alt+B"


def test_ctrl_o_in_the_playlist_opens_a_playlist_when_switched(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    opened: list[str] = []
    monkeypatch.setattr(player, "_on_open_playlist", lambda _e=None: opened.append("list"))
    monkeypatch.setattr(player, "_playlist_has_focus", lambda: True)
    _press(player, ord("O"), player._playlist_view, monkeypatch, ctrl=True)
    assert opened == []
    player._set_winamp_ways(frozenset({"ctrl_o"}))
    _press(player, ord("O"), player._playlist_view, monkeypatch, ctrl=True)
    assert opened == ["list"]
    assert _labels(player)["Open File..."] == "Ctrl+O"  # Open File keeps its key


def test_ctrl_s_on_the_audio_page_goes_to_the_preset_when_switched(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    focused: list[str] = []
    monkeypatch.setattr(player, "_focus_eq_presets", lambda: focused.append("preset"))
    slider = player._dsp_panel._band_sliders[0]
    _press(player, ord("S"), slider, monkeypatch, ctrl=True)
    assert focused == []
    player._set_winamp_ways(frozenset({"ctrl_s"}))
    _press(player, ord("S"), slider, monkeypatch, ctrl=True)
    assert focused == ["preset"]
    assert _labels(player)["Save Playlist..."] == "Ctrl+S"


def test_ctrl_a_toggles_always_on_top_when_switched(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import wx

    _press(player, ord("A"), player._deck, monkeypatch, ctrl=True)
    assert not player.frame.GetWindowStyleFlag() & wx.STAY_ON_TOP
    player._set_winamp_ways(frozenset({"ctrl_a"}))
    _press(player, ord("A"), player._deck, monkeypatch, ctrl=True)
    assert player.frame.GetWindowStyleFlag() & wx.STAY_ON_TOP
    assert _labels(player)["Always on Top"] == "Ctrl+Shift+T"


def test_up_and_down_on_a_button_change_the_volume_when_switched(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import wx

    button = player._player._play_btn
    volumes: list[bool] = []
    monkeypatch.setattr(player, "_winamp_volume", lambda *, up: volumes.append(up))
    _press(player, wx.WXK_UP, button, monkeypatch)
    assert volumes == []
    player._set_winamp_ways(frozenset({"up_down"}))
    _press(player, wx.WXK_UP, button, monkeypatch)
    _press(player, wx.WXK_DOWN, button, monkeypatch)
    assert volumes == [True, False]


def test_x_starts_a_book_again_only_when_switched(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from quill.apps.player_deck import PlayerDeckMixin

    monkeypatch.setattr(PlayerDeckMixin, "_playing_a_book", lambda self: True)
    assert player._playing_a_book() is True
    player._set_winamp_ways(frozenset({"x_books"}))
    assert player._playing_a_book() is False


def test_preferences_saves_the_fade_and_the_one_switch_for_all(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from quill.apps import player_preferences
    from quill.ui import app_preferences_dialog

    seen: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen.update(kwargs)

        def show(self) -> Any:
            keys = [box.key for box in seen["checkboxes"]]
            checks = [box.value for box in seen["checkboxes"]]
            checks[keys.index("player.winamp_keys")] = True
            checks[keys.index("player.fade_on_stop")] = True
            choices = [choice.selected_index for choice in seen["choices"]]
            fade = [choice.key for choice in seen["choices"]].index("player.stop_fade_seconds")
            choices[fade] = 0  # half a second
            return checks, choices, []

    monkeypatch.setattr(app_preferences_dialog, "PreferencesDialog", _Dialog)
    player_preferences.open_preferences(player)
    groups = {spec.group for spec in seen["choices"] if spec.key.startswith("player.winamp_")}
    assert groups == {sw.WINAMP_GROUP}
    assert sw.saved_winamp_ways() == _ALL
    assert sw.saved_fade_seconds() == 0.5 and sw.saved_fade_on_stop()
    declared = {entry.key for entry in seen["declared"]}
    assert {switch.setting for switch in sw.SWITCHES} <= declared
