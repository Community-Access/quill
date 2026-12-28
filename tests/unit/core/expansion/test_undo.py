"""Unit tests for taking back a system-wide expansion."""

from __future__ import annotations

from quill.core.expansion import undo
from quill.core.expansion.undo import UndoTracker


def _armed(tracker: UndoTracker, *, hwnd: int = 7, focus: int = 0) -> bool:
    return tracker.record(
        abbreviation="btw",
        expanded_text="by the way",
        trailing_space=False,
        window_handle=hwnd,
        focus_handle=focus,
    )


def test_nothing_to_undo_before_an_expansion() -> None:
    tracker = UndoTracker()
    assert tracker.armed is False
    assert tracker.take_undo(window_handle=7) is None


def test_backspace_right_after_an_expansion_puts_the_abbreviation_back() -> None:
    tracker = UndoTracker()
    assert _armed(tracker)
    plan = tracker.take_undo(window_handle=7)
    assert plan is not None
    assert plan.backspaces == len("by the way")
    assert plan.text == "btw"


def test_a_trailing_space_is_erased_too() -> None:
    tracker = UndoTracker()
    tracker.record(
        abbreviation="co",
        expanded_text="Company",
        trailing_space=True,
        window_handle=7,
    )
    plan = tracker.take_undo(window_handle=7)
    assert plan is not None
    assert plan.backspaces == len("Company") + 1


def test_there_is_no_time_limit() -> None:
    # Five seconds was too short for somebody who has the line read back first.
    assert not hasattr(undo, "UNDO_WINDOW_SECONDS")
    tracker = UndoTracker()
    _armed(tracker)
    # No clock anywhere: only the next keystroke decides.
    assert tracker.take_undo(window_handle=7) is not None


def test_undo_happens_only_once() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    assert tracker.take_undo(window_handle=7) is not None
    tracker.finish_undo()
    assert tracker.take_undo(window_handle=7) is None


def test_undo_never_fires_in_a_different_window() -> None:
    tracker = UndoTracker()
    _armed(tracker, hwnd=7)
    assert tracker.take_undo(window_handle=99) is None


def test_undo_never_fires_in_another_field_of_the_same_window() -> None:
    # Outlook: the Subject line and the message body are two controls in one window.
    tracker = UndoTracker()
    _armed(tracker, hwnd=7, focus=70)
    assert tracker.take_undo(window_handle=7, focus_handle=71) is None


def test_an_unknown_window_or_field_does_not_block_the_undo() -> None:
    # The platform layer can fail to read the foreground window; a missing
    # answer must not cost the user their undo.
    tracker = UndoTracker()
    _armed(tracker, hwnd=7, focus=70)
    assert tracker.take_undo(window_handle=0, focus_handle=0) is not None


def test_any_other_keystroke_disarms_it() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    tracker.interrupt()
    assert tracker.armed is False
    assert tracker.take_undo(window_handle=7) is None


def test_clear_is_still_an_interrupt() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    tracker.clear()
    assert tracker.take_undo(window_handle=7) is None


def test_a_later_expansion_replaces_the_earlier_one() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    tracker.expecting()
    tracker.record(
        abbreviation="sig",
        expanded_text="Regards",
        trailing_space=False,
        window_handle=7,
    )
    plan = tracker.take_undo(window_handle=7)
    assert plan is not None
    assert plan.text == "sig"


def test_a_new_expansion_cancels_the_old_undo_at_once() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    tracker.expecting()  # the next expansion was queued; it is not typed yet
    assert tracker.take_undo(window_handle=7) is None


def test_typing_while_the_expansion_is_typed_means_it_is_not_armed() -> None:
    tracker = UndoTracker()
    tracker.expecting()
    tracker.interrupt()  # the user kept typing before the expansion landed
    assert _armed(tracker) is False
    assert tracker.take_undo(window_handle=7) is None


def test_a_backspace_during_the_undo_is_held_and_never_a_second_undo() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    assert tracker.take_undo(window_handle=7) is not None
    assert tracker.in_flight
    # The trace: Backspace pressed again while the abbreviation was being typed back.
    assert tracker.hold_backspace() is True
    assert tracker.hold_backspace() is True
    assert tracker.take_undo(window_handle=7) is None
    assert tracker.finish_undo() == 2  # pressed after the undo, in order
    assert not tracker.in_flight
    assert tracker.armed is False  # nothing re-armed
    assert tracker.hold_backspace() is False  # now just a Backspace


def test_an_expansion_recorded_during_an_undo_cannot_be_taken_until_it_ends() -> None:
    tracker = UndoTracker()
    _armed(tracker)
    tracker.take_undo(window_handle=7)
    tracker.expecting()
    _armed(tracker)
    assert tracker.take_undo(window_handle=7) is None
