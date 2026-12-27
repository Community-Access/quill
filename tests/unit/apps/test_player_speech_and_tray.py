"""QUILL Player 1.0 in the real window: verbosity, the braille line, the tray, speed.

What a listener meets: Minimal and Verbose change what a key says and Normal
does not; a key's braille is the status line led by what it changed; a line
nobody asked for waits its turn and stays off the display of another app; every
tray row runs the command its key runs; and the speed goes past 1.5 -- to 2, 3
and 5, and past 5 once Fastest Speed is raised -- by keys, Set Speed and voice.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.media import braille_status_line as bsl  # noqa: E402
from quill.core.media.player_verbosity import VERBOSITY_KEY, PlayFacts  # noqa: E402

BOOK = PlayFacts(
    state="Paused",
    position_ms=12 * 60_000,
    length_ms=60 * 60_000,
    speed=1.5,
    chapter_index=2,
    chapter_count=14,
    chapter_title="The Return",
    title="Dracula",
)


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any):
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


def _save(key: str, value: str) -> None:
    from quill.apps.player_transport import save_deck_pref

    save_deck_pref(key, value)


# -- verbosity ------------------------------------------------------------------


def test_normal_says_what_it_always_said(player) -> None:
    player._say("track", "Bravo, track 2 of 3")
    assert player.said[-1] == "Bravo, track 2 of 3"


def test_minimal_says_the_title_only(player) -> None:
    _save(VERBOSITY_KEY, "minimal")
    player._say("track", "Bravo, track 2 of 3")
    player._say("seek", "12 minutes of 1 hour")
    assert player.said[-2:] == ["Bravo", "12 minutes"]


def test_verbose_adds_the_time_left(player, monkeypatch) -> None:
    _save(VERBOSITY_KEY, "verbose")
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    player._say("pause", "Paused")
    assert player.said[-1] == "Paused, 48 minutes left"


def test_a_kind_turned_off_stays_off_at_every_level(player) -> None:
    from quill.core.media.deck_settings import spoken_key

    _save(spoken_key("track"), "off")
    _save(VERBOSITY_KEY, "verbose")
    player._say("track", "Bravo, track 2 of 3")
    assert player.said == []


# -- the braille status line ------------------------------------------------------


class _Service:
    def __init__(self) -> None:
        self.sent: list[Any] = []

    def announce(self, announcement: Any) -> None:
        self.sent.append(announcement)


@pytest.fixture
def service(player, monkeypatch) -> _Service:
    recorder = _Service()
    monkeypatch.setattr(player, "_announce_service", lambda: recorder)
    del player._announce  # the shell's own _announce, through the service
    return recorder


def test_a_key_brailles_the_line_led_by_what_it_changed(player, service, monkeypatch) -> None:
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    player._say("speed", "Speed 1.5.")
    sent = service.sent[-1]
    assert sent.text == "Speed 1.5."  # speech says only what changed
    assert sent.braille_text == "1.5x Paused 0:12:00/1:00:00 Ch 3/14 The Return"


def test_volume_brailles_its_own_words(player, service, monkeypatch) -> None:
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    player._say("volume", "Volume 50")
    assert service.sent[-1].braille_text == ""  # the braille is the spoken text


def test_with_the_line_off_braille_follows_speech(player, service, monkeypatch) -> None:
    _save(bsl.BRAILLE_STATUS_KEY, "off")
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    player._say("pause", "Paused")
    assert service.sent[-1].braille_text == ""


def _unasked(player, monkeypatch, *, active: bool, backend: str = "prism") -> list[float]:
    from types import SimpleNamespace

    from quill.apps import player_speech

    clock = [100.0]
    monkeypatch.setattr(player_speech.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(player.frame, "IsActive", lambda: active)
    engine = SimpleNamespace(state=lambda: SimpleNamespace(active_backend=backend))
    monkeypatch.setattr(player, "_announcement_engine", engine)
    return clock


def test_a_chapter_crossed_is_brailled_once_when_the_display_is_free(
    player, service, monkeypatch
) -> None:
    from dataclasses import replace

    clock = _unasked(player, monkeypatch, active=True)
    facts = [replace(BOOK, state="Playing")]
    monkeypatch.setattr(player, "_play_facts", lambda: facts[0])
    player._braille_status_tick()  # the first tick is not a change
    facts[0] = replace(facts[0], chapter_index=3, chapter_title="Night")
    clock[0] = 110.0
    player._braille_status_tick()
    braille_only = [a for a in service.sent if a.channels is not None]
    assert [a.text for a in braille_only] == ["Ch 4/14 Night Playing 0:12:00/1:00:00 1.5x"]
    clock[0] = 111.0
    player._braille_status_tick()  # the clock alone moves nothing
    assert len([a for a in service.sent if a.channels is not None]) == 1


def test_nothing_unasked_in_the_background_or_under_narrator(player, service, monkeypatch) -> None:
    from dataclasses import replace

    for active, backend in ((False, "prism"), (True, "uia_notification")):
        clock = _unasked(player, monkeypatch, active=active, backend=backend)
        facts = [replace(BOOK, state="Playing")]
        monkeypatch.setattr(player, "_play_facts", lambda f=facts: f[0])
        player._braille_status_tick()
        facts[0] = replace(facts[0], chapter_index=5)
        clock[0] += 30
        player._braille_status_tick()
    assert [a for a in service.sent if a.channels is not None] == []


def test_ctrl_f6_brailles_the_line_now(player, service, monkeypatch) -> None:
    _unasked(player, monkeypatch, active=True)
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    player._braille_status_now()
    assert service.sent[-1].text == "Paused 0:12:00/1:00:00 1.5x Ch 3/14 The Return"
    assert service.sent[-1].channels is not None  # braille only: a clock read aloud is wrong


# -- the tray ------------------------------------------------------------------------


def _tray_menu(player) -> Any:
    menu = wx.Menu()
    player._build_tray_menu(menu)
    return menu


def test_the_tray_menu_opens_with_what_is_playing(player, monkeypatch) -> None:
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    menu = _tray_menu(player)
    first = menu.FindItemByPosition(0)
    assert first.GetItemLabelText() == "Paused: The Return, chapter 3 of 14"
    assert not first.IsEnabled()
    assert menu.FindItemByPosition(1).IsSeparator()


def test_with_nothing_open_the_tray_says_so(player) -> None:
    assert _tray_menu(player).FindItemByPosition(0).GetItemLabelText() == "Nothing is loaded"


def test_every_tray_row_shows_its_key_and_no_access_key_repeats(player) -> None:
    from quill.apps.player_tray import TRAY_ROWS

    menu = _tray_menu(player)
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()][2:]
    assert [label.split("\t")[1] for label in labels] == [key for _l, key, _h, _t in TRAY_ROWS]
    letters = [label[label.index("&") + 1].lower() for label in labels]
    assert len(set(letters)) == len(letters) and not {"s", "e"} & set(letters)


@pytest.mark.parametrize(
    ("row", "command", "args"),
    [
        (0, "_winamp_pause", ()),
        (1, "_winamp_stop", ()),
        (2, "_winamp_step", (1,)),
        (3, "_winamp_step", (-1,)),
        (4, "_speed_step", (1,)),
        (5, "_speed_step", (-1,)),
    ],
)
def test_each_tray_row_reaches_its_command(player, monkeypatch, row, command, args) -> None:
    ran: list[tuple] = []
    monkeypatch.setattr(player, command, lambda *a: ran.append(a))
    monkeypatch.setattr(player, "_tray_later", lambda run: player._tray_run(run))
    menu = _tray_menu(player)
    item = menu.GetMenuItems()[2 + row]
    menu.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, item.GetId()))
    assert ran == [args]


def test_the_mute_row_mutes(player, monkeypatch) -> None:
    muted: list[bool] = []
    monkeypatch.setattr(player._player, "has_media", lambda: True)
    monkeypatch.setattr(player._player, "toggle_mute", lambda: muted.append(True))
    monkeypatch.setattr(player, "_tray_later", lambda run: player._tray_run(run))
    menu = _tray_menu(player)
    menu.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, menu.GetMenuItems()[8].GetId()))
    assert muted == [True]


def test_a_tray_row_waits_for_the_menu_to_close(player, monkeypatch) -> None:
    from quill.apps import player_tray

    later: list[int] = []
    monkeypatch.setattr(wx, "CallLater", lambda ms, _fn: later.append(ms))
    player._tray_later(lambda: None)
    assert later == [player_tray.TRAY_DELAY_MS]


def test_with_a_dialog_open_the_tray_brings_it_forward(player, monkeypatch) -> None:
    from quill.ui.modal_stack import stack_of

    raised: list[bool] = []

    class _Dialog:
        def __bool__(self) -> bool:
            return True

        def Raise(self) -> None:  # noqa: N802 - wx's name
            raised.append(True)

    ran: list[bool] = []
    stack_of(player).push(_Dialog())
    player._tray_run(lambda: ran.append(True))
    assert raised == [True] and ran == []


# -- speed: well past 1.5 -------------------------------------------------------------


class _Engine:
    def __init__(self) -> None:
        self.rates: list[float] = []

    def set_rate(self, rate: float) -> None:
        self.rates.append(rate)


def _playing(player, monkeypatch) -> _Engine:
    engine = _Engine()
    monkeypatch.setattr(player._player, "has_media", lambda: True)
    monkeypatch.setattr(player._player, "_engine", engine)
    # What the speech shaping reads; the speed is what is under test here.
    monkeypatch.setattr(player, "_play_facts", lambda: PlayFacts())
    return engine


def test_the_speed_keys_go_to_2_3_and_5_and_stop_at_5(player, monkeypatch) -> None:
    engine = _playing(player, monkeypatch)
    for _ in range(30):
        player._speed_step(1)
    assert {2.0, 3.0, 5.0} <= set(engine.rates)
    assert max(engine.rates) == 5.0
    assert player.said[-1] == "Already at 5 times speed."


def test_raising_fastest_speed_lets_the_keys_and_voice_go_past_5(player, monkeypatch) -> None:
    from quill.core.media import speed_prefs
    from quill.core.paths import app_data_dir

    engine = _playing(player, monkeypatch)
    speed_prefs.save(app_data_dir(), speed_prefs.SpeedPrefs(fastest=8.0))
    for _ in range(40):
        player._speed_step(1)
    assert max(engine.rates) == 8.0
    # Voice commands, on a Speed choice built when the top was still 5.
    assert player._player.set_speed(7.0) == 7.0
    assert player._player.set_speed(12.0) == 8.0
    assert player._player.set_speed(6.0) == 6.0
    stepped = player._player.step_speed(1)  # "faster": the next row past 6
    assert stepped is not None and 6.0 < stepped <= 8.0


def test_set_speed_takes_3_times_and_clamps_to_fastest(player, monkeypatch) -> None:
    from quill.ui import speed_prefs

    engine = _playing(player, monkeypatch)

    def answer(text: str):
        def show(dialog: Any) -> int:
            dialog.SetValue(text)
            return wx.ID_OK

        return show

    monkeypatch.setattr(
        speed_prefs,
        "ask_speed",
        lambda host, cur, show=None, _real=speed_prefs.ask_speed: _real(
            host, cur, show=answer(next(answers))
        ),
    )
    answers = iter(["3", "50"])
    player._on_set_speed()
    player._on_set_speed()
    assert engine.rates == [3.0, 5.0]


# -- the final accessibility review (2026-12-26) ------------------------------------


def test_a_key_result_is_not_brailled_again_by_the_status_tick(
    player, service, monkeypatch
) -> None:
    """One write per key: the line a key brailled never comes back unasked."""
    from dataclasses import replace

    clock = _unasked(player, monkeypatch, active=True)
    facts = [replace(BOOK, state="Playing")]
    monkeypatch.setattr(player, "_play_facts", lambda: facts[0])
    player._braille_status_tick()
    facts[0] = BOOK  # C pressed: Paused
    player._say("pause", "Paused")
    for clock[0] in (101.0, 104.0, 110.0):
        player._braille_status_tick()
    assert [a for a in service.sent if a.channels is not None] == []


def test_a_kind_switched_off_is_not_brailled_unasked_either(player, service, monkeypatch) -> None:
    from dataclasses import replace

    from quill.core.media.deck_settings import spoken_key

    _save(spoken_key("pause"), "off")
    clock = _unasked(player, monkeypatch, active=True)
    facts = [replace(BOOK, state="Playing")]
    monkeypatch.setattr(player, "_play_facts", lambda: facts[0])
    player._braille_status_tick()
    facts[0] = BOOK
    player._say("pause", "Paused")
    clock[0] = 110.0
    player._braille_status_tick()
    assert service.sent == []


def test_a_change_made_in_the_background_is_not_brailled_on_return(
    player, service, monkeypatch
) -> None:
    from dataclasses import replace

    active = [False]
    clock = _unasked(player, monkeypatch, active=True)
    monkeypatch.setattr(player.frame, "IsActive", lambda: active[0])
    facts = [replace(BOOK, state="Playing")]
    monkeypatch.setattr(player, "_play_facts", lambda: facts[0])
    player._braille_status_tick()
    facts[0] = replace(facts[0], chapter_index=5, chapter_title="Away")
    clock[0] = 110.0
    player._braille_status_tick()  # in another program
    active[0] = True  # Alt+Tab back
    for clock[0] in (111.0, 115.0):
        player._braille_status_tick()
    assert [a for a in service.sent if a.channels is not None] == []


def test_the_speed_engine_limit_is_brailled_as_well_as_spoken(player, service, monkeypatch) -> None:
    monkeypatch.setattr(player, "_play_facts", lambda: BOOK)
    note = "The Windows playback engine plays up to 4 times; the mpv playback engine goes faster."
    player._say("speed", f"Speed 5. {note}")
    assert service.sent[-1].braille_text.endswith(note)


def test_verbose_track_format_is_brailled(player, service, monkeypatch) -> None:
    track = PlayFacts(
        state="Playing", track_index=1, track_count=3, title="Bravo", item_format="MP3"
    )
    _save(VERBOSITY_KEY, "verbose")
    monkeypatch.setattr(player, "_play_facts", lambda: track)
    player._say("track", "Bravo, track 2 of 3")
    assert service.sent[-1].text == "Bravo, track 2 of 3, MP3"
    assert service.sent[-1].braille_text.startswith("Trk 2/3 Bravo, MP3 ")


def test_the_tray_label_keeps_an_ampersand_in_a_title(player, monkeypatch) -> None:
    song = PlayFacts(state="Playing", title="Simon & Garfunkel")
    monkeypatch.setattr(player, "_play_facts", lambda: song)
    menu = _tray_menu(player)  # kept: an item outlives nothing of its menu
    first = menu.FindItemByPosition(0)
    assert first.GetItemLabel() == "Playing: Simon && Garfunkel"
    assert first.GetItemLabelText() == "Playing: Simon & Garfunkel"


def test_an_untitled_chapter_names_the_book(player, monkeypatch) -> None:
    from dataclasses import replace

    monkeypatch.setattr(player, "_play_facts", lambda: replace(BOOK, chapter_title=""))
    assert player._tray_status_text() == "Paused: Dracula, chapter 3 of 14"
