"""The reader's Speakers List arithmetic and Where Am I's turn length (speaker_list.py)."""

from __future__ import annotations

import pytest

from quill.core.transcription import Paragraph, Speaker, TranscriptDocument, Turn
from quill.core.transcription import speaker_list as sl
from quill.core.transcription.document import Aside


def _turn(who: str, start: int, end: int, asides: tuple[Aside, ...] = ()) -> Turn:
    return Turn(who, start, end, (Paragraph(start, end, "words", asides=asides),))


def _doc(*turns: Turn, names: tuple[str, ...] = ("Mike", "Bryce", "Guest")) -> TranscriptDocument:
    return TranscriptDocument(speakers={n: Speaker(n, name=n) for n in names}, turns=turns)


DOC = _doc(
    _turn("Mike", 24_000, 84_000),  # 60 s
    _turn("Bryce", 84_000, 114_000),  # 30 s
    _turn("Mike", 114_000, 144_000),  # 30 s
)


@pytest.mark.parametrize(
    ("part", "whole", "said"),
    [
        (52, 100, "52 percent"),
        (1, 1000, "under 1 percent"),
        (999, 1000, "over 99 percent"),
        (10, 10, "100 percent"),
        (0, 10, "0 percent"),
        (5, 0, "0 percent"),
    ],
)
def test_share_never_says_a_0_or_100_that_is_not_true(part: int, whole: int, said: str) -> None:
    assert sl.share_words(part, whole) == said


def test_rows_in_the_order_first_heard_with_talk_time_and_share() -> None:
    rows = sl.speaker_rows(DOC)
    assert [r.name for r in rows] == ["Mike", "Bryce"]  # Guest never spoke
    assert (rows[0].turns, rows[0].speaking_ms, rows[0].share) == (2, 90_000, "75 percent")
    assert rows[0].text(True) == ("Mike, 2 minutes, 75 percent, 2 turns, first heard at 24 seconds")
    assert (
        rows[1].text(True)
        == "Bryce, 30 seconds, 25 percent, 1 turn, first heard at 1 minute 24 seconds"
    )
    assert rows[1].text(False) == "Bryce, 1 turn"


def test_talking_at_once_counts_for_both_and_asides_count() -> None:
    aside = Aside("Bryce", 30_000, 32_000, "mm-hmm")
    rows = sl.speaker_rows(_doc(_turn("Mike", 0, 60_000, (aside,))))
    by_name = {r.name: r for r in rows}
    assert by_name["Mike"].speaking_ms == 60_000 and by_name["Bryce"].speaking_ms == 2_000
    assert by_name["Bryce"].turns == 0 and by_name["Bryce"].first_ms == 30_000
    assert by_name["Bryce"].share == "3 percent"


def test_one_speaker_and_none() -> None:
    assert [r.name for r in sl.speaker_rows(_doc(_turn("Mike", 0, 5_000)))] == ["Mike"]
    assert sl.speaker_rows(_doc(_turn("Mike", 0, 5_000), names=())) == []


def test_next_turn_after_the_place_wrapping_to_the_first() -> None:
    assert sl.next_turn_of(DOC, "Mike", (0, 0)) == ((2, 0), False)
    assert sl.next_turn_of(DOC, "Mike", (2, 0)) == ((0, 0), True)
    assert sl.next_turn_of(DOC, "Bryce", None) == ((1, 0), False)
    assert sl.next_turn_of(DOC, "Guest", (0, 0)) is None


def test_turn_length_and_its_words() -> None:
    assert sl.turn_length(DOC, 0) == 60_000
    assert sl.turn_length(DOC, 9) == 0
    assert sl.minutes_and_seconds(130_000) == "2 minutes 10 seconds"
    assert sl.minutes_and_seconds(0) == "0 seconds"
