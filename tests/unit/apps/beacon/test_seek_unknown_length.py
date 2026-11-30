"""#3204: Skip forward must not jump to 0:00 while the engine reports no length."""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps.beacon.player import PlayerFrame


class _Engine:
    def __init__(self, position: int, length: int) -> None:
        self._position = position
        self._length = length
        self.sought: list[int] = []

    def position_ms(self) -> int:
        return self._position

    def length_ms(self) -> int:
        return self._length

    def seek(self, ms: int) -> None:
        self.sought.append(ms)


def _frame(engine: _Engine, known_length: int = 0) -> SimpleNamespace:
    return SimpleNamespace(
        engine=engine,
        _length_ms=known_length,
        announcer=SimpleNamespace(say=lambda *a, **k: None),
    )


def test_forward_with_unknown_length_moves_forward() -> None:
    engine = _Engine(position=60_000, length=0)
    PlayerFrame._seek_delta(_frame(engine), 30_000)
    assert engine.sought == [90_000]


def test_the_timers_known_length_still_clamps() -> None:
    engine = _Engine(position=60_000, length=0)
    PlayerFrame._seek_delta(_frame(engine, known_length=70_000), 30_000)
    assert engine.sought == [70_000]


def test_back_past_the_start_stops_at_zero() -> None:
    engine = _Engine(position=5_000, length=100_000)
    PlayerFrame._seek_delta(_frame(engine), -30_000)
    assert engine.sought == [0]
