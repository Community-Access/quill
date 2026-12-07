"""#3011: pressing Stop in Recordings must not be followed by the next recording."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.radio.playback_state import RadioPlayerState
from quill.ui.radio.recordings_manager_dialog import RecordingsManagerDialog


class _Controller:
    def __init__(self) -> None:
        self.state = SimpleNamespace(state=RadioPlayerState.PLAYING)

    def stop(self) -> None:
        self.state = SimpleNamespace(state=RadioPlayerState.STOPPED)


def _dialog() -> SimpleNamespace:
    played: list[int] = []
    dialog = SimpleNamespace(
        _controller=_Controller(),
        _queue_row=0,
        _announce=lambda message: None,
        _on_selection_changed=lambda: None,
        _playable_rows=lambda: [0, 1, 2],
        _play_row=played.append,
        played=played,
        _entries=[object(), object(), object()],
    )
    queue = SimpleNamespace(
        set_rows_if_changed=lambda rows: None, row_after_finishing=lambda finished: finished + 1
    )
    dialog._play_queue = lambda: queue
    return dialog


def test_stop_key_clears_the_queue_position() -> None:
    dialog = _dialog()
    RecordingsManagerDialog._winamp_stop(dialog, "Stopped")
    RecordingsManagerDialog._advance_queue_if_finished(dialog)
    assert dialog.played == []


def test_a_recording_that_ends_on_its_own_still_advances() -> None:
    dialog = _dialog()
    dialog._controller.stop()  # the engine reached the end: STOPPED, queue row kept
    RecordingsManagerDialog._advance_queue_if_finished(dialog)
    assert dialog.played == [1]


def test_a_stop_from_elsewhere_is_not_followed_by_the_next_recording() -> None:
    """Stop from the main window or a media key never touches the list's own
    handlers; the controller's play token is what says it was deliberate (#3811)."""
    dialog = _dialog()
    dialog._queue_token = 4
    dialog._controller.play_token = 5  # a Stop (or a new play) elsewhere moved it on
    dialog._controller.stop()
    RecordingsManagerDialog._advance_queue_if_finished(dialog)
    assert dialog.played == []


def test_an_unmoved_token_still_advances() -> None:
    dialog = _dialog()
    dialog._queue_token = 4
    dialog._controller.play_token = 4
    dialog._controller.stop()
    RecordingsManagerDialog._advance_queue_if_finished(dialog)
    assert dialog.played == [1]
