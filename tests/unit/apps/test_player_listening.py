"""QUILL Player's listening aids from the Winamp screen reader scripts (part 2).

The owner's list (winamp.md, part 2, proposals 1 to 13), each driven through
the real window with a fake engine, keys pressed as the frame's key hook sees
them, and speech caught one level below ``_announce`` (the path braille
follows). Chapters exist, so every "end of" feature is tried on a chaptered
book as well as a plain track.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.unit.apps.test_player_deck_home import _key, _playing, _set, _tracks, player

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

__all__ = ["player"]  # the fixture, shared with test_player_deck_home


def _chaptered(app: Any) -> None:
    """Three chapters: 0-60 s, 60-120 s and 120-600 s."""
    from quill.core.speech.chapters import Chapter

    chapters = [
        Chapter(index=0, title="One", start_ms=0, end_ms=60_000),
        Chapter(index=1, title="Two", start_ms=60_000, end_ms=120_000),
        Chapter(index=2, title="Three", start_ms=120_000, end_ms=600_000),
    ]
    app._chapters = chapters
    app._player._chapters = list(chapters)


def _deck(app: Any) -> Any:
    return app._deck


# -- 1: the time readouts ---------------------------------------------------------


def test_alt_shift_1_says_the_time_elapsed(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _playing(player, position_ms=725_000, length_ms=3_600_000)
    _key(player, ord("1"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Elapsed 12 minutes 5 seconds"


def test_alt_shift_2_and_the_jaws_alt_shift_r_say_the_time_left(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player, position_ms=60_000, length_ms=600_000)
    _key(player, ord("2"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "9 minutes left"
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "9 minutes left"


def test_alt_shift_t_the_jaws_key_says_the_time_elapsed_too(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player, position_ms=30_000)
    _key(player, ord("T"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Elapsed 30 seconds"


def test_the_readouts_work_outside_the_deck_but_not_in_text(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player, position_ms=30_000)
    _key(player, ord("1"), player._player._play_btn, monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Elapsed 30 seconds"
    text = wx.TextCtrl(player.frame)
    try:
        before = list(player.spoken)
        _key(player, ord("1"), text, monkeypatch, shift=True, alt=True)
        assert player.spoken == before
    finally:
        text.Destroy()


def test_nothing_open_is_said_rather_than_a_time(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _key(player, ord("1"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Nothing is playing."


# -- 2: the play order, changing nothing ---------------------------------------------


def test_alt_shift_5_reads_the_play_order_and_changes_nothing(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    queue = player._play_queue()
    queue.cycle_repeat()  # all
    player._player.set_volume(60)
    _key(player, ord("5"), _deck(player), monkeypatch, shift=True, alt=True)
    said = player.spoken[-1]
    assert said.startswith("Shuffle off, repeat all, stop after this track off")
    assert said.endswith("sleep timer off, volume 60.")
    assert queue.repeat == "all" and not queue.shuffle
    _key(player, ord("S"), _deck(player), monkeypatch, shift=True, alt=True)  # JAWS's
    assert player.spoken[-1] == said


# -- 3: track N of M ------------------------------------------------------------------


def test_where_am_i_says_the_track_of_the_playlist_and_the_volume(
    player: Any, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._player.set_volume(40)
    player._deck_where_am_i()
    assert "Track 1 of 3" in player.spoken[-1]
    assert player.spoken[-1].endswith("Volume 40")


def test_the_next_track_on_its_own_says_where_it_sits(player: Any, tmp_path: Path) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._after_track_finished()
    assert player.spoken[-1] == "Next: Bravo, track 2 of 3."


# -- 4: the playing track in the Playlist -------------------------------------------


def test_ctrl_alt_down_goes_to_the_playing_track(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._playlist_index = 2
    focused: list[Any] = []
    monkeypatch.setattr(player._playlist_view, "SetFocus", lambda: focused.append(True))
    _key(player, wx.WXK_DOWN, _deck(player), monkeypatch, ctrl=True, alt=True)
    assert player._playlist_view.selected_rows() == [2]
    assert focused == [True]


def test_ctrl_alt_down_with_nothing_playing_says_so(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _key(player, wx.WXK_DOWN, _deck(player), monkeypatch, ctrl=True, alt=True)
    assert player.spoken[-1] == "Nothing in the Playlist is playing."


# -- 5: review the end, of the track or of the chapter --------------------------------


def test_shift_r_reviews_the_end_of_a_track_without_chapters(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=60_000, length_ms=600_000)
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True)
    assert engine.position == 590_000
    assert player.spoken[-1] == "The last 10 seconds of the track"


def test_shift_r_on_a_chaptered_book_reviews_the_end_of_this_chapter(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=70_000, length_ms=600_000)
    _chaptered(player)
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True)
    assert engine.position == 110_000  # chapter 2 ends at 2:00
    assert player.spoken[-1] == "The last 10 seconds of chapter 2"


def test_the_review_of_a_short_chapter_starts_no_earlier_than_the_chapter(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=70_000, length_ms=600_000)
    _chaptered(player)
    _set("media_review_seconds", "60")
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True)
    assert engine.position == 60_000  # not into chapter 1
    assert player.spoken[-1] == "The last 60 seconds of chapter 2"


def test_the_review_length_comes_from_preferences(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _playing(player, position_ms=0, length_ms=600_000)
    _set("media_review_seconds", "30")
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True)
    assert engine.position == 570_000


def test_the_review_plays_on_from_a_pause(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _playing(player)
    engine.playing = False
    _key(player, ord("R"), _deck(player), monkeypatch, shift=True)
    assert engine.playing


# -- 6: relative jumps ---------------------------------------------------------------


def test_alt_shift_j_jumps_by_what_is_typed_and_alt_j_repeats_it(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.ui.dialog_contract as contract

    engine = _playing(player, position_ms=120_000, length_ms=600_000)

    def answer(dialog: Any, *_args: Any, **_kw: Any) -> int:
        dialog.SetValue("-30")
        return wx.ID_OK

    monkeypatch.setattr(contract, "show_modal_dialog", answer)
    _key(player, ord("J"), _deck(player), monkeypatch, shift=True, alt=True)
    assert engine.position == 90_000
    assert player.spoken[-1].startswith("Back 30 seconds, 1 minute 30 seconds")
    _key(player, ord("J"), _deck(player), monkeypatch, alt=True)
    assert engine.position == 60_000


def test_alt_j_before_any_jump_says_how_to_make_one(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    _key(player, ord("J"), _deck(player), monkeypatch, alt=True)
    assert "Alt+Shift+J" in player.spoken[-1]


def test_a_jump_stops_at_the_ends(player: Any) -> None:
    engine = _playing(player, position_ms=10_000, length_ms=600_000)
    player._family_jump_by(-60_000)
    assert engine.position == 0
    player._family_jump_by(3_600_000)
    assert engine.position == 600_000


def test_go_to_position_takes_a_relative_amount(wx_session_app: Any) -> None:
    from quill.ui.media.go_to_position_dialog import GoToPositionDialog

    dialog = GoToPositionDialog(None, duration_ms=600_000, current_ms=60_000)
    try:
        dialog.EndModal = lambda _code: None  # type: ignore[method-assign]
        for typed, target in (("+5:00", 360_000), ("-30", 30_000), ("back 2:00", 0)):
            dialog._timecode.SetValue(typed)
            dialog._on_ok(None)
            assert dialog.get_target_ms() == target
        dialog._timecode.SetValue("1:00")  # still a plain timecode
        dialog._on_ok(None)
        assert dialog.get_target_ms() == 60_000
    finally:
        dialog.Destroy()


# -- 7: a stop marker, and F12 to continue -------------------------------------------


def test_ctrl_v_on_another_playlist_row_sets_a_stop_marker(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    view = player._playlist_view
    view.Focus(1)
    _key(player, ord("V"), view, monkeypatch, ctrl=True)
    assert player._stop_marker_row == 1
    assert player.spoken[-1].startswith("Stop marker after track 2, Bravo")
    assert not player._play_queue().stop_after_current  # the playing row's meaning is kept
    _key(player, ord("V"), view, monkeypatch, ctrl=True)
    assert player._stop_marker_row == -1
    assert player.spoken[-1] == "Stop marker cleared."


def test_playback_stops_where_the_marker_is_and_f12_continues(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._toggle_stop_marker(1)
    player._after_track_finished()  # Alpha ends: Bravo plays
    assert player._playlist_index == 1
    player._after_track_finished()  # Bravo, the marked one, ends
    assert player._playlist_index == 1
    assert player.spoken[-1] == "Stopped at the stop marker, after track 2, Bravo. F12 continues."
    _key(player, wx.WXK_F12, _deck(player), monkeypatch)
    assert player._playlist_index == 2
    assert player.spoken[-1] == "Charlie, track 3 of 3"


def test_f12_continues_after_stop_after_this_track(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._play_queue().toggle_stop_after_current()
    player._after_track_finished()
    assert player.spoken[-1] == "Stopped after this track. F12 continues."
    _key(player, wx.WXK_F12, _deck(player), monkeypatch)
    assert player._playlist_index == 1


def test_x_after_a_stop_continues_too(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    engine = _playing(player)
    _tracks(player, tmp_path)
    player._play_queue().toggle_stop_after_current()
    player._after_track_finished()
    engine.playing = False
    _key(player, ord("X"), _deck(player), monkeypatch)
    assert player._playlist_index == 1


# -- 8: balance and mono --------------------------------------------------------------


def test_balance_moves_in_tens_and_says_which_ear(player: Any) -> None:
    player._balance_step(-1)
    player._balance_step(-1)
    assert player.spoken[-1] == "Balance 20 percent left"
    player._balance_centre()
    assert player.spoken[-1] == "Balance centre"
    assert player._dsp_panel.settings().balance == 0


def test_balance_and_mono_are_remembered(player: Any) -> None:
    from quill.apps.player_transport import deck_pref

    player._balance_step(1)
    player._mono_toggle()
    assert deck_pref("media_balance") == "10"
    assert deck_pref("media_mono") == "on"
    player._dsp_panel.restore_balance(0, False)
    player._restore_balance()
    assert player._dsp_panel.balance() == 10 and player._dsp_panel.mono()


def test_mono_on_a_mono_recording_says_it_changes_nothing(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.media.audio_facts as facts

    _playing(player)
    monkeypatch.setattr(facts, "read_audio_facts", lambda _p: facts.AudioFacts(channels=1))
    player._mono_toggle()
    assert player.spoken[-1] == "Mono on. This recording is mono already, so it sounds the same."
    player._mono_toggle()
    assert player.spoken[-1] == "Mono off"


def test_the_balance_slider_reads_as_words(player: Any) -> None:
    from quill.core.media.readouts import balance_text

    slider = player._dsp_panel._balance
    slider.SetValue(-30)
    assert balance_text(slider.GetValue()) == "30 percent left"
    assert slider.GetLineSize() == 1  # 1 percent; Page Up and Down, 10


def test_the_sound_menu_has_balance_presets_and_the_equalizer_in_words(player: Any) -> None:
    labels = _menu_labels(player)
    for label in (
        "Balance &Left\tCtrl+Alt+Shift+Left",
        "&Mono On or Off\tCtrl+Alt+Shift+M",
        "Volume &33 Percent\tAlt+Shift+7",
        "Say E&qualizer and Effects\tCtrl+Shift+E",
        "Play Histor&y...\tCtrl+H",
        "&Review the End\tShift+R",
        "&Choose...\tAlt+Shift+Z",
    ):
        assert label in labels


# -- 9: volume presets ----------------------------------------------------------------


def test_the_volume_presets_set_33_66_and_100(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _playing(player)
    _key(player, ord("7"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player._player.volume() == 33
    assert player.spoken[-1] == "Volume 33"
    _key(player, ord("."), _deck(player), monkeypatch, ctrl=True, alt=True)  # JAWS's
    assert player._player.volume() == 66
    _key(player, ord("9"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player._player.volume() == 100


def test_a_preset_says_nothing_when_volume_speech_is_off(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    _set("media_say_volume", "off")
    before = list(player.spoken)
    _key(player, ord("7"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player._player.volume() == 33
    assert player.spoken == before


# -- 10: the equalizer's keys ----------------------------------------------------------


def test_n_on_the_audio_page_sets_the_bands_aside_and_puts_them_back(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    panel = player._dsp_panel
    band = panel._band_sliders[0]
    band.SetValue(6)
    _key(player, ord("N"), band, monkeypatch)
    assert player.spoken[-1] == "Equalizer off. N puts the bands back."
    assert band.GetValue() == 0
    _key(player, ord("N"), band, monkeypatch)
    assert player.spoken[-1] == "Equalizer on"
    assert band.GetValue() == 6


def test_backquote_steps_the_volume_boost(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    panel = player._dsp_panel
    band = panel._band_sliders[0]
    _key(player, 96, band, monkeypatch)
    assert player.spoken[-1].startswith("Volume boost ")
    assert panel._boost.GetSelection() == 1
    _key(player, 96, band, monkeypatch, shift=True)
    assert panel._boost.GetSelection() == 0


def test_ctrl_shift_e_says_the_preset_and_every_band(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    player._dsp_panel._band_sliders[0].SetValue(3)
    _key(player, ord("E"), _deck(player), monkeypatch, ctrl=True, shift=True)
    said = player.spoken[-1]
    assert said.startswith("Equalizer, preset ")
    assert "31 hertz plus 3 decibels" in said
    assert "Balance centre" in said


def test_a_band_key_says_its_gain_in_words(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    band = player._dsp_panel._band_sliders[0]
    _key(player, ord("1"), band, monkeypatch)
    assert player.spoken[-1] == "31 hertz band plus 1 decibel"


# -- 11: the audio facts in File Info --------------------------------------------------


def test_file_info_gives_bit_rate_sample_rate_and_channels(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.media.audio_facts as facts

    _playing(player)
    monkeypatch.setattr(
        facts,
        "read_audio_facts",
        lambda _p: facts.AudioFacts(bitrate_bps=64_000, sample_rate_hz=22_050, channels=1),
    )
    text = player._file_info_text()
    assert "Bit rate: 64 kilobits per second" in text
    assert "Sample rate: 22.05 kilohertz" in text
    assert "Channels: Mono" in text


# -- 12: the sleep timer ---------------------------------------------------------------


def test_end_of_chapter_on_an_item_without_chapters_is_refused_in_words(player: Any) -> None:
    from quill.apps.player_sleep import END_OF_CHAPTER

    _playing(player)
    player._set_sleep(END_OF_CHAPTER)
    assert player.spoken[-1] == "This item has no chapters. Choose End of this track instead."
    assert not player._sleep_eoc


def test_end_of_chapter_pauses_with_a_fade_when_the_chapter_is_crossed(player: Any) -> None:
    from quill.apps.player_sleep import END_OF_CHAPTER

    engine = _playing(player, position_ms=30_000)
    _chaptered(player)
    player._set_sleep(END_OF_CHAPTER)
    assert player.spoken[-1] == "Sleep at the end of this chapter."
    assert player._status_values()[4] == ("Sleep", "End of chapter")
    engine.position = 61_000
    player._sleep_tick()
    while player._player.fading():
        player._player.fade_step()
    assert not engine.playing
    assert engine.position == 61_000  # paused, so the place is kept
    assert player.spoken[-1] == "End of chapter. Paused. Goodnight."


def test_end_of_track_stops_when_the_track_ends(player: Any, tmp_path: Path) -> None:
    from quill.apps.player_sleep import END_OF_TRACK

    _playing(player)
    _tracks(player, tmp_path)
    player._set_sleep(END_OF_TRACK)
    player._after_track_finished()
    assert player._playlist_index == 0  # nothing more played
    assert player.spoken[-1] == "End of track. Sleep timer: stopped. Goodnight."


def test_minutes_show_what_is_left_and_alt_shift_5_says_it(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    player._set_sleep(20)
    assert player._status_values()[4] == ("Sleep", "20 min")
    _key(player, ord("5"), _deck(player), monkeypatch, shift=True, alt=True)
    assert "sleep in 20 minutes" in player.spoken[-1] or "sleep in 19 minutes" in player.spoken[-1]


def test_custom_minutes_takes_a_typed_number(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.apps.player_sleep import CUSTOM

    def answer(dialog: Any, *_args: Any, **_kw: Any) -> int:
        dialog.SetValue("25")
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    player._set_sleep(CUSTOM)
    assert player.spoken[-1] == "Sleep timer set for 25 minutes."


def test_the_timer_firing_fades_out_and_pauses(player: Any) -> None:
    engine = _playing(player, position_ms=45_000)
    player._set_sleep(15, speak=False)
    player._on_sleep_fired()
    while player._player.fading():
        player._player.fade_step()
    assert not engine.playing and engine.position == 45_000
    assert player.spoken[-1] == "Sleep timer: paused. Goodnight."
    assert player._status_values()[4] == ("Sleep", "Off")


def test_alt_shift_z_offers_every_choice(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def answer(dialog: Any, *_args: Any, **_kw: Any) -> int:
        seen.append([_sleep_labels()[dialog.GetSelection()]])  # the current one, Off
        dialog.SetSelection(7)  # End of this track
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    _key(player, ord("Z"), _deck(player), monkeypatch, shift=True, alt=True)
    assert seen == [["Off"]]
    assert _sleep_labels()[7] == "End of this track"
    assert player.spoken[-1] == "Sleep at the end of this track."


def _sleep_labels() -> list[str]:
    from quill.apps.player_sleep import SLEEP_CHOICES

    return [label for _minutes, label in SLEEP_CHOICES]


# -- 13: Play History -------------------------------------------------------------------


def test_what_plays_goes_on_top_of_the_history(player: Any, tmp_path: Path) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._winamp_step(1)
    rows = player._history_rows()
    assert rows[0].title == "Bravo"
    assert rows[0].location.endswith("Bravo.mp3")


def test_the_history_window_reopens_and_removes(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.ui.media import play_history_dialog

    path = tmp_path / "Old.mp3"
    path.write_bytes(b"")
    player._remember_played("Old", str(path))
    player._remember_played("Gone", str(tmp_path / "Gone.mp3"))
    opened: list[Path] = []
    monkeypatch.setattr(player, "_load_book", lambda p: opened.append(Path(p)))

    def answer(dialog: Any, *_args: Any, **_kw: Any) -> int:
        dialog._list.SetSelection(1)  # Old
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    player._on_play_history()
    assert opened == [path]
    assert play_history_dialog.PlayHistoryDialog is not None


def test_the_history_window_says_a_missing_file(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    player._remember_played("Gone", str(tmp_path / "Gone.mp3"))
    monkeypatch.setattr(player, "_show_modal_dialog", lambda *_a, **_k: wx.ID_OK)
    player._on_play_history()
    assert "Gone" in player.spoken[-1]


def test_clear_history_empties_it_and_says_how_many(wx_session_app: Any) -> None:
    from quill.ui.media.play_history_dialog import PlayHistoryDialog

    said: list[str] = []
    dialog = PlayHistoryDialog(None, ["Alpha", "Bravo"], announce=said.append)
    try:
        dialog._remove_chosen()
        assert dialog.removed_rows() == {0}
        assert dialog.chosen_row() == 1
        dialog._clear()
        assert dialog.removed_rows() == {0, 1}
        assert said[-1] == "History cleared: 1 item."
    finally:
        dialog.Destroy()


def test_an_empty_history_says_so(player: Any) -> None:
    player._on_play_history()
    assert player.spoken[-1] == "The play history is empty. Items appear here as they play."


def _menu_labels(app: Any) -> set[str]:
    labels: set[str] = set()

    def walk(menu: Any) -> None:
        for item in menu.GetMenuItems():
            labels.add(item.GetItemLabel())
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())

    bar = app.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    return labels


# -- the rest of the scripts' list (2026-12-24) ------------------------------------


def test_alt_shift_6_says_the_title_and_where_it_sits(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _playing(player)
    _tracks(player, tmp_path)
    player._winamp_step(1)
    _playing(player)  # the fake engine stands in for Bravo's
    player._now_playing.SetValue("Bravo")
    _key(player, ord("6"), _deck(player), monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Bravo, track 2 of 3"


def test_balance_moves_one_percent_on_the_fine_keys_and_the_slider_arrows(player: Any) -> None:
    player._balance_step(1, fine=True)
    player._balance_step(1, fine=True)
    assert player.spoken[-1] == "Balance 2 percent right"
    assert player._dsp_panel._balance.GetPageSize() == 10


def test_balance_on_a_mono_recording_says_it_needs_mono_on(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.media.audio_facts as facts

    _playing(player)
    monkeypatch.setattr(facts, "read_audio_facts", lambda _p: facts.AudioFacts(channels=1))
    player._balance_step(-1)
    assert player.spoken[-1] == (
        "Balance 10 percent left. This recording is mono, so balance moves it only with Mono on"
    )


def test_remove_all_bookmarks_asks_first_and_cancel_keeps_them(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)
    player._bookmarks.add(player._book_key, 5_000)
    player._bookmarks.add(player._book_key, 9_000)
    monkeypatch.setattr(player, "_show_modal_dialog", lambda *_a, **_k: wx.ID_NO)
    player._on_remove_all_bookmarks()
    assert len(player._bookmarks.list(player._book_key)) == 2
    monkeypatch.setattr(player, "_show_modal_dialog", lambda *_a, **_k: wx.ID_YES)
    player._on_remove_all_bookmarks()
    assert player._bookmarks.list(player._book_key) == []
    assert player.spoken[-1] == "Removed 2 bookmarks."
    player._on_remove_all_bookmarks()
    assert player.spoken[-1] == "This item has no bookmarks."


def test_import_bookmarks_reads_an_export_into_this_item(
    player: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import quill.ui.media.bookmark_actions as actions

    _playing(player)
    shared = tmp_path / "shared.md"
    shared.write_text(
        "# Bookmarks — Book\n\n- **0:00:05** — Opening\n- **0:01:30** — The good part\n",
        encoding="utf-8",
    )

    class _Picker:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def __enter__(self) -> _Picker:
            return self

        def __exit__(self, *_a: Any) -> None:
            return None

        def ShowModal(self) -> int:  # noqa: N802 - wx shape
            return wx.ID_OK

        def GetPath(self) -> str:  # noqa: N802 - wx shape
            return str(shared)

    monkeypatch.setattr(actions.wx, "FileDialog", _Picker)
    player._on_import_bookmarks()
    marks = player._bookmarks.list(player._book_key)
    assert [(m.position_ms, m.note) for m in marks] == [
        (5_000, "Opening"),
        (90_000, "The good part"),
    ]
    assert player.spoken[-1] == "Imported 2 bookmarks."
    player._on_import_bookmarks()
    assert player.spoken[-1] == "Every bookmark there is here already."


def test_go_to_position_says_the_length_and_where_you_are(wx_session_app: Any) -> None:
    from quill.ui.media.go_to_position_dialog import GoToPositionDialog, length_words

    assert length_words(3_720_000, 725_000) == (
        "Length 1 hour 2 minutes. You are at 12 minutes 5 seconds."
    )
    assert length_words(0, 0) == "The length is not known."
    dialog = GoToPositionDialog(None, duration_ms=600_000, current_ms=60_000)
    try:
        assert dialog._length_text == "Length 10 minutes. You are at 1 minute."
    finally:
        dialog.Destroy()


def test_the_new_rows_are_on_the_menus(player: Any) -> None:
    labels = _menu_labels(player)
    for label in (
        "Say T&itle\tAlt+Shift+6",
        "One Percent L&eft\tCtrl+Alt+Shift+PgUp",
        "Import Bookmarks from a &File...\tCtrl+Alt+Shift+I",
        "&Remove All Bookmarks for This Item...\tAlt+Shift+Delete",
    ):
        assert label in labels
