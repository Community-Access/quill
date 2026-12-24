"""QUILL Player's keyboard, as the owner met it on 2026-12-23, and as it is now.

Each test drives the real handler on a real window (its machine-wide doors
closed: no system-wide hotkey is registered, no tray icon appears) with a fake
engine standing in for libmpv, so "playing" is a state the test sets rather
than a sound card it needs. Speech is caught one level *below* ``_announce``
-- at ``_speak_announcement`` -- so these tests go through the same
``_announce`` a listener's key does. The tests elsewhere replace ``_announce``
on the instance, which is exactly why none of them noticed it raised.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


class _FakeEngine:
    """Enough of an AudioEngine to be "loaded and playing"."""

    def __init__(self, length_ms: int = 600_000) -> None:
        self.length = length_ms
        self.position = 0
        self.playing = True
        self.seeks: list[int] = []

    def position_ms(self) -> int:
        return self.position

    def length_ms(self) -> int:
        return self.length

    def is_playing(self) -> bool:
        return self.playing

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        # None keeps the play state, False pauses, True plays: the real engines.
        self.position = int(ms)
        self.seeks.append(int(ms))
        self.playing = self.playing if resume is None else bool(resume)

    def play(self) -> None:
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def stop(self) -> None:
        self.playing = False
        self.position = 0

    def set_volume(self, _percent: int) -> None:
        return None

    def close(self) -> None:
        return None


class _Clock:
    """Stands in for wx.CallLater: nothing runs until the test says so."""

    def __init__(self) -> None:
        self.pending: list[tuple[int, Any]] = []

    def __call__(self, delay_ms: int, callback: Any) -> Any:
        entry = [delay_ms, callback, True]
        self.pending.append(entry)  # type: ignore[arg-type]

        class _Handle:
            def Stop(self) -> None:  # noqa: N802 - wx API
                entry[2] = False

        return _Handle()

    def run_all(self) -> None:
        while True:
            live = [entry for entry in self.pending if entry[2]]  # type: ignore[index]
            if not live:
                return
            self.pending = []
            for entry in live:
                entry[1]()  # type: ignore[index]


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):
    from tests.unit.docs._app_menu_bar import real_app_shell

    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        spoken: list[str] = []
        app._speak_announcement = lambda message, **_kw: spoken.append(str(message))
        app.spoken = spoken
        yield app


def _playing(app: Any, *, length_ms: int = 600_000, position_ms: int = 60_000) -> _FakeEngine:
    engine = _FakeEngine(length_ms)
    engine.position = position_ms
    panel = app._player
    panel._engine = engine
    panel._loaded = True
    panel._length_ms = length_ms
    app._book_path = Path("Book.mp3")
    app._book_key = "Book.mp3"
    app._now_playing.SetValue("Book")
    return engine


def _key(app: Any, code: int, *, shift: bool = False, ctrl: bool = False) -> None:
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(code)
    event.SetShiftDown(shift)
    event.SetControlDown(ctrl)
    app._on_winamp_char_hook(event)


# -- 0: every announcement used to raise -------------------------------------


def test_rewind_on_the_transport_announces_the_new_position(player: Any) -> None:
    _playing(player, position_ms=60_000)
    player._player._on_rewind()
    assert player.spoken[-1] == "0:50"


def test_a_deck_key_announces_through_the_app_shell(player: Any) -> None:
    _playing(player)
    player._focus_deck()
    player._deck_where_am_i()
    assert player.spoken and player.spoken[-1].startswith("Book")


# -- 1: a read-only field does not swallow letters ----------------------------


def test_l_on_a_read_only_field_opens_a_file(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(player, "_on_open_file", lambda _e: opened.append("open"))
    line = player._first_task_line.ctrl  # the read-only getting-started line
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: line))
    _key(player, ord("L"))
    assert opened == ["open"]


def test_arrows_on_a_read_only_field_still_move_through_its_text(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player)
    line = player._first_task_line.ctrl
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: line))
    _key(player, wx.WXK_RIGHT)
    assert engine.seeks == []  # the caret's, not a seek


def test_an_editable_field_keeps_its_letters(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(player, "_on_open_file", lambda _e: opened.append("open"))
    field = wx.TextCtrl(player._main_panel)
    try:
        monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: field))
        _key(player, ord("L"))
        assert opened == []
    finally:
        field.Destroy()


# -- 2 and 6: a held arrow is one movement and one sentence --------------------


def test_holding_right_sends_few_seeks_and_says_the_landing_once(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.media import seek_coalescer

    clock = _Clock()
    monkeypatch.setattr(seek_coalescer, "_call_later", clock)
    engine = _playing(player, position_ms=0)
    player._focus_deck()
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    spoken_before = len(player.spoken)
    for _ in range(30):  # a second of auto-repeat
        _key(player, wx.WXK_RIGHT)
    assert len(engine.seeks) == 1  # the first press moved at once; the rest waited
    assert len(player.spoken) == spoken_before  # nothing said while the key is held
    clock.run_all()
    assert engine.position == 150_000  # 30 x 5 seconds, applied as one target
    assert player.spoken[-1] == "2 minutes 30 seconds of 10 minutes"


def test_holding_right_at_the_end_stops_at_the_end(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.media import seek_coalescer

    clock = _Clock()
    monkeypatch.setattr(seek_coalescer, "_call_later", clock)
    engine = _playing(player, length_ms=20_000, position_ms=10_000)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    for _ in range(40):
        _key(player, wx.WXK_RIGHT)
    clock.run_all()
    assert engine.position == 20_000
    assert max(engine.seeks) == 20_000 and len(engine.seeks) <= 2
    assert player.spoken[-1] == "20 seconds of 20 seconds"


def test_rewind_by_arrow_announces_where_it_landed(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.media import seek_coalescer

    clock = _Clock()
    monkeypatch.setattr(seek_coalescer, "_call_later", clock)
    _playing(player, position_ms=60_000)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    _key(player, wx.WXK_LEFT, shift=True)
    clock.run_all()
    assert player.spoken[-1] == "30 seconds of 10 minutes"


# -- the arrows, Up and Down, and X never stop the track (owner, 2026-12-24) --


@pytest.mark.parametrize("code", [wx.WXK_RIGHT, wx.WXK_LEFT, wx.WXK_UP, wx.WXK_DOWN, wx.WXK_HOME])
def test_a_transport_key_on_the_deck_keeps_the_track_playing(
    player: Any, monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    from quill.ui.media import seek_coalescer

    clock = _Clock()
    monkeypatch.setattr(seek_coalescer, "_call_later", clock)
    engine = _playing(player, position_ms=60_000)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    for _ in range(3):
        _key(player, code)
    clock.run_all()
    assert engine.playing, "the key stopped playback"


def test_x_while_playing_restarts_and_keeps_playing_in_one_press(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=90_000)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    _key(player, ord("X"))
    assert engine.position == 0
    assert engine.playing, "X restarted the track and left it silent"
    assert player.spoken[-1] == "Playing from the start"


def test_a_seek_while_paused_stays_paused(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.media import seek_coalescer

    monkeypatch.setattr(seek_coalescer, "_call_later", _Clock())
    engine = _playing(player, position_ms=60_000)
    engine.playing = False
    player._player.seek_to(120_000, announce=False)
    assert engine.position == 120_000 and not engine.playing


# -- 3: playing never takes the Deck away --------------------------------------


def test_the_deck_stays_focusable_and_answers_while_playing(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    deck = player._deck
    player._player._on_tick()  # what the panel does twice a second while playing
    player._update_status_line()
    assert deck.IsShown() and deck.IsEnabled() and deck.AcceptsFocusFromKeyboard()
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: deck))
    _key(player, ord("X"))
    assert player.spoken[-1] in ("Already playing", "Playing from the start")


def test_the_play_button_is_not_relabelled_on_every_tick(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    button = player._player._play_btn
    player._player._on_tick()
    calls: list[str] = []
    monkeypatch.setattr(button, "SetLabel", lambda label: calls.append(label))
    for _ in range(5):
        player._player._on_tick()
    assert calls == []


# -- 4: the status tick does not rewrite an unchanged Playlist -----------------


def test_the_status_tick_leaves_an_unchanged_playlist_alone(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media.player_playlist import track_item

    paths = []
    for index in range(200):
        path = tmp_path / f"Track {index}.mp3"
        path.write_bytes(b"")
        paths.append(path)
    player._replace_playlist([track_item(p) for p in paths], whole_book=False, current=-1)
    view = player._playlist_view
    reads: list[int] = []
    original = view.GetItemText
    monkeypatch.setattr(view, "GetItemText", lambda *a: reads.append(1) or original(*a))
    player._update_status_line()
    assert reads == []


# -- 5: Home is the start, End the end -----------------------------------------


def test_home_and_end_on_the_position_slider_are_start_and_end(player: Any) -> None:
    engine = _playing(player, position_ms=300_000)
    slider = player._player._position
    slider.SetRange(0, 600_000)
    slider.SetValue(300_000)

    class _Key:
        def __init__(self, code: int) -> None:
            self.code = code

        def ControlDown(self) -> bool:  # noqa: N802 - wx API
            return False

        ShiftDown = AltDown = ControlDown  # noqa: N815

        def GetKeyCode(self) -> int:  # noqa: N802 - wx API
            return self.code

        def Skip(self) -> None:  # noqa: N802 - wx API
            return None

    slider._quill_up_means_more(_Key(wx.WXK_HOME))
    assert slider.GetValue() == 0 and engine.position == 0
    slider._quill_up_means_more(_Key(wx.WXK_END))
    assert slider.GetValue() == 600_000 and engine.position == 600_000


def test_home_and_end_on_the_deck_are_start_and_end(player: Any) -> None:
    engine = _playing(player, position_ms=300_000)
    player._deck_to_start()
    assert engine.position == 0 and player.spoken[-1].startswith("Start")
    player._deck_to_end()
    # The end of the track, as the Position slider's End is (owner, 2026-12-23).
    assert engine.position == 600_000 and player.spoken[-1].startswith("End")


# -- 7: the minimal window -----------------------------------------------------


def test_the_window_opens_minimal(player: Any) -> None:
    assert player._deck.IsShown()
    assert player._player.IsShown()
    assert not player._playlist_view.IsShown()
    assert not player._notebook.IsShown()


def test_the_tabs_toggle_shows_them_and_is_remembered(player: Any) -> None:
    from quill.apps.player_layout import TABS_SHOWN_KEY, pane_shown

    player._on_toggle_tabs()
    assert player._notebook.IsShown() and pane_shown(TABS_SHOWN_KEY)
    bar = player.frame.GetMenuBar()
    assert bar.IsChecked(int(player._tabs_toggle_id))
    player._on_toggle_tabs()
    assert not player._notebook.IsShown() and not pane_shown(TABS_SHOWN_KEY)
    assert player.spoken[-1] == "Tabs hidden"


def test_the_playlist_choice_is_remembered(player: Any) -> None:
    from quill.apps.player_layout import PLAYLIST_SHOWN_KEY, pane_shown

    player._set_playlist_shown(True)
    assert pane_shown(PLAYLIST_SHOWN_KEY)


def test_a_command_on_a_hidden_tab_shows_it(player: Any) -> None:
    player._go_to_bookmarks_list()
    assert player._notebook.IsShown()
    assert player._notebook.GetCurrentPage() is player._bookmarks_list.GetParent()


# -- 9: the menu bar, by how often listeners reach for it ----------------------


def test_view_comes_right_after_file(player: Any) -> None:
    bar = player.frame.GetMenuBar()
    titles = [bar.GetMenuLabel(index) for index in range(bar.GetMenuCount())]
    assert titles[:6] == ["&File", "&View", "&Play", "&Bookmarks", "Pla&ylist", "&Sound"]


def test_jump_to_time_is_go_to_positions_second_key(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []
    monkeypatch.setattr(player, "_on_go_to_position", lambda _e: opened.append("go"))
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: player._deck))
    _key(player, ord("J"), ctrl=True)
    assert opened == ["go"]
