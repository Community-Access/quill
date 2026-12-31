"""The multi-level undo stack for the raw edit box. No window needed."""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from surfaces.undo import UndoStack, difference  # noqa: E402


def _type(stack: UndoStack, text: str, typed: str) -> str:
    for letter in typed:
        after = text + letter
        stack.record(text, after, len(text), len(after))
        text = after
    return text


def test_difference_finds_the_smallest_replacement() -> None:
    assert difference("hello world", "hello brave world") == (6, "", "brave ")
    assert difference("abc", "abc") == (3, "", "")
    assert difference("aaa", "aa") == (2, "a", "")
    assert difference("", "x") == (0, "", "x")
    assert difference("one two", "one 2") == (4, "two", "2")


def test_nothing_changed_records_nothing() -> None:
    stack = UndoStack()
    assert stack.record("same", "same", 0, 0) is False
    assert not stack.can_undo()
    assert stack.undo("same") is None and stack.redo("same") is None


def test_a_typed_word_is_one_step() -> None:
    stack = UndoStack()
    text = _type(stack, "", "hello")
    assert stack.depth() == 1
    assert stack.undo(text) == ("", 0)


def test_a_space_starts_a_new_step() -> None:
    stack = UndoStack()
    text = _type(stack, "", "one two")
    assert stack.depth() == 3  # "one", the space, "two"
    text, caret = stack.undo(text)
    assert (text, caret) == ("one ", 4)
    text, caret = stack.undo(text)
    assert (text, caret) == ("one", 3)


def test_moving_the_caret_ends_the_run() -> None:
    stack = UndoStack()
    text = _type(stack, "", "ab")
    stack.close_step()
    text = _type(stack, text, "cd")
    assert stack.depth() == 2
    assert stack.undo(text) == ("ab", 2)


def test_typing_somewhere_else_is_its_own_step() -> None:
    stack = UndoStack()
    text = _type(stack, "", "ab")
    stack.record(text, "Xab", 0, 1)
    assert stack.depth() == 2
    assert stack.undo("Xab") == ("ab", 0)


def test_undo_then_redo_restores_text_and_caret() -> None:
    stack = UndoStack()
    stack.record("hello world", "hello", 11, 5)
    text, caret = stack.undo("hello")
    assert (text, caret) == ("hello world", 11)
    assert stack.can_redo()
    assert stack.redo(text) == ("hello", 5)


def test_a_new_change_clears_redo() -> None:
    stack = UndoStack()
    stack.record("a", "ab", 1, 2)
    stack.undo("ab")
    stack.record("a", "ac", 1, 2)
    assert not stack.can_redo()


def test_replacing_a_selection_undoes_in_one_step() -> None:
    stack = UndoStack()
    stack.record("one two three", "one 2 three", 7, 5)
    assert stack.undo("one 2 three") == ("one two three", 7)


def test_line_breaks_are_not_joined_to_typing() -> None:
    stack = UndoStack()
    text = _type(stack, "", "ab\ncd")
    assert stack.depth() == 3
    assert stack.undo(text)[0] == "ab\n"


def test_the_limit_drops_the_oldest_steps() -> None:
    stack = UndoStack(limit=3)
    text = ""
    for number in range(6):
        after = text + f"{number} "
        stack.record(text, after, len(text), len(after))
        stack.close_step()
        text = after
    assert stack.depth() == 3


def test_many_random_edits_undo_back_to_the_start_and_redo_to_the_end() -> None:
    rng = random.Random(42)
    stack = UndoStack()
    start = "The quick brown fox.\nSecond line.\n"
    text = start
    history = [text]
    for _ in range(300):
        position = rng.randrange(0, len(text) + 1)
        if rng.random() < 0.6 or not text:
            after = text[:position] + rng.choice("abc \n") + text[position:]
        else:
            end = min(len(text), position + rng.randrange(1, 4))
            after = text[:position] + text[end:]
        if stack.record(text, after, position, position):
            history.append(after)
        if rng.random() < 0.3:
            stack.close_step()
        text = after
    final = text
    while (step := stack.undo(text)) is not None:
        text = step[0]
        assert text in history
    assert text == start
    while (step := stack.redo(text)) is not None:
        text = step[0]
    assert text == final
