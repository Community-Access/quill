"""IW-PRE-3: the typing buffer forgets on a pause and asks about passwords per word.

These are the privacy contract, not implementation detail: if any of them
change, the user guide and PRD are wrong.
"""

from __future__ import annotations

from quill.core.expansion.ring_buffer import PAUSE_CLEAR_SECONDS, RingBuffer, ends_word


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def test_the_buffer_forgets_after_a_pause() -> None:
    clock = _Clock()
    buffer = RingBuffer(clock=clock)
    for char in "hunter2":
        buffer.push(char)
    clock.now += PAUSE_CLEAR_SECONDS + 0.1
    assert buffer.text() == ""
    assert len(buffer) == 0


def test_typing_within_the_pause_keeps_the_word() -> None:
    clock = _Clock()
    buffer = RingBuffer(clock=clock, pause_seconds=5)
    for char in "btw":
        buffer.push(char)
        clock.now += 4.0
    assert buffer.text() == "btw"


def test_a_new_word_after_a_pause_starts_fresh() -> None:
    clock = _Clock()
    buffer = RingBuffer(clock=clock, pause_seconds=5)
    for char in "secret":
        buffer.push(char)
    clock.now += 6
    for char in "btw ":
        buffer.push(char)
    assert buffer.text() == "btw "


def test_backspace_after_a_pause_has_nothing_to_forget() -> None:
    clock = _Clock()
    buffer = RingBuffer(clock=clock, pause_seconds=5)
    for char in "abc":
        buffer.push(char)
    clock.now += 6
    buffer.backspace()
    assert buffer.text() == ""


def test_the_pause_is_a_documented_few_seconds() -> None:
    assert 2 <= PAUSE_CLEAR_SECONDS <= 10


def test_the_probe_is_asked_at_every_word_end_not_only_on_a_match() -> None:
    asked: list[str] = []

    def probe() -> bool:
        asked.append("?")
        return False

    buffer = RingBuffer(sensitive_probe=probe)
    for char in "no match here ":
        buffer.push(char)
    # Three words ended (three spaces); letters never ask.
    assert len(asked) == 3
    assert buffer.text() == "no match here "


def test_a_password_box_is_forgotten_at_the_next_word_boundary() -> None:
    buffer = RingBuffer(sensitive_probe=lambda: True)
    for char in "correcthorse":
        buffer.push(char)
    assert buffer.text() == "correcthorse"  # held only until the word ends
    buffer.push(" ")
    assert buffer.text() == ""


def test_a_probe_that_raises_has_no_opinion() -> None:
    def broken() -> bool:
        raise OSError("no automation")

    buffer = RingBuffer(sensitive_probe=broken)
    for char in "btw ":
        buffer.push(char)
    assert buffer.text() == "btw "


def test_ends_word_treats_any_non_alphanumeric_as_a_boundary() -> None:
    assert ends_word(" ") and ends_word(".") and ends_word("@")
    assert not ends_word("a") and not ends_word("7") and not ends_word("")
