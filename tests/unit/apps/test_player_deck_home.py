"""QUILL Player's Deck as home, as the owner asked for it on 2026-12-23.

One test (or a few) per numbered item of his report: X restarts; B and Z move
the title; the Deck holds no text and Up and Down say only the volume; Escape
and the window-wide transport keys; Home and End; the step settings and the
long jump; the crossfade; the per-kind speech switches; the chapter buttons;
and the equalizer (silent sliders, real names, the presets, the way back).

Each drives the real window (machine-wide doors closed) with a fake engine,
and catches speech one level below ``_announce``, so the announcement service
path -- the one braille follows -- is the one under test.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


class _FakeEngine:
    def __init__(self, length_ms: int = 600_000) -> None:
        self.length = length_ms
        self.position = 0
        self.playing = True
        self.levels: list[int] = []
        self.loaded: list[str] = []

    def load(self, path: str) -> bool:
        self.loaded.append(path)
        self.position = 0
        return True

    def position_ms(self) -> int:
        return self.position

    def length_ms(self) -> int:
        return self.length

    def is_playing(self) -> bool:
        return self.playing

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        # As every real engine does (mpv, Windows Media): None keeps the play
        # state, False pauses after the seek, True plays. A fake that ignored
        # *resume* is how "every arrow stops the track" passed (2026-12-24).
        self.position = int(ms)
        self.playing = self.playing if resume is None else bool(resume)

    def play(self) -> None:
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def stop(self) -> None:
        self.playing = False

    def set_volume(self, percent: int) -> None:
        self.levels.append(int(percent))

    def close(self) -> None:
        return None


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


def _key(app: Any, code: int, focus: Any, monkeypatch: pytest.MonkeyPatch, **mods: bool) -> None:
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: focus))
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(code)
    event.SetControlDown(mods.get("ctrl", False))
    event.SetShiftDown(mods.get("shift", False))
    event.SetAltDown(mods.get("alt", False))
    app._on_winamp_char_hook(event)


def _tracks(
    app: Any, tmp_path: Path, names: tuple[str, ...] = ("Alpha", "Bravo", "Charlie")
) -> None:
    from quill.core.media.player_playlist import track_item

    items = []
    for name in names:
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        items.append(track_item(path))
    app._replace_playlist(items, whole_book=False, current=0)


def _set(key: str, value: str) -> None:
    from quill.apps.player_transport import save_deck_pref

    save_deck_pref(key, value)


# -- 1: X restarts ---------------------------------------------------------------


def test_x_restarts_what_is_playing_from_the_beginning(player: Any) -> None:
    from quill.ui.radio import winamp_keys as wk

    engine = _playing(player, length_ms=36_000_000, position_ms=5_000_000)  # a ten-hour book
    player._run_winamp_action(wk.ACTION_PLAY)
    assert engine.position == 0
    assert player.spoken[-1] == "Playing from the start"
    assert "Already playing" not in player.spoken


# -- 2: B and Z move the title ---------------------------------------------------


def test_b_and_z_change_the_window_title_and_the_now_playing_title(
    player: Any, tmp_path: Path
) -> None:
    engine = _playing(player)
    _tracks(player, tmp_path)
    player._winamp_step(1)
    assert player._now_playing.GetValue() == "Bravo"
    assert player.frame.GetTitle() == "Bravo - QUILL Player"
    assert player._status_values()[0] == ("Title", "Bravo")
    assert player.spoken[-1] == "Bravo, track 2 of 3"  # part 2: where it sits, too
    player._winamp_step(-1)
    assert player.frame.GetTitle() == "Alpha - QUILL Player"
    assert engine.loaded[-1].endswith("Alpha.mp3")


# -- 3: the Deck holds no text ---------------------------------------------------


def test_the_deck_has_no_value_and_now_playing_is_not_a_text_field(player: Any) -> None:
    _playing(player)
    name, value = player._deck.describe()
    assert name == "Book" and value == ""
    texts = [
        child
        for child in player._main_panel.GetChildren()
        if isinstance(child, wx.TextCtrl) and child.IsShown()
    ]
    assert all(child.GetName() != "Now playing" for child in texts)
    assert not isinstance(player._now_playing, wx.Window)


def test_up_and_down_on_the_deck_say_only_the_new_volume(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    player._player.set_volume(50)
    player.spoken.clear()
    _key(player, wx.WXK_DOWN, player._deck, monkeypatch)
    assert player.spoken == ["Volume 45"]
    _key(player, wx.WXK_UP, player._deck, monkeypatch)
    assert player.spoken == ["Volume 45", "Volume 50"]


def test_the_status_bar_carries_the_title_first_and_f6_reads_it_first(player: Any) -> None:
    _playing(player)
    assert player._STATUS_LABELS[0] == "Title"
    player._review_next_field()
    assert player.spoken[-1] == "Title: Book"


# -- 4: the Deck is home ---------------------------------------------------------


def test_escape_goes_back_to_the_deck_from_anywhere_in_the_window(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    focused: list[str] = []
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    for control in (player._player._play_btn, player._player._volume, player._chapter_tree):
        _key(player, wx.WXK_ESCAPE, control, monkeypatch)
    assert focused == ["deck", "deck", "deck"]


def test_escape_on_the_deck_passes_on(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    focused: list[str] = []
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    _key(player, wx.WXK_ESCAPE, player._deck, monkeypatch)
    assert focused == []


def test_the_transport_keys_work_from_a_button(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=60_000)
    button = player._player._play_btn
    volumes: list[bool] = []
    monkeypatch.setattr(player, "_winamp_volume", lambda *, up: volumes.append(up))
    seeks: list[int] = []
    monkeypatch.setattr(player, "_winamp_seek", lambda delta: seeks.append(delta))
    _key(player, wx.WXK_UP, button, monkeypatch)
    _key(player, wx.WXK_LEFT, button, monkeypatch)
    _key(player, wx.WXK_RIGHT, button, monkeypatch, ctrl=True)
    _key(player, wx.WXK_HOME, button, monkeypatch)
    assert volumes == [True]
    assert seeks == [-5_000, 300_000]
    assert engine.position == 0


def test_the_transport_keys_leave_a_slider_a_list_and_text_alone(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    ran: list[str] = []
    monkeypatch.setattr(player, "_winamp_volume", lambda *, up: ran.append("volume"))
    monkeypatch.setattr(player, "_deck_to_start", lambda: ran.append("home"))
    monkeypatch.setattr(player, "_deck_to_end", lambda: ran.append("end"))
    field = wx.TextCtrl(player._main_panel)
    try:
        for control in (player._player._volume, player._playlist_view, player._chapter_tree, field):
            for code in (wx.WXK_UP, wx.WXK_DOWN, wx.WXK_HOME, wx.WXK_END):
                _key(player, code, control, monkeypatch)
    finally:
        field.Destroy()
    assert ran == []


def test_focus_starts_on_the_deck(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    focused: list[str] = []
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    player._focus_initial_control()
    assert focused == ["deck"]


# -- 5: Home and End -------------------------------------------------------------


def test_home_and_end_go_to_the_beginning_and_the_end_of_the_track(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, length_ms=200_000, position_ms=80_000)
    _key(player, wx.WXK_END, player._deck, monkeypatch)
    assert engine.position == 200_000
    _key(player, wx.WXK_HOME, player._player._stop_btn, monkeypatch)
    assert engine.position == 0
    assert player.spoken[-1].startswith("Start")


# -- 6: the steps and the long jump ----------------------------------------------


def test_the_seek_volume_and_long_jump_steps_follow_preferences(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media import deck_settings as ds

    _playing(player)
    assert (player._seek_step_ms(), player._volume_step(), player._long_jump_ms()) == (
        5_000,
        5,
        300_000,
    )
    _set(ds.SEEK_STEP_KEY, "15")
    _set(ds.VOLUME_STEP_KEY, "2")
    _set(ds.LONG_JUMP_KEY, "600")
    seeks: list[int] = []
    monkeypatch.setattr(player, "_winamp_seek", lambda delta: seeks.append(delta))
    _key(player, wx.WXK_RIGHT, player._deck, monkeypatch)
    _key(player, wx.WXK_LEFT, player._deck, monkeypatch, ctrl=True)
    assert seeks == [15_000, -600_000]
    player._player.set_volume(50)
    player.spoken.clear()
    _key(player, wx.WXK_UP, player._deck, monkeypatch)
    assert player.spoken == ["Volume 52"]


def test_ctrl_left_and_right_claim_no_menu_key(player: Any) -> None:
    chords: set[str] = set()

    def walk(menu: Any) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
            label = item.GetItemLabel()
            if "	" in label:
                chords.add(label.split("	", 1)[1].strip().lower())

    bar = player.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    assert chords and "ctrl+left" not in chords and "ctrl+right" not in chords


# -- 7: the crossfade ------------------------------------------------------------


def test_the_crossfade_curves() -> None:
    from quill.core.media.deck_settings import fade_in_level, fade_out_level

    assert fade_out_level(80, remaining_ms=10_000, fade_ms=4_000) == 80
    assert fade_out_level(80, remaining_ms=2_000, fade_ms=4_000) == 40
    assert fade_out_level(80, remaining_ms=0, fade_ms=4_000) == 0
    assert fade_in_level(80, elapsed_ms=1_000, fade_ms=4_000) == 20
    assert fade_in_level(80, elapsed_ms=5_000, fade_ms=4_000) == 80


def test_crossfade_fades_the_end_out_and_the_next_track_in(player: Any, tmp_path: Path) -> None:
    from quill.core.media import deck_settings as ds

    _set(ds.CROSSFADE_KEY, "on")
    _set(ds.CROSSFADE_SECONDS_KEY, "4")
    player._reload_crossfade()
    engine = _playing(player, length_ms=100_000, position_ms=98_000)
    _tracks(player, tmp_path)
    player._player.set_volume(80)
    engine.levels.clear()
    player._crossfade_step(0.0)
    assert engine.levels[-1] == 40  # two seconds left of a four-second fade
    player._after_track_finished()  # Bravo starts silent, then fades in
    assert engine.levels[-1] == 0
    player._crossfade_step(9.0)  # still loading: the level holds at silence
    assert engine.levels[-1] == 0
    player._player._loaded = True  # the engine says it has loaded
    player._crossfade_step(10.0)  # it starts playing: the fade in counts from here
    player._crossfade_step(11.0)
    assert engine.levels[-1] == 20
    player._crossfade_step(14.5)
    assert engine.levels[-1] == 80
    assert player._player.volume() == 80  # the listener's level never moved


class _MpvLikeEngine(_FakeEngine):
    """A fake that, like libmpv, takes audio filters: one a crossfade can overlap."""

    def __init__(self, length_ms: int = 600_000) -> None:
        super().__init__(length_ms)
        self.chain = ""
        self.rate = 1.0
        self.closed = False

    def set_audio_filters(self, chain: str) -> None:
        self.chain = chain

    def audio_filters(self) -> str:
        return self.chain

    def set_rate(self, rate: float) -> None:
        self.rate = rate

    def audio_device(self) -> str:
        return ""

    def load(self, path: str) -> bool:
        self.playing = False  # an engine loads paused; autoplay starts it
        return super().load(path)

    def terminate(self) -> None:
        self.closed = True
        self.playing = False


def _overlapping(player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Bravo follows Alpha, with two seconds of a four-second crossfade left."""
    from quill.core.media import deck_settings as ds
    from quill.ui.audio import audio_engine

    _set(ds.CROSSFADE_KEY, "on")
    _set(ds.CROSSFADE_SECONDS_KEY, "4")
    player._reload_crossfade()
    _tracks(player, tmp_path)
    tail = _MpvLikeEngine(100_000)
    tail.chain = "lavfi=[equalizer=f=1000:t=q:w=1:g=3]"
    fresh: list[_MpvLikeEngine] = []

    def create_engine(*_a: Any, **_kw: Any) -> _MpvLikeEngine:
        fresh.append(_MpvLikeEngine(200_000))
        return fresh[-1]

    monkeypatch.setattr(audio_engine, "create_engine", create_engine)
    panel = player._player
    panel._engine, panel._loaded, panel._length_ms = tail, True, 100_000
    tail.position = 98_000
    panel.set_volume(80)
    return tail, fresh


def test_crossfade_overlaps_the_two_tracks_on_an_equal_power_curve(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tail, fresh = _overlapping(player, tmp_path, monkeypatch)
    player._crossfade_step(0.0)  # two seconds left: Bravo starts beside Alpha
    assert len(fresh) == 1
    bravo = fresh[0]
    assert player._player._engine is bravo and bravo.loaded[-1].endswith("Bravo.mp3")
    assert player._playlist_index == 1
    assert tail.playing and not tail.closed  # Alpha is still heard
    assert bravo.chain == tail.chain  # the sound effects go with it
    assert bravo.levels[-1] == 0  # Bravo starts silent
    player._player._loaded = True  # Bravo has loaded and plays
    bravo.playing = True
    player._crossfade_step(1.0)  # first heard: the overlap is what is left of Alpha
    assert player._overlap_ms == 2_000
    player._crossfade_step(2.0)  # halfway: both at cos(45) = sin(45), cubed root for mpv
    assert tail.levels[-1] == bravo.levels[-1] == 71
    assert tail.playing and bravo.playing  # the two sound together
    player._crossfade_step(3.0)
    assert tail.closed and player._overlap is None
    assert bravo.levels[-1] == 80 and player._player.volume() == 80


def test_a_skip_during_the_overlap_stops_the_old_track_at_once(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tail, _fresh = _overlapping(player, tmp_path, monkeypatch)
    player._crossfade_step(0.0)
    player._winamp_step(1)  # B: Charlie, now
    assert tail.closed and player._overlap is None


def test_no_overlap_when_nothing_follows_or_the_sleep_timer_stops_here(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tail, fresh = _overlapping(player, tmp_path, monkeypatch)
    player._sleep_eot = True  # Sleep: end of this track
    player._crossfade_step(0.0)
    assert fresh == [] and player._player._engine is tail
    player._sleep_eot = False
    player._replace_playlist(player._playlist[:1], whole_book=False, current=0)  # one file
    player._player._engine = tail
    player._crossfade_step(0.5)
    assert fresh == [] and player._player._engine is tail


def test_pausing_during_the_overlap_silences_the_old_track_too(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tail, fresh = _overlapping(player, tmp_path, monkeypatch)
    player._crossfade_step(0.0)
    player._player._loaded = True
    fresh[0].playing = False  # C, paused
    player._crossfade_step(1.0)
    assert tail.closed and player._overlap is None


def test_the_equal_power_curves() -> None:
    from quill.core.media.deck_settings import equal_power_gains, mpv_level_for_gain

    assert equal_power_gains(0, 4_000) == (1.0, 0.0)
    out_gain, in_gain = equal_power_gains(2_000, 4_000)
    assert abs(out_gain - in_gain) < 1e-9
    for elapsed in range(0, 4_001, 250):  # as loud all the way through
        a, b = equal_power_gains(elapsed, 4_000)
        assert abs(a * a + b * b - 1.0) < 1e-9
    assert equal_power_gains(5_000, 4_000) == (0.0, 1.0)
    assert mpv_level_for_gain(80, 1.0) == 80 and mpv_level_for_gain(80, 0.0) == 0
    assert mpv_level_for_gain(100, 0.125) == 50  # mpv's volume is cubic


def test_crossfade_off_never_touches_the_level(player: Any, tmp_path: Path) -> None:
    player._reload_crossfade()
    engine = _playing(player, length_ms=100_000, position_ms=99_000)
    _tracks(player, tmp_path)
    engine.levels.clear()
    player._crossfade_step(0.0)
    assert engine.levels == []


def test_a_skip_fades_in_only_when_chosen(player: Any, tmp_path: Path) -> None:
    from quill.core.media import deck_settings as ds

    _set(ds.CROSSFADE_KEY, "on")
    player._reload_crossfade()
    engine = _playing(player)
    _tracks(player, tmp_path)
    engine.levels.clear()
    player._winamp_step(1)
    assert 0 not in engine.levels  # a skip starts at your level
    _set(ds.CROSSFADE_MANUAL_KEY, "on")
    player._reload_crossfade()
    player._winamp_step(1)
    assert engine.levels[-1] == 0


# -- 8: what each kind of key says -----------------------------------------------


def test_each_kind_of_key_result_can_be_silenced(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core.media import deck_settings as ds
    from quill.ui.radio import winamp_keys as wk

    _playing(player)
    _tracks(player, tmp_path)
    for kind in ("volume", "track", "pause", "jump"):
        _set(ds.spoken_key(kind), "off")
    player.spoken.clear()
    _key(player, wx.WXK_UP, player._deck, monkeypatch)
    player._winamp_step(1)
    player._player._loaded = True  # the engine says it has loaded
    player._run_winamp_action(wk.ACTION_PAUSE)
    player._deck_to_start()
    assert player.spoken == []
    player._run_winamp_action(wk.ACTION_PAUSE)  # play is still on
    assert player.spoken == ["Playing"]


def test_every_spoken_kind_starts_on_and_is_declared() -> None:
    from quill.core.app_settings_index import PLAYER_SETTINGS
    from quill.core.media.config import MEDIA_DEFAULTS
    from quill.core.media.deck_settings import SPOKEN_KINDS, spoken_key

    keys = {entry.key for entry in PLAYER_SETTINGS}
    for spoken in SPOKEN_KINDS:
        assert MEDIA_DEFAULTS[spoken_key(spoken.kind)] is True
        assert f"player.say_{spoken.kind}" in keys


# -- 9: the chapter buttons ------------------------------------------------------


def test_the_chapter_buttons_are_hidden_without_chapters(player: Any) -> None:
    from quill.core.speech.chapters import Chapter

    panel = player._player
    player._sync_chapter_buttons()
    assert not panel._prev_btn.IsShown() and not panel._next_btn.IsShown()
    panel._chapters = [Chapter(index=0, title="One", start_ms=0, end_ms=60_000)]
    player._sync_chapter_buttons()
    assert panel._prev_btn.IsShown() and panel._next_btn.IsShown()
    panel._chapters = []
    player._sync_chapter_buttons()
    assert not panel._prev_btn.IsShown()


# -- 12: the equalizer -----------------------------------------------------------


def test_moving_an_equalizer_band_says_nothing_of_its_own(player: Any) -> None:
    panel = player._dsp_panel
    player.spoken.clear()
    panel._band_sliders[0].SetValue(3)
    panel._fire()
    panel._band_sliders[1].SetValue(2)
    panel._fire()
    assert "Audio effects applied." not in player.spoken
    assert len(player.spoken) <= 1  # at most "need the libmpv engine", once


def test_escape_from_the_equalizer_goes_back_to_the_deck(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    focused: list[str] = []
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    _key(player, wx.WXK_ESCAPE, player._dsp_panel._band_sliders[3], monkeypatch)
    assert focused == ["deck"]
    assert "goes back to the Deck" in player._dsp_panel._band_sliders[3].GetHelpText()


def test_the_presets_are_many_ordered_and_speakable() -> None:
    from quill.core.media.dsp import EQ_PRESET_ORDER, EQ_PRESETS

    keys = [key for key, _label in EQ_PRESET_ORDER]
    assert keys[0] == "flat" and len(keys) == len(set(keys)) == len(EQ_PRESETS) >= 35
    labels = [label for _key, label in EQ_PRESET_ORDER]
    assert all("&" not in label and "Hz" not in label for label in labels)
    for gains in EQ_PRESETS.values():
        assert len(gains) == 10 and all(-12 <= gain <= 12 for gain in gains)
    for wanted in ("Sub-bass", "De-ess, softer S sounds", "Audiobook", "Earbuds", "R and B"):
        assert wanted in labels


def test_every_player_control_has_a_spoken_name(player: Any) -> None:
    """GATE-A11Y in miniature: no control is left to Windows' guess."""
    from quill.ui.spoken_name import spoken_name

    labelable = tuple(
        getattr(wx, name) for name in ("Choice", "Slider", "ListBox", "TreeCtrl", "TextCtrl")
    )
    unnamed = []

    def walk(window: Any) -> None:
        for child in window.GetChildren():
            if isinstance(child, labelable) and not spoken_name(child):
                unnamed.append(f"{type(child).__name__} after {child.GetPrevSibling()}")
            walk(child)

    walk(player._main_panel)
    assert unnamed == []
    sliders = player._dsp_panel._band_sliders
    assert [spoken_name(slider) for slider in sliders[:2]] == ["31 hertz band", "62 hertz band"]
    assert spoken_name(sliders[5]) == "1 kilohertz band"
    assert spoken_name(player._player._position) == "Position"
    assert spoken_name(player._player._volume) == "Volume"


# -- 5, added: Home and End on the Volume slider ---------------------------------


class _SliderKey:
    def __init__(self, code: int) -> None:
        self.code = code

    def GetKeyCode(self) -> int:  # noqa: N802 - wx naming
        return self.code

    def ControlDown(self) -> bool:  # noqa: N802
        return False

    ShiftDown = AltDown = ControlDown

    def Skip(self, skip: bool = True) -> None:  # noqa: N802
        return None


@pytest.mark.parametrize("windows_keys", [False, True])
def test_home_and_end_on_the_volume_slider_are_silence_and_full(
    player: Any, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch, windows_keys: bool
) -> None:
    """Volume works as position does: Home the bottom, End the top, either layout."""
    from quill.core import slider_key_layout
    from quill.ui import slider_keys

    monkeypatch.setattr(slider_keys, "_data_dir", lambda: quill_data_dir)
    if windows_keys:
        slider_key_layout.save(quill_data_dir, slider_key_layout.WINDOWS)
    engine = _playing(player)
    volume = player._player._volume
    volume.SetValue(60)
    player.spoken.clear()
    volume._quill_up_means_more(_SliderKey(wx.WXK_HOME))
    assert volume.GetValue() == 0 and engine.levels[-1] == 0
    volume._quill_up_means_more(_SliderKey(wx.WXK_END))
    assert volume.GetValue() == 100 and engine.levels[-1] == 100
    assert player.spoken == []  # the reader says the value; the app adds nothing
    position = player._player._position
    position.SetValue(500)
    position._quill_up_means_more(_SliderKey(wx.WXK_HOME))
    assert position.GetValue() == 0  # and position keeps Home for the start
    assert "Home is 0 and End 100 percent" in volume.GetHelpText()
