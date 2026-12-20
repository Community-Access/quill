"""Holding Volume Up/Down on a favorite writes the favorites file once, not per key.

#4706 row 23: every volume step used to rewrite the favorites file on the UI
thread. The write is now coalesced; structural saves and Radio's close write a
pending one at once, so the value on disk is always the last one asked for.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.apps import radio_shutdown
from quill.core.radio import favorites as radio_favorites
from quill.ui.main_frame_radio import RadioMixin
from quill.ui.radio import favorite_volume_save


class _Favorites:
    def __init__(self) -> None:
        self.favorite = SimpleNamespace(volume_percent=50)

    def find(self, _key: str) -> Any:
        return self.favorite

    def set_volume(self, _key: str, volume: int) -> None:
        self.favorite.volume_percent = volume


@pytest.fixture
def host(wx_session_app, monkeypatch: pytest.MonkeyPatch) -> Any:
    import wx

    writes: list[int] = []
    monkeypatch.setattr(
        radio_favorites,
        "save_favorites",
        lambda _dir, favs: writes.append(favs.favorite.volume_percent),
    )
    frame = SimpleNamespace(
        _wx=wx,
        _radio_history_key="uuid-1",
        _radio_history=SimpleNamespace(volume_percent=-1),
        _radio_favorites=_Favorites(),
        _save_radio_history=lambda: None,
        writes=writes,
    )
    frame._persist_radio_favorites = lambda: RadioMixin._persist_radio_favorites(frame)
    frame._save_radio_favorites = lambda: RadioMixin._save_radio_favorites(frame)
    yield frame
    favorite_volume_save.cancel(frame)


def _press(frame: Any, volume: int) -> None:
    state = SimpleNamespace(
        station=SimpleNamespace(station_uuid="uuid-1", stream_url="s"),
        muted=False,
        volume_percent=volume,
    )
    RadioMixin._radio_track_history_and_volume(frame, state)  # type: ignore[arg-type]


def test_a_burst_of_volume_keys_writes_nothing_until_it_settles(host) -> None:
    for volume in range(51, 71):
        _press(host, volume)
    assert host.writes == []  # the UI thread did no disk work per keystroke
    assert favorite_volume_save.pending(host)
    favorite_volume_save.flush_quietly(host)  # what the quiet-period timer runs
    assert host.writes == [70]  # once, and with the last level asked for
    assert not favorite_volume_save.pending(host)
    favorite_volume_save.flush(host)
    assert host.writes == [70]  # nothing pending, nothing written


def test_one_timer_is_restarted_per_burst_and_it_runs_the_write(host) -> None:
    class _Timer:
        def __init__(self, ms: int, fn: Any, *args: Any) -> None:
            self.ms, self.fn, self.args, self.running, self.starts = ms, fn, args, True, 1

        def IsRunning(self) -> bool:  # noqa: N802 - wx's name
            return self.running

        def Start(self, ms: int) -> None:  # noqa: N802 - wx's name
            self.starts += 1

        def Stop(self) -> None:  # noqa: N802 - wx's name
            self.running = False

    made: list[_Timer] = []

    def call_later(ms: int, fn: Any, *args: Any) -> _Timer:
        made.append(_Timer(ms, fn, *args))
        return made[-1]

    host._wx = SimpleNamespace(CallLater=call_later)
    for volume in (61, 62, 63, 64):
        _press(host, volume)
    assert len(made) == 1 and made[0].starts == 4
    assert made[0].ms == favorite_volume_save.SAVE_DELAY_MS
    made[0].running = False
    made[0].fn(*made[0].args)  # the quiet period ends
    assert host.writes == [64]


def test_a_structural_save_carries_the_pending_volume(host) -> None:
    _press(host, 77)
    host._save_radio_favorites()
    assert host.writes == [77] and not favorite_volume_save.pending(host)


def test_radio_close_writes_a_pending_volume(host) -> None:
    _press(host, 33)
    radio_shutdown._flush_favorite_volume(host)
    assert host.writes == [33]


def test_a_failed_write_from_the_timer_is_logged_not_raised(host, monkeypatch) -> None:
    def refuse(*_a: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(radio_favorites, "save_favorites", refuse)
    _press(host, 40)
    favorite_volume_save.flush_quietly(host)
    assert not favorite_volume_save.pending(host)
