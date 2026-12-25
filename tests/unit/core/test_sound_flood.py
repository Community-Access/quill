"""The earcon flood policy (#2587): priority, gaps, bounded waiting, one per batch."""

from __future__ import annotations

from quill.core.ai import agent_cues as cues
from quill.core.sound_flood import CueGate


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def tick(self, seconds: float) -> None:
        self.now += seconds


def _gate(**kw: object) -> tuple[CueGate, _Clock]:
    clock = _Clock()
    return CueGate(cues.PRIORITY, clock, **kw), clock  # type: ignore[arg-type]


def test_an_event_is_not_repeated_within_a_second() -> None:
    gate, clock = _gate()

    assert gate.offer(cues.COMMAND_FAILED) == cues.COMMAND_FAILED
    clock.tick(0.5)
    assert gate.offer(cues.COMMAND_FAILED) is None
    assert gate.waiting == ()  # dropped, not kept for later
    clock.tick(0.6)
    assert gate.offer(cues.COMMAND_FAILED) == cues.COMMAND_FAILED


def test_a_second_cue_inside_the_gap_waits_and_then_plays() -> None:
    gate, clock = _gate()

    assert gate.offer(cues.TASK_STARTED) == cues.TASK_STARTED
    clock.tick(0.05)
    assert gate.offer(cues.PLAN_READY) is None
    assert gate.due() is None  # the gap has not passed
    assert gate.wait_seconds() is not None and 0.14 < gate.wait_seconds() < 0.16  # type: ignore[operator]
    clock.tick(0.2)
    assert gate.due() == cues.PLAN_READY
    assert gate.wait_seconds() is None


def test_nothing_plays_while_another_cue_is_playing() -> None:
    gate, clock = _gate()

    assert gate.offer(cues.TASK_DONE, playing=True) is None
    clock.tick(1.0)
    assert gate.due(playing=True) is None
    assert gate.due() == cues.TASK_DONE


def test_waiting_is_bounded_and_the_cue_that_needs_you_is_never_the_one_dropped() -> None:
    gate, clock = _gate()
    gate.offer(cues.TASK_STARTED)
    clock.tick(0.01)

    gate.offer(cues.PLAN_READY)
    gate.offer(cues.COMMAND_FAILED)
    gate.offer(cues.NEEDS_YOU)  # a third: the lowest-priority one waiting goes

    assert gate.waiting == (cues.COMMAND_FAILED, cues.NEEDS_YOU)
    clock.tick(0.2)
    assert gate.due() == cues.NEEDS_YOU  # priority first
    clock.tick(0.2)
    assert gate.due() == cues.COMMAND_FAILED
    assert gate.due() is None


def test_a_batch_plays_one_cue_the_highest_priority() -> None:
    gate, _clock = _gate()

    with gate.batch() as played:
        assert gate.offer(cues.TASK_DONE) is None
        assert gate.offer(cues.NEEDS_YOU) is None
        assert gate.offer(cues.PLAN_READY) is None

    assert played == [cues.NEEDS_YOU]
    assert gate.waiting == ()


def test_a_heavy_turn_cannot_pack_more_than_one_cue_into_each_gap() -> None:
    """Forty-eight commands in under five seconds, a failure every fourth one."""
    gate, clock = _gate()
    played: list[tuple[float, str]] = []

    def hear(event: str | None) -> None:
        if event:
            played.append((clock.now, event))

    hear(gate.offer(cues.TASK_STARTED))
    for index in range(48):
        clock.tick(0.1)
        hear(gate.due())
        hear(gate.offer(cues.COMMAND_FAILED if index % 4 == 0 else cues.PLAN_READY))
    for _ in range(3):  # what was waiting leaves, one a gap
        clock.tick(0.25)
        hear(gate.due())
    clock.tick(0.25)
    hear(gate.offer(cues.TASK_DONE))

    times = [when for when, _event in played]
    assert all(
        later - earlier >= 0.2 - 1e-9 for earlier, later in zip(times, times[1:], strict=False)
    )
    for name in {event for _when, event in played}:
        own = [when for when, event in played if event == name]
        assert all(
            later - earlier >= 1.0 - 1e-9 for earlier, later in zip(own, own[1:], strict=False)
        ), name
    assert len(played) <= 14  # about five seconds: never a cue for each of 48 commands
    assert played[-1][1] == cues.TASK_DONE


def test_reset_forgets_what_was_waiting() -> None:
    gate, clock = _gate()
    gate.offer(cues.TASK_STARTED)
    gate.offer(cues.PLAN_READY)

    gate.reset()
    clock.tick(1.0)

    assert gate.due() is None
