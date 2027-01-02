"""Marks and paste in order, append mode, speak and clear, clip slots and paste recent."""

from __future__ import annotations

from pathlib import Path

from quill.core.clipboard_history.append import AppendMode, cleared_sentence, speak_sentence
from quill.core.clipboard_history.config import DEFAULT_RECENT_KEYS
from quill.core.clipboard_history.model import EntryKind, HistoryEntry
from quill.core.clipboard_history.sequence import MarkList, SequentialPaste
from quill.core.clipboard_history.slots import (
    ClipSlots,
    empty_recent_sentence,
    recent_position,
    recent_sentence,
)
from quill.core.copy_tray import CopyTray

# -- marks --


def test_marks_keep_the_order_they_were_made_in() -> None:
    marks = MarkList()
    assert marks.mark("c") == "Marked, 1 marked"
    assert marks.mark("a") == "Marked, 2 marked"
    assert marks.mark("c") == "Already marked, 1 of 2"
    assert marks.ids() == ["c", "a"]
    assert marks.unmark("c") == "Unmarked, 1 marked"
    assert marks.unmark("zz") == "Not marked"
    assert marks.clear() == "Marks cleared"
    assert marks.clear() == "No marks to clear"


def test_marks_forget_deleted_entries() -> None:
    marks = MarkList()
    for entry_id in ("a", "b", "c"):
        marks.mark(entry_id)
    marks.forget(["b"])
    assert marks.ids() == ["a", "c"]
    assert marks.position("c") == 2 and marks.position("b") == 0


# -- paste in order --


def test_each_paste_puts_the_next_one_and_says_where_it_is() -> None:
    run = SequentialPaste()
    assert run.start(["one", "", "two", "three"]) == (
        "Paste in order: 3 entries. Each paste puts the next one."
    )
    steps = [run.next() for _ in range(3)]
    assert [s.text for s in steps if s] == ["one", "two", "three"]
    assert [s.sentence for s in steps if s] == ["1 of 3", "2 of 3", "3 of 3, the last one"]
    assert steps[-1] is not None and steps[-1].is_last
    assert run.next() is None
    assert run.active is False


def test_paste_in_order_can_stop_early_and_says_what_was_left() -> None:
    run = SequentialPaste()
    run.start(["a", "b", "c"])
    run.next()
    assert run.remaining == 2
    assert run.stop() == "Paste in order stopped, 2 not pasted"
    assert run.stop() == "Paste in order is not running"


def test_nothing_marked_says_how_to_mark() -> None:
    assert "Mark entries" in SequentialPaste().start([])
    assert SequentialPaste().start(["x"]) == "Paste in order: 1 entry. The next paste puts it."


def test_a_step_hides_its_text_in_repr() -> None:
    run = SequentialPaste()
    run.start(["private words"])
    step = run.next()
    assert step is not None and "private" not in repr(step)


# -- append mode --


def test_append_mode_joins_onto_what_the_clipboard_held() -> None:
    mode = AppendMode()
    assert mode.join("solo", "\n") == "solo"  # off: a copy replaces
    assert mode.turn_on("start", "\n") == (
        "Append mode on. Each copy is added to the clipboard after a new line."
    )
    assert mode.join("second", "\n") == "start\nsecond"
    assert mode.join("third", "\n") == "start\nsecond\nthird"
    mode.reset()
    assert mode.join("fresh", "\n") == "fresh"
    assert mode.turn_off().startswith("Append mode off")
    assert mode.on is False


def test_append_mode_says_its_separator() -> None:
    assert "after a comma and space" in AppendMode().turn_on("", ", ")
    assert "after your own separator" in AppendMode().turn_on("", " ~~ ")


def test_append_mode_starts_empty_when_the_clipboard_was_empty() -> None:
    mode = AppendMode()
    mode.turn_on("", " | ")
    assert mode.join("first", " | ") == "first"


# -- speak and clear --


def test_speak_says_kind_then_text_and_stops_at_the_limit() -> None:
    assert speak_sentence("hello") == "Clipboard, text, 1 line: hello"
    assert speak_sentence("https://example.com/x") == "Clipboard: https://example.com/x"
    assert speak_sentence("") == "The clipboard has no text."
    long = speak_sentence("y" * 2500, limit=2000)
    assert long.endswith("... and 500 more characters.")
    assert speak_sentence("", ("C:\\a.txt", "C:\\b.txt")).startswith("Clipboard: 2 files.")


def test_clearing_says_so_and_a_failure_is_always_said() -> None:
    assert cleared_sentence(True) == "Clipboard cleared."
    assert "Could not clear" in cleared_sentence(False)


# -- clip slots over the Copy Tray --


def test_slots_store_paste_and_speak_through_the_copy_tray(tmp_path: Path) -> None:
    tray = CopyTray(tmp_path)
    slots = ClipSlots(tray)
    assert slots.count == 12
    assert slots.store(3, "12 High Street") == "Stored in slot 3: 12 High Street"
    assert tray.paste_from(3) == "12 High Street"  # the same twelve QUILL sees
    tray.set_label(3, "Address")
    assert slots.paste(3).text == "12 High Street"
    assert slots.paste(3).sentence == "Slot 3, Address"
    assert slots.speak(3) == "Slot 3, Address: 12 High Street"
    assert slots.paste(4).sentence == "Slot 4 is empty."
    assert slots.speak(13).startswith("There is no slot 13")


def test_a_pinned_slot_is_protected(tmp_path: Path) -> None:
    tray = CopyTray(tmp_path)
    slots = ClipSlots(tray)
    slots.store(1, "keep")
    tray.pin_slot(1)
    assert "is pinned" in slots.store(1, "replace")
    assert tray.paste_from(1) == "keep"
    assert slots.store(2, "") == "The clipboard has no text to store."


# -- paste recent --


def test_recent_position_follows_the_configured_keys() -> None:
    assert recent_position("Alt+Shift+1", DEFAULT_RECENT_KEYS) == 1
    assert recent_position("shift+alt+8", DEFAULT_RECENT_KEYS) == 8
    assert recent_position("Alt+Shift+9", DEFAULT_RECENT_KEYS) == 0
    assert recent_position("Ctrl+Alt+1", DEFAULT_RECENT_KEYS) == 0
    custom = ("Ctrl+Alt+1",) + ("",) * 9
    assert recent_position("Ctrl+Alt+1", custom) == 1


def test_recent_sentences() -> None:
    entry = HistoryEntry("i", EntryKind.TEXT, "Meeting moved to Thursday at ten", 1, 1)
    assert recent_sentence(2, entry) == "2: Text, 1 line: Meeting moved to Thursday at ten"
    assert empty_recent_sentence(4, 2, enabled=True) == "Nothing at 4. The history holds 2 entries."
    assert empty_recent_sentence(1, 0, enabled=True) == "The clipboard history is empty."
    assert "history is off" in empty_recent_sentence(1, 0, enabled=False)
