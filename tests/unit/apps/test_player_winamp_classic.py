"""QUILL Player against Winamp's classic-skin keys, key by key.

The table is :data:`quill.ui.media.winamp_classic_table.CLASSIC_KEYS`, built from
Winamp's documented classic-skin shortcut list (the copies of it still online,
cited in that module):

* https://rahulnagar.blogspot.com/2008/09/winamp-shortcuts-keys.html
* https://defkey.com/winamp-shortcuts
* https://tutorialtactic.com/blog/winamp-shortcut-keys/
* https://docs.webamp.org/docs/features/hotkeys/

Every row that says what the Player does is driven here: a key the frame's
hook resolves goes through the same two resolvers, in the same order, as the
hook; a key a menu row carries is read off the real window's menu bar. So a
swap like the one the owner found on 2026-12-23 -- R was Shuffle and S was
Repeat, the reverse of Winamp -- fails this file.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.ui.media import winamp_classic as wc
from quill.ui.media import winamp_classic_table as table
from quill.ui.radio.winamp_keys import resolve_player_action

_ROOT = Path(__file__).resolve().parents[3]

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


def _resolve(token: str, ctrl: bool, shift: bool, alt: bool, context: str) -> str | None:
    """What the frame's key hook does with this key, in this place."""
    found = wc.resolve_classic(token, ctrl=ctrl, shift=shift, alt=alt, context=context)
    if found is not None:
        return found
    return resolve_player_action(
        token,
        ctrl=ctrl,
        shift=shift,
        alt=alt,
        on_deck=context == wc.DECK,
        in_playlist=context == wc.PLAYLIST,
    )


_KEY_ROWS = [row for row in table.CLASSIC_KEYS if row.check[:1] == ("key",)]
_MENU_ROWS = [row for row in table.CLASSIC_KEYS if row.check[:1] == ("menu",)]


def test_r_is_repeat_and_s_is_shuffle_everywhere() -> None:
    for context in (wc.WINDOW, wc.DECK, wc.PLAYLIST):
        assert _resolve("R", False, False, False, context) == "repeat", context
        assert _resolve("S", False, False, False, context) == "shuffle", context


@pytest.mark.parametrize("row", _KEY_ROWS, ids=lambda r: f"{r.window}: {r.key}")
def test_each_classic_key_does_what_the_table_says(row: table.ClassicKey) -> None:
    _kind, token, ctrl, shift, alt, context, action = row.check
    assert _resolve(token, ctrl, shift, alt, context) == action


def test_every_row_says_what_it_is() -> None:
    for row in table.CLASSIC_KEYS:
        assert row.verdict in ("same", "alias", "different", "none"), row
        if row.verdict == "different":
            assert row.note, f"{row.key}: a deliberate difference needs its reason"


def test_the_table_covers_the_classic_keys_the_owner_named() -> None:
    keys = {(row.window, row.key) for row in table.CLASSIC_KEYS}
    for key in ("Z", "X", "C", "V", "Shift+V", "Ctrl+V", "B", "Left", "Right", "Up", "Down"):
        assert ("Main window", key) in keys, key
    for key in ("L", "Shift+L", "Ctrl+L", "J", "Ctrl+J", "R", "S", "Alt+3", "Ctrl+T"):
        assert ("Main window", key) in keys, key
    for key in ("Numpad 1", "Numpad 3", "Numpad 4", "Numpad 6", "Ctrl+Z", "Ctrl+B"):
        assert ("Main window", key) in keys, key
    for key in ("Home", "End", "R", "S", "L", "Ctrl+A", "Delete", "Alt+Up"):
        assert ("Playlist editor", key) in keys, key
    for key in ("Ctrl+P", "Alt+E", "Alt+G"):
        assert ("Any window", key) in keys, key


@pytest.fixture
def player_menu(quill_data_dir: Path, wx_session_app: Any, monkeypatch, request):  # type: ignore[no-untyped-def]
    from tests.unit.docs._app_menu_bar import real_app_shell

    wx = pytest.importorskip("wx")
    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        rows: dict[str, str] = {}

        def walk(menu: Any) -> None:
            for item in menu.GetMenuItems():
                if item.IsSeparator():
                    continue
                if item.GetSubMenu() is not None:
                    walk(item.GetSubMenu())
                    continue
                label, _tab, key = item.GetItemLabel().partition("\t")
                rows.setdefault(label.replace("&", ""), key)

        bar = app.frame.GetMenuBar()
        for index in range(bar.GetMenuCount()):
            walk(bar.GetMenu(index))
        assert wx
        yield rows


def test_each_classic_menu_key_is_on_the_row_the_table_names(player_menu) -> None:  # type: ignore[no-untyped-def]
    for row in _MENU_ROWS:
        label = row.check[1]
        assert label in player_menu, f"{row.key}: no menu row {label!r}"
        assert player_menu[label] == row.key, (
            f"{label}: shows {player_menu[label]!r}, not {row.key}"
        )


def test_the_user_guide_prints_the_table_as_it_is() -> None:
    guide = (_ROOT / "standalone" / "player" / "docs" / "userguide.md").read_text(encoding="utf-8")
    assert table.classic_table_markdown() in guide.replace("\r\n", "\n")


# -- the keys the classic table added, in the real window ------------------------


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


def test_ctrl_t_flips_the_time_as_t_does(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls: list[str] = []
    monkeypatch.setattr(player, "_winamp_toggle_time", lambda: calls.append("time"))
    _press(player, ord("T"), player._deck, monkeypatch, ctrl=True)
    assert calls == ["time"]


def test_insert_on_the_deck_opens_a_folder(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import wx

    calls: list[str] = []
    monkeypatch.setattr(player, "_on_open_folder", lambda _e=None: calls.append("folder"))
    _press(player, wx.WXK_INSERT, player._deck, monkeypatch)
    assert calls == ["folder"]


def test_l_in_the_playlist_adds_files_and_shift_l_a_folder(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls: list[str] = []
    monkeypatch.setattr(player, "_on_playlist_add_files", lambda _e=None: calls.append("files"))
    monkeypatch.setattr(player, "_on_playlist_add_folder", lambda _e=None: calls.append("folder"))
    monkeypatch.setattr(player, "_playlist_has_focus", lambda: True)
    _press(player, ord("L"), player._playlist_view, monkeypatch)
    _press(player, ord("L"), player._playlist_view, monkeypatch, shift=True)
    assert calls == ["files", "folder"]


def test_the_equalizer_keys_move_the_bands(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    panel = player._dsp_panel
    slider = panel._band_sliders[0]
    _press(player, ord("1"), slider, monkeypatch)
    _press(player, ord("1"), slider, monkeypatch)
    assert slider.GetValue() == 2
    _press(player, ord("Q"), slider, monkeypatch)
    assert slider.GetValue() == 1
    assert player.spoken[-1] == "31 hertz band plus 1 decibel"  # in words, as read


def test_ctrl_i_inverts_the_playlist_selection(player, monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    from quill.core.media.player_playlist import track_item

    items = []
    for name in ("Alpha", "Bravo", "Charlie"):
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        items.append(track_item(path))
    player._replace_playlist(items, whole_book=False, current=-1)
    player._playlist_view.select_rows([0])
    monkeypatch.setattr(player, "_playlist_has_focus", lambda: True)
    _press(player, ord("I"), player._playlist_view, monkeypatch, ctrl=True)
    assert player._playlist_view.selected_rows() == [1, 2]
    assert player.spoken[-1] == "2 selected"


def test_ctrl_f4_hides_the_playlist_from_inside_it(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    player._set_playlist_shown(True)
    monkeypatch.setattr(player, "_playlist_has_focus", lambda: True)
    import wx

    _press(player, wx.WXK_F4, player._playlist_view, monkeypatch, ctrl=True)
    assert not player._playlist_view.IsShown()
