"""QUILL Player 1.0 in the real window: the Deck, the Playlist and the menus.

player.md sections 3 to 5. What is under test is what a listener meets: focus
starts on the Deck, whose name is the item and whose value is the place; the
Playlist edits say one short thing each and undo; the menu rows run the same
handlers the keys do; and the main window keeps no editable text field, which
is what lets bare Winamp letters be menu accelerators at all.
"""

from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app):
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    said: list[str] = []
    frame._announce = said.append  # type: ignore[method-assign]
    frame.said = said
    try:
        yield frame
    finally:
        from quill.apps.player_close import stop_player_clocks

        stop_player_clocks(frame)
        frame.frame.Destroy()


def _tracks(tmp_path: Path, *names: str) -> list[Path]:
    paths = []
    for name in names:
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        paths.append(path)
    return paths


def _fill(player, tmp_path: Path, *names: str) -> None:
    from quill.core.media.player_playlist import track_item

    items = [track_item(path) for path in _tracks(tmp_path, *names)]
    player._replace_playlist(items, whole_book=False, current=-1)


# -- the version and the name ------------------------------------------------


def test_the_version_is_2_0_0_and_the_name_is_quill_player() -> None:
    from quill.apps import player as module

    assert module._VERSION == "1.0.0"
    # Build 4 (2026-12-28): the leaner install. Build 1 went to the owner's
    # test round on 2026-12-26; build 2 predated the player updater profile
    # (Release Channel raised KeyError); build 3 shipped.
    assert module._BUILD == 4
    assert module._TITLE == "QUILL Player"


# -- the Deck -----------------------------------------------------------------


def test_the_deck_is_a_slider_named_for_what_is_playing(player) -> None:
    deck = player._deck
    assert deck.GetName() == "Deck"
    assert deck.AcceptsFocusFromKeyboard()
    assert deck.GetHelpText()  # F1 answers on it
    from quill.apps.player_first_task import NOTHING_OPEN

    # What begins is in the name; the value is empty, so nothing is read again
    # after an arrow key (owner, 2026-12-23).
    assert deck.describe() == (f"Deck. {NOTHING_OPEN}", "")
    accessible = deck.GetAccessible()
    if accessible is not None:
        assert accessible.GetRole(wx.ACC_SELF) == (wx.ACC_OK, wx.ROLE_SYSTEM_SLIDER)
        assert accessible.GetValue(wx.ACC_SELF) == (wx.ACC_OK, "")
        # Children are not the Deck's to answer for.
        assert accessible.GetName(1)[0] == wx.ACC_NOT_IMPLEMENTED


def test_the_deck_comes_before_the_playlist_and_the_transport(player) -> None:
    children = list(player._main_panel.GetChildren())
    deck = children.index(player._deck)
    playlist = children.index(player._playlist_view)
    assert deck < playlist
    if player._player in children:
        assert playlist < children.index(player._player)


def test_deck_keys_with_nothing_open_say_so(player) -> None:
    player._deck_to_start()
    player._deck_where_am_i()
    assert player.said and all("othing" in s for s in player.said)


# -- the Playlist -------------------------------------------------------------


def test_the_playlist_shows_one_row_per_item(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    view = player._playlist_view
    assert view.GetItemCount() == 3
    assert view.GetItemText(1, 1) == "Bravo"
    assert view.GetHelpText()


def test_moving_a_row_says_where_it_went_and_undo_puts_it_back(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    player._playlist_view.select_rows([2])
    player._on_playlist_move_up()
    assert [i[0] for i in player._playlist] == ["Alpha", "Charlie", "Bravo"]
    assert player.said[-1] == "2 of 3, after Alpha"
    player._on_playlist_undo()
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo", "Charlie"]
    assert player.said[-1].startswith("Undid")


def test_moving_past_the_top_says_so(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    player._playlist_view.select_rows([0])
    player._on_playlist_move_up()
    assert player.said[-1] == "Already at the top"


def test_removing_says_what_went_and_how_to_bring_it_back(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    player._playlist_view.select_rows([0])
    player._on_playlist_remove()
    assert [i[0] for i in player._playlist] == ["Bravo"]
    assert player.said[-1] == "Removed Alpha. Ctrl+Z puts it back."
    assert (tmp_path / "Alpha.mp3").exists()  # the file itself is never touched


def test_nothing_selected_is_said_rather_than_ignored(player) -> None:
    player._on_playlist_remove()
    assert player.said[-1] == "Nothing is selected in the playlist."


def test_clear_then_undo(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    player._on_playlist_clear()
    assert player._playlist == []
    player._on_playlist_undo()
    assert len(player._playlist) == 2


def test_sorting_is_natural_and_undoable(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Track 10", "Track 2")
    player._on_playlist_sort("title")
    assert [i[0] for i in player._playlist] == ["Track 2", "Track 10"]
    assert "Ctrl+Z" in player.said[-1]


def test_adding_files_goes_after_the_selection(player, tmp_path: Path) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    player._playlist_view.select_rows([0])
    (new,) = _tracks(tmp_path, "Zulu")
    player._add_paths([new], "add files")
    assert [i[0] for i in player._playlist] == ["Alpha", "Zulu", "Bravo"]
    assert player.said[-1] == "Added 1 item, 2 of 3, after Alpha"


def test_saving_a_playlist_writes_m3u8(player, tmp_path: Path, monkeypatch) -> None:
    from quill.core.media.playlist_files import read_playlist_text

    _fill(player, tmp_path, "Alpha", "Bravo")
    target = tmp_path / "mine.m3u8"

    class _Picker:
        def __init__(self, *_a, **_k) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_a) -> None:
            return None

        def ShowModal(self) -> int:  # noqa: N802 - wx API
            return wx.ID_OK

        def GetPath(self) -> str:  # noqa: N802 - wx API
            return str(target)

    monkeypatch.setattr(wx, "FileDialog", _Picker)
    player._on_save_playlist()
    read = read_playlist_text(target.read_text(encoding="utf-8"), target)
    assert [i[0] for i in read.items] == ["Alpha", "Bravo"]
    assert player.said[-1] == "Playlist saved as mine.m3u8"


# -- the play order -----------------------------------------------------------


def test_r_and_s_change_the_menu_rows_too(player) -> None:
    bar = player.frame.GetMenuBar()
    ids = player._order_ids
    assert not bar.IsChecked(int(ids["shuffle"]))
    player._winamp_toggle_shuffle()
    assert bar.IsChecked(int(ids["shuffle"]))
    assert player.said[-1] == "Shuffle on"
    player._winamp_cycle_repeat()
    assert bar.GetLabel(int(ids["repeat"])).replace("&", "").startswith("Repeat: all")


# -- the menus ----------------------------------------------------------------


def _labels(player) -> dict[str, list[str]]:
    bar = player.frame.GetMenuBar()
    out: dict[str, list[str]] = {}
    for index in range(bar.GetMenuCount()):
        title = bar.GetMenuLabelText(index)
        out[title] = [
            item.GetItemLabel()
            for item in bar.GetMenu(index).GetMenuItems()
            if not item.IsSeparator()
        ]
    return out


def test_the_menu_bar_is_the_2_0_bar(player) -> None:
    labels = _labels(player)
    # By how often a listener reaches for each (owner, 2026-12-23).
    assert list(labels)[:6] == ["File", "View", "Play", "Bookmarks", "Playlist", "Sound"]
    joined = "\n".join(label for rows in labels.values() for label in rows)
    for row in (
        "Open &Location...\tCtrl+L",
        "Boo&k Library...\tAlt+L",
        "File &Info...\tAlt+3",
        "&Play\tX",
        "&Equalizer and Effects\tAlt+G",
        "Pla&ylist\tAlt+E",
        "Go to the &Deck\tCtrl+Alt+P",
        "&About QUILL Player\tCtrl+Alt+A",
    ):
        assert row in joined, row


def test_open_folder_keeps_its_old_key_as_an_alias() -> None:
    """Shift+L is the row's key now; Ctrl+Shift+O, its key before 1.0, still
    opens it (rule 5). wx offers no getter for extra accelerators, so this
    reads the one line that adds it."""
    root = Path(__file__).resolve().parents[3]
    source = (root / "quill" / "apps" / "player_menus.py").read_text(encoding="utf-8")
    assert r'"Open &Folder as Book...\tShift+L"' in source
    assert (
        'folder.AddExtraAccel(wx.AcceleratorEntry(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("O")))'
        in source
    )


def test_the_main_window_has_no_editable_text_field(player) -> None:
    """The bare Winamp letters are menu accelerators, which fire even inside a
    text field. That is only safe while nothing in this window takes typing;
    a new editable field must move the letters back into the key hook."""

    def walk(window):
        yield window
        for child in window.GetChildren():
            yield from walk(child)

    editable = [
        w.GetName()
        for w in walk(player.frame)
        if isinstance(w, (wx.TextCtrl, wx.ComboBox, wx.SearchCtrl, wx.SpinCtrl)) and w.IsEditable()
    ]
    assert editable == []


def test_alt_e_hides_the_playlist_from_inside_it_and_goes_to_the_deck(player, monkeypatch) -> None:
    view = player._playlist_view
    player._set_playlist_shown(True)  # the window opens without it (minimal)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: view))
    focused: list[str] = []
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    player._on_toggle_playlist()
    assert not view.IsShown()
    assert focused == ["deck"] and player.said[-1] == "Playlist hidden"
    bar = player.frame.GetMenuBar()
    assert not bar.IsChecked(int(player._playlist_toggle_id))
    monkeypatch.setattr(view, "SetFocus", lambda: focused.append("playlist"))
    player._on_toggle_playlist()
    assert view.IsShown() and focused[-1] == "playlist"


# -- speed, and the Playlist's keys outside it -----------------------------------


class _Engine:
    def __init__(self) -> None:
        self.rates: list[float] = []

    def set_rate(self, rate: float) -> None:
        self.rates.append(rate)


def _playing(player, monkeypatch) -> _Engine:
    engine = _Engine()
    monkeypatch.setattr(player._player, "has_media", lambda: True)
    monkeypatch.setattr(player._player, "_engine", engine)
    return engine


def test_ctrl_shift_up_is_one_speed_step_on_the_family_scale(player, monkeypatch) -> None:
    engine = _playing(player, monkeypatch)
    monkeypatch.setattr("quill.ui.speed_prefs.next_speed", lambda current, d: current + 0.05 * d)
    player._speed_step(1)
    # A fine step is kept exactly and shown in the Speed choice as its own row.
    assert engine.rates == [1.05]
    assert player._player.current_speed() == 1.05
    assert player.said[-1] == "Speed 1.05."


def test_at_the_end_of_the_scale_the_key_says_so(player, monkeypatch) -> None:
    _playing(player, monkeypatch)
    monkeypatch.setattr("quill.ui.speed_prefs.next_speed", lambda current, _d: current)
    player._speed_step(1)
    assert player.said[-1] == "Already at 1 times speed."


def test_set_speed_reads_a_formula_through_the_shared_dialog(player, monkeypatch) -> None:
    engine = _playing(player, monkeypatch)
    asked: list[float] = []

    def ask(_host, current, *, show=None):
        asked.append(current)
        return 2.5

    monkeypatch.setattr("quill.ui.speed_prefs.ask_speed", ask)
    player._on_set_speed()
    assert asked == [1.0] and engine.rates == [2.5]
    assert player.said[-1] == "Speed 2.5."
    player._speed_normal()
    assert engine.rates[-1] == 1.0 and player.said[-1] == "Normal speed."


def test_speed_with_nothing_open_says_so(player) -> None:
    player._speed_step(1)
    assert player.said[-1] == "Nothing is playing."


class _Key:
    def __init__(self, code: int, *, alt: bool = False) -> None:
        self._code, self._alt, self.skipped = code, alt, False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx API
        return self._code

    def ControlDown(self) -> bool:  # noqa: N802 - wx API
        return False

    def ShiftDown(self) -> bool:  # noqa: N802 - wx API
        return False

    def AltDown(self) -> bool:  # noqa: N802 - wx API
        return self._alt

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx API
        self.skipped = skip


def test_delete_outside_the_playlist_never_edits_it(player, tmp_path: Path, monkeypatch) -> None:
    """Delete is the Playlist's menu key; on the Deck or in Bookmarks it must not
    quietly remove the highlighted track (rule 4)."""
    _fill(player, tmp_path, "Alpha", "Bravo")
    player._playlist_view.select_rows([0])
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    player._on_winamp_char_hook(_Key(wx.WXK_DELETE))
    assert len(player._playlist) == 2
    assert player.said[-1] == "That key works in the Playlist. Alt+E goes there."


def test_delete_in_the_playlist_is_left_to_its_menu_row(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    view = player._playlist_view
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: view))
    event = _Key(wx.WXK_DELETE)
    player._on_winamp_char_hook(event)
    assert event.skipped  # on to the accelerator, which runs Remove


def test_alt_down_on_a_choice_still_opens_it(player, monkeypatch) -> None:
    opened: list[str] = []
    choice = player._player._rate
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: choice))
    monkeypatch.setattr("quill.ui.media.winamp_mixin._show_drop_down", lambda c: opened.append("x"))
    player._on_winamp_char_hook(_Key(wx.WXK_DOWN, alt=True))
    assert opened == ["x"]
    assert not player.said  # no "works in the Playlist" for a drop-down
