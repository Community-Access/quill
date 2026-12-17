"""Whole speaker turns (whole_turns.py, issue #4614): where a long turn is cut,
and how a piece's words are shared back over the voice detector's phrases."""

from __future__ import annotations

import pytest

from quill.core.windows_dictation.audio_file import RATE
from quill.core.windows_dictation.file_segments import Segment
from quill.core.windows_dictation.whole_turns import (
    PIECE_SECONDS,
    cut_point,
    heard_seconds,
    share_words,
)

np = pytest.importorskip("numpy")


def _phrase(start: float, seconds: float) -> Segment:
    return Segment(int(start * RATE), np.zeros(int(seconds * RATE), dtype=np.float32), 0)


def test_heard_seconds_counts_pauses_kept_short() -> None:
    phrases = [_phrase(0.0, 2.0), _phrase(2.1, 2.0), _phrase(9.0, 2.0)]
    assert heard_seconds(phrases) == pytest.approx(6.0 + 0.1 + 0.3)


def test_a_turn_that_fits_is_one_piece() -> None:
    phrases = [_phrase(0.0, 10.0), _phrase(10.5, 10.0)]
    assert cut_point(phrases) == 2


def test_a_long_turn_is_cut_at_the_widest_pause_in_the_second_half() -> None:
    # Five-second phrases; the widest pause (0.9 s) is after the fourth.
    starts = [0.0, 5.1, 10.2, 15.3, 21.2, 26.3, 31.4]
    phrases = [_phrase(start, 5.0) for start in starts]
    assert cut_point(phrases) == 4
    assert heard_seconds(phrases[:4]) <= PIECE_SECONDS


def test_a_wide_pause_too_early_does_not_make_a_tiny_piece() -> None:
    starts = [0.0, 7.0, 12.1, 17.2, 22.3, 27.4]  # a 2 s pause after the first
    phrases = [_phrase(start, 5.0) for start in starts]
    assert cut_point(phrases) >= 3


def test_one_phrase_longer_than_a_piece_goes_alone() -> None:
    assert cut_point([_phrase(0.0, 40.0), _phrase(40.5, 2.0)]) == 1


def test_words_are_shared_by_how_long_each_phrase_speaks() -> None:
    assert share_words("one two three four", [RATE, 3 * RATE]) == ["one", "two three four"]
    assert share_words("a b c", [1, 1, 1]) == ["a", "b", "c"]


def test_sharing_keeps_every_word_in_order() -> None:
    text = "the quick brown fox jumps over the lazy dog today"
    for lengths in ([5, 1, 9], [1, 1], [3], [0, 4, 0, 2]):
        shares = share_words(text, lengths, [False, True, False, True])
        assert len(shares) == len(lengths)
        assert " ".join(filter(None, shares)) == text


def test_no_words_gives_empty_shares() -> None:
    assert share_words("", [10, 10]) == ["", ""]
    assert share_words("words", []) == []


def test_a_paragraph_start_moves_the_cut_to_a_sentence_end() -> None:
    text = "First one here. Then the second goes on"
    assert share_words(text, [1, 1]) == ["First one here. Then", "the second goes on"]
    moved = share_words(text, [1, 1], [False, True])
    assert moved == ["First one here.", "Then the second goes on"]


def test_no_sentence_end_nearby_leaves_the_cut_alone() -> None:
    text = "a b c d e f g h i j k l m n o p q r s t"
    assert share_words(text, [1, 1], [False, True]) == share_words(text, [1, 1])
