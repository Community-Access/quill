"""QUILL Player with plugins on: speed, gapless playback and crossfade keep the plugins.

The real Player window and the real route (:class:`PluginRoute`), with a
session that records what the helper is asked instead of starting one. What a
listener would notice is what is checked: a speed key never drops the plugins
or says they are off; near a track's end the helper is told what follows by
Player's own order rules; and the title, the Playlist, the play history and
"Next: ..." move at the moment the helper is *heard* to reach the next track,
with no second open and no fade laid on top of the helper's own mix.
"""

from __future__ import annotations

import gc
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.media import deck_settings as ds  # noqa: E402
from quill.core.media.player_playlist import track_item  # noqa: E402
from quill.core.media.plugin_host.router import (  # noqa: E402
    FALLBACK_WORDS,
    HelperEngine,
    NextTrack,
    PluginRoute,
    mpv_gain,
)


class Session:
    """A helper session that plays nothing: it keeps what it was asked."""

    position = 0.0
    position_at = 0.0
    position_since = 0
    position_track = 0
    device_name = "Speakers (Fake)"
    stalled = False

    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, object]]] = []
        self._ids = 0

    def next_id(self) -> int:
        self._ids += 1
        return self._ids

    def send(self, cmd: str, *, ident: int | None = None, **fields: object) -> int:
        ident = ident if ident is not None else self.next_id()
        self.sent.append((cmd, {"id": ident, **fields}))
        return ident

    def asked(self, cmd: str) -> list[dict[str, object]]:
        return [fields for name, fields in self.sent if name == cmd]

    def close(self) -> None:
        pass


class Mpv:
    """Player's libmpv engine, as far as the route touches it while the helper plays."""

    def __init__(self) -> None:
        self.loads: list[str] = []
        self.rate = 1.0

    def load(self, path: str) -> bool:
        self.loads.append(path)
        return True

    def close(self) -> None:
        pass

    def position_ms(self) -> int:
        return 0

    def length_ms(self) -> int:
        return 0

    def is_playing(self) -> bool:
        return False

    def set_volume(self, percent: int) -> None:
        pass

    def set_rate(self, rate: float) -> None:
        self.rate = rate

    def set_audio_filters(self, chain: str) -> None:
        pass

    def audio_device(self) -> str:
        return ""


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, tmp_path: Path):  # type: ignore[no-untyped-def]
    """The Player window, plugins on, three files in the Playlist, the first one playing."""
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    said: list[str] = []
    frame._announce = said.append  # type: ignore[method-assign]
    frame.said = said  # type: ignore[attr-defined]
    panel = frame._player
    session = Session()
    mpv = Mpv()
    route = PluginRoute(
        direct=mpv,
        make_session=lambda *_a: session,  # type: ignore[arg-type,return-value]
        announce=said.append,
        call_soon=lambda work: work(),
        run_soon=lambda work: work(),
        on_loaded=panel._on_engine_loaded,
        on_finished=panel._on_engine_finished,
        on_error=panel._on_engine_error,
        next_track=frame._plugin_next_track,
        on_advanced=frame._plugin_track_advanced,
    )
    route.helper = HelperEngine(session)  # type: ignore[arg-type]
    panel._engine = route
    frame._plugin_route = route
    files = []
    for name in ("One", "Two", "Three"):
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        files.append(path)
    frame._replace_playlist([track_item(path) for path in files], whole_book=False)
    frame.session, frame.route, frame.mpv, frame.files = session, route, mpv, files  # type: ignore[attr-defined]
    frame._play_row(0)
    opened = session.asked("open")[-1]["id"]
    route._event({"ev": "opened", "id": opened, "duration": 200.0})
    said.clear()
    try:
        yield frame
    finally:
        for timer in [o for o in gc.get_objects() if isinstance(o, wx.Timer)]:
            if timer.IsRunning():
                timer.Stop()
        frame.frame.Destroy()


def _heard(player: Any, seconds: float, *, track: int | None = None) -> None:
    """The helper reports the place being heard, as it does four times a second."""
    session = player.session
    session.position = seconds
    session.position_track = track if track is not None else player.route.helper.open_id
    session.position_since = 10_000  # every seek so far has been heard
    player.route._event({
        "ev": "pos",
        "t": seconds,
        "paused": False,
        "track": session.position_track,
    })


def _helper_goes_on(player: Any, *, length: float = 150.0) -> None:
    """The cued file's first block is heard: what the real helper says then."""
    cue = player.session.asked("cue")[-1]
    _heard(player, 0.01, track=int(cue["id"]))  # type: ignore[call-overload]
    player.route._event({"ev": "track", "id": cue["id"], "path": cue["path"], "duration": length})


def _crossfade(player: Any, seconds: int) -> None:
    player._crossfade_config = (True, False, seconds * 1000)


# -- speed ------------------------------------------------------------------------------


def test_the_speed_keys_keep_the_plugins_in_the_sound(player: Any) -> None:
    assert player.route.on_helper
    player._speed_step(+1)
    player._speed_step(+1)
    speeds = [fields["rate"] for fields in player.session.asked("speed")]
    assert len(speeds) == 2 and speeds[1] > speeds[0] > 1.0
    assert player.mpv.rate == speeds[1]  # libmpv knows it too, should the helper ever stop
    assert player.route.on_helper and player.mpv.loads == []  # never back to libmpv
    assert len(player.session.asked("open")) == 1  # and the track did not start again
    assert not any("lugins" in line for line in player.said)  # nothing about plugins is said
    assert any(line.startswith("Speed") or "speed" in line for line in player.said)
    assert "speed" not in FALLBACK_WORDS


def test_the_position_and_the_time_left_stay_in_the_files_own_time(player: Any) -> None:
    player._player.play_at(2.0)
    _heard(player, 120.0)
    panel = player._player
    assert panel.length_ms() == 200_000
    assert 120_000 <= panel.playhead_ms() <= 121_000  # two minutes in, whatever the speed
    assert 79_000 <= panel.length_ms() - panel.playhead_ms() <= 80_000


def test_normal_speed_from_another_is_one_more_speed_not_a_change_of_engine(player: Any) -> None:
    player._player.play_at(1.5)
    player._speed_normal()
    assert [fields["rate"] for fields in player.session.asked("speed")] == [1.5, 1.0]
    assert player.route.on_helper and player.mpv.loads == []


# -- what follows ----------------------------------------------------------------------


def test_what_follows_is_the_next_row_by_players_own_order(player: Any) -> None:
    one, two, three = (str(path) for path in player.files)
    assert player._plugin_next_track() == NextTrack(two, 0, 0)
    player._playlist_index = 2
    assert player._plugin_next_track() is None  # the end of the list, repeat off
    queue = player._play_queue()
    queue.repeat = "all"
    assert player._plugin_next_track() == NextTrack(one, 0, 0)
    queue.repeat = "one"
    assert player._plugin_next_track() == NextTrack(three, 0, 0)  # this track again
    queue.repeat = "off"
    player._playlist_index = 0
    queue.stop_after_current = True
    assert player._plugin_next_track() is None
    assert queue.stop_after_current  # asking changed nothing: the one-shot is still set
    queue.stop_after_current = False
    player._sleep_eot = True
    assert player._plugin_next_track() is None  # the sleep timer stops at this track's end
    player._sleep_eot = False
    player._stop_marker_row = 0
    assert player._plugin_next_track() is None
    player._stop_marker_row = -1
    Path(two).unlink()
    assert player._plugin_next_track() is None  # a missing file is said the usual way


def test_a_stream_or_a_place_in_this_file_is_not_cued(player: Any) -> None:
    player._playlist[1] = ("Radio", ("load", "https://example.org/live.mp3"))
    assert player._plugin_next_track() is None
    player._playlist[1] = ("Chapter 2", ("seek", 60_000))
    assert player._plugin_next_track() is None
    offset = str(player.files[2])
    player._playlist[1] = ("Heading", ("track", (offset, 45_000)))
    assert player._plugin_next_track() == NextTrack(offset, 45_000, 0)


def test_the_crossfade_setting_rides_with_what_follows(player: Any) -> None:
    two = str(player.files[1])
    _crossfade(player, 6)
    assert player._plugin_next_track() == NextTrack(two, 0, 6_000)
    player._player._muted = True
    assert player._plugin_next_track() == NextTrack(two, 0, 0)  # muted: joined, not mixed


# -- gapless ---------------------------------------------------------------------------


def test_near_the_end_the_helper_is_told_the_next_track(player: Any) -> None:
    _heard(player, 100.0)
    assert player.session.asked("cue") == []  # a hundred seconds to go: not yet
    _heard(player, 190.0)
    cue = player.session.asked("cue")
    assert len(cue) == 1
    assert (cue[0]["path"], cue[0]["start"], cue[0]["fade"]) == (str(player.files[1]), 0.0, 0.0)
    _heard(player, 190.25)
    assert len(player.session.asked("cue")) == 1  # once, not on every report


def test_at_a_fast_speed_the_helper_is_told_sooner(player: Any) -> None:
    player._player.play_at(5.0)
    _heard(player, 120.0)  # 80 s of the file left is 16 s of listening
    assert len(player.session.asked("cue")) == 1


def test_everything_moves_to_the_next_track_when_it_is_heard(player: Any) -> None:
    _heard(player, 190.0)
    assert player._playlist_index == 0 and player._now_playing.GetValue() == "One"
    assert [row.title for row in player._history_rows()] == ["One"]
    _helper_goes_on(player)
    assert player._playlist_index == 1
    assert player._now_playing.GetValue() == "Two"
    assert [row.title for row in player._history_rows()] == ["Two", "One"]
    assert any(line.startswith("Next: Two") for line in player.said)
    assert not any("End of" in line for line in player.said)  # nothing ended to the ear
    assert player._book_path == player.files[1]
    panel = player._player
    assert panel.has_media() and panel.is_playing()
    assert panel.length_ms() == 150_000 and panel.playhead_ms() < 1_000
    # The helper was already playing it: it was not opened a second time.
    assert [Path(str(f["path"])).stem for f in player.session.asked("open")] == ["One"]
    assert player.mpv.loads == []


def test_the_place_saved_for_the_track_that_ended_is_its_end(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media import positions

    kept: list[tuple[str, int, int]] = []

    def remember(self: Any, path: Path, ms: int, *, duration_ms: int = 0) -> None:
        kept.append((Path(path).stem, ms, duration_ms))

    monkeypatch.setattr(positions.PositionStore, "remember", remember)
    player._book_path = player.files[0]
    _heard(player, 190.0)
    _helper_goes_on(player)
    assert kept == [("One", 200_000, 200_000)]  # not a few ms into the next track


def test_the_end_of_the_list_still_ends_the_plain_way(player: Any) -> None:
    player._playlist_index = 2
    _heard(player, 199.0)
    assert player.session.asked("cue") == []
    player.route._event({"ev": "eof", "pos": 200.0})
    assert "End of playlist." in player.said
    assert player._playlist_index == 2


# -- crossfade -------------------------------------------------------------------------


def _levels(player: Any) -> list[float]:
    return [float(fields["gain"]) for fields in player.session.asked("volume")]  # type: ignore[arg-type]


def test_with_crossfade_on_the_helper_mixes_and_player_does_not_dip(player: Any) -> None:
    _crossfade(player, 4)
    _heard(player, 190.0)
    cue = player.session.asked("cue")[-1]
    assert cue["fade"] == 4.0 and player.route.crossfade_cued
    before = len(_levels(player))
    _heard(player, 197.0)  # inside the last four seconds
    for tick in range(5):
        player._crossfade_step(100.0 + tick / 10)
    assert len(_levels(player)) == before  # the engine's level was never lowered
    assert player._overlap is None  # and no second libmpv was started beside the helper
    assert player.said == []  # the tracks do overlap: there is nothing to explain


def test_the_new_track_is_not_faded_in_on_top_of_the_helpers_mix(player: Any) -> None:
    _crossfade(player, 4)
    _heard(player, 190.0)
    before = len(_levels(player))
    _helper_goes_on(player)
    assert player._playlist_index == 1 and player.route.carried_over
    for tick in range(5):
        player._crossfade_step(200.0 + tick / 10)
    # A load sets the listener's own level; nothing ever took it down to fade it in.
    assert all(gain == mpv_gain(100) for gain in _levels(player)[before:])
    assert not player._level_lowered and not player._fade_in_waiting


def test_a_skip_still_fades_in_when_the_listener_asked_for_that(player: Any) -> None:
    player._crossfade_config = (True, True, 4_000)  # crossfade when I skip, too
    player._play_row(2)  # a skip: the helper opens it the plain way
    assert not player.route.carried_over
    assert [Path(str(f["path"])).stem for f in player.session.asked("open")] == ["One", "Three"]
    assert _levels(player)[-1] == mpv_gain(0)  # starts silent, then Player fades it in
    assert player._level_lowered


def test_without_a_cue_the_old_dip_is_still_there(player: Any) -> None:
    """The check that the two tests above bite: no helper mix, so Player lowers the level."""
    _crossfade(player, 4)
    player._playlist[1] = ("Radio", ("load", "https://example.org/live.mp3"))
    _heard(player, 197.0)
    assert not player.route.crossfade_cued
    volume = ds.fade_out_level(player._player.volume(), remaining_ms=3_000, fade_ms=4_000)
    player._crossfade_step(100.0)
    assert player._level_lowered and _levels(player)[-1] < 0.9
    assert _levels(player)[-1] == pytest.approx(mpv_gain(volume), abs=0.05)
