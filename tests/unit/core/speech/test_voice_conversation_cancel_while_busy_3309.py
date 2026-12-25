"""Cancel after a voice command was dispatched does not claim it was cancelled (#3309)."""

from __future__ import annotations

from quill.core.speech.conversation import (
    ALREADY_RUNNING_MESSAGE,
    CUE_READY,
    TIMER_FOLLOWUP,
    TIMER_REVIEW,
    TIMER_THINKING,
    ConversationController,
    State,
    Timing,
)


def _said(effects) -> list[str]:
    return [e.value for e in effects if e.kind == "announce"]


def _busy(**timing) -> ConversationController:
    controller = ConversationController(timing=Timing(**timing) if timing else Timing())
    controller.start()
    controller.on_transcript("file.save", "Running Save.")
    controller.on_review_timer()
    assert controller.state is State.BUSY
    return controller


def test_cancel_while_the_command_runs_says_it_is_too_late() -> None:
    controller = _busy()

    effects = controller.on_cancel()

    assert _said(effects) == [ALREADY_RUNNING_MESSAGE]
    assert "Cancelled." not in _said(effects)
    assert controller.state is State.BUSY


def test_cancel_while_busy_leaves_the_thinking_tick_and_the_microphone_alone() -> None:
    controller = _busy()

    effects = controller.on_cancel()

    assert [e.kind for e in effects] == ["announce"]
    # The tick is still due, and still re-arms itself.
    assert any(
        e.kind == "start_timer" and e.value == TIMER_THINKING
        for e in controller.on_thinking_timer()
    )


def test_the_follow_up_window_still_opens_when_the_command_finishes() -> None:
    controller = _busy()
    controller.on_cancel()

    effects = controller.on_action_done()

    assert CUE_READY in [e.value for e in effects if e.kind == "sound"]
    assert any(e.kind == "cancel_timer" and e.value == TIMER_THINKING for e in effects)
    assert any(e.kind == "start_timer" and e.value == TIMER_FOLLOWUP for e in effects)
    assert controller.state is State.ARMED


def test_cancel_during_the_review_beat_still_stops_the_command() -> None:
    controller = ConversationController()
    controller.start()
    controller.on_transcript("file.save", "Running Save.")
    assert controller.state is State.REVIEW

    effects = controller.on_cancel()

    assert _said(effects)[0] == "Cancelled."
    assert ALREADY_RUNNING_MESSAGE not in _said(effects)
    assert any(e.kind == "cancel_timer" and e.value == TIMER_REVIEW for e in effects)
    assert not any(e.kind == "dispatch" for e in effects)
    assert controller.state is State.ARMED
    # The review timer firing late dispatches nothing.
    assert controller.on_review_timer() == []
