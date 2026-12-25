"""The clipboard collector's distinct-item policy, and what it says (#4714 row 9).

The documented rule is "each distinct copy once". What that has to mean, and
what the collector now does:

* The same text twice **in a row** is one copy. Windows ticks its clipboard
  counter for things that are not a new copy, so a second identical payload is
  not evidence of a second copy.
* The same text again **after something else** is a new copy, and is collected:
  the document is a record of what was copied, in order, not a set.
* Turning the collector on starts a new record. "Already the last thing
  collected" used to survive a stop, so the first copy of a new run was
  silently refused whenever it matched the last copy of the old one.
* A copy the document did not take is **not** remembered as collected and is
  said, where it used to be announced as "Collected clipboard text".
* A copy marked private by its owner is never collected, as in QUILL.

And the clip goes on the *end*: after an emoji the end of the text and the end
of the control are different numbers, and the clip used to land inside the
last thing collected.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.clipboard_collector import (
    COLLECTED,
    DEFAULT_DIVIDER,
    NOT_COLLECTED,
    append_collected,
    collected_addition,
)


@pytest.fixture
def copy(monkeypatch: pytest.MonkeyPatch):
    """``copy(window, text)``: put *text* on the clipboard and let one tick run."""
    from quill.ui import main_frame_clipboard_collector as quill_collector

    counter = [1]
    private = [False]
    monkeypatch.setattr(quill_collector, "_clipboard_change_counter", lambda: counter[0])
    monkeypatch.setattr(quill_collector, "_clipboard_is_private", lambda: private[0])

    def run(window: Any, text: str, *, is_private: bool = False) -> None:
        window._clipboard_text = lambda: text  # noqa: SLF001
        private[0] = is_private
        counter[0] += 1
        window._on_collector_tick()  # noqa: SLF001

    return run


def _collecting(window: Any) -> Any:
    window.app.settings.clipboard_collector_saves = False
    window._collector_timer = _Timer()  # noqa: SLF001 - no wx: ticks are driven by hand
    window.cmd_clipboard_collector()
    window.announcements.clear()
    return window


class _Timer:
    def Start(self, _ms: int) -> None:  # noqa: N802 - wx API shape
        pass

    def Stop(self) -> None:  # noqa: N802 - wx API shape
        pass


def test_the_same_text_twice_in_a_row_is_collected_once(lite_window: Any, copy: Any) -> None:
    win = _collecting(lite_window(""))
    copy(win, "alpha")
    copy(win, "alpha")
    assert win.control.GetValue() == "alpha"
    assert win.announcements == [COLLECTED]  # one outcome, said once


def test_the_same_text_after_something_else_is_a_new_copy(lite_window: Any, copy: Any) -> None:
    win = _collecting(lite_window(""))
    for clip in ("alpha", "beta", "alpha"):
        copy(win, clip)
    assert win.control.GetValue() == DEFAULT_DIVIDER.join(["alpha", "beta", "alpha"])
    assert win.announcements == [COLLECTED] * 3


def test_turning_it_on_again_starts_a_new_record(lite_window: Any, copy: Any) -> None:
    win = _collecting(lite_window(""))
    copy(win, "alpha")
    win.cmd_clipboard_collector()  # off
    win.cmd_clipboard_collector()  # on again
    win.announcements.clear()
    copy(win, "alpha")
    assert win.control.GetValue() == "alpha" + DEFAULT_DIVIDER + "alpha"
    assert win.announcements == [COLLECTED]


def test_a_copy_the_document_did_not_take_is_said_and_not_remembered(
    lite_window: Any, copy: Any
) -> None:
    win = _collecting(lite_window("notes"))
    real_write = win.control.WriteText
    win.control.WriteText = lambda _text: None  # the control refuses the edit
    copy(win, "alpha")
    assert win.control.GetValue() == "notes"
    assert win.announcements == [NOT_COLLECTED]
    assert win.modified is False

    # The same text copied again is tried again, because it was never collected.
    win.control.WriteText = real_write
    copy(win, "alpha")
    assert win.control.GetValue() == "notes" + DEFAULT_DIVIDER + "alpha"
    assert win.announcements[-1] == COLLECTED


def test_a_private_copy_is_never_collected(lite_window: Any, copy: Any) -> None:
    win = _collecting(lite_window("notes"))
    copy(win, "hunter2", is_private=True)
    assert win.control.GetValue() == "notes"
    assert win.announcements == []
    # ... and it is not remembered either: the next ordinary copy is collected.
    copy(win, "after")
    assert win.control.GetValue() == "notes" + DEFAULT_DIVIDER + "after"


def test_a_clip_goes_on_the_end_of_a_document_that_holds_emoji(
    lite_window_utf16: Any, copy: Any
) -> None:
    start = "party \U0001f389\U0001f389\U0001f389 notes"
    win = _collecting(lite_window_utf16(start))
    copy(win, "first \U0001f600")
    copy(win, "second")
    assert win.control.GetValue() == DEFAULT_DIVIDER.join([start, "first \U0001f600", "second"])
    assert win.control.caret_index() == len(win.control.GetValue())


def test_collecting_does_not_read_the_whole_document(lite_window: Any, copy: Any) -> None:
    win = _collecting(lite_window("x" * 1000))
    before = win.control.value_reads
    copy(win, "alpha")
    assert win.control.value_reads == before


def test_the_addition_is_the_same_text_append_collected_adds() -> None:
    for document in ("", "notes"):
        for clip in ("", "alpha"):
            added = collected_addition(not document, clip)
            assert document + added == append_collected(document, clip)
