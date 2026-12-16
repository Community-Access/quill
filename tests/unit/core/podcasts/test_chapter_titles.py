"""Chapter titles without AI (#4465): the listening rules, and each idea."""

from __future__ import annotations

import pytest

from quill.core.podcasts import chapter_titles_experimental as titles
from quill.core.podcasts.chapter_segment import TimedCue
from quill.core.podcasts.chapter_titles_experimental import (
    MAX_TITLE_WORDS,
    MIN_TITLE_WORDS,
    sections_of,
    tidy_title,
)

# -- the listening rules -------------------------------------------------------


def test_a_title_is_cut_to_six_words_at_a_word_boundary() -> None:
    title = tidy_title("Quantization trades precision for memory on small machines today")
    assert title == "Quantization trades precision for memory"
    # Six words would end on "on"; weak endings are trimmed, never a part word.
    assert title is not None and len(title.split()) <= MAX_TITLE_WORDS


def test_a_title_is_in_sentence_case() -> None:
    # Common words are lower-cased. Other words keep the transcript's own
    # capitals, because a name cannot be told from an ordinary word otherwise.
    assert tidy_title("the Microphones For NASA") == "The Microphones for NASA"
    assert tidy_title("what i learned about Linux") == "What I learned about Linux"


def test_filler_is_dropped() -> None:
    assert tidy_title("So um, you know, the new release") == "The new release"
    assert tidy_title("Okay yeah well compost heaps uh matter") == "Compost heaps matter"


@pytest.mark.parametrize("ending", ["and", "the", "of", "to", "a"])
def test_a_title_never_ends_on_a_weak_word(ending: str) -> None:
    title = tidy_title(f"Microphones and headphones {ending}")
    assert title == "Microphones and headphones"


def test_too_few_words_is_no_title() -> None:
    assert tidy_title("Um, so.") is None
    assert tidy_title("Bitcoin") is None
    assert MIN_TITLE_WORDS == 2


def test_no_word_is_ever_cut() -> None:
    text = "Thermodynamics underpins refrigeration engineering curricula worldwide nowadays"
    title = tidy_title(text)
    assert title is not None
    assert all(word in text.split() for word in title.split())


def test_a_question_keeps_its_mark() -> None:
    assert tidy_title("Will a model fit your machine?", keep_question=True) == (
        "Will a model fit your machine?"
    )


# -- the ideas -----------------------------------------------------------------


def _episode() -> list[titles.Section]:
    bees = [
        TimedCue(0, "So, welcome to the show. Today we talk about Honey Bees."),
        TimedCue(10_000, "The Honey Bees need a hive. The hive keeps the colony warm."),
        TimedCue(20_000, "The colony and the hive and the queen."),
    ]
    soil = [
        TimedCue(300_000, "Now what makes good soil?"),
        TimedCue(310_000, "Clay soil drains badly. Loam soil drains well. Ask Monty Don."),
        TimedCue(320_000, "Then Monty Don says loam soil and drainage matter most."),
    ]
    return sections_of(bees + soil, [0, 300_000])


def test_sections_split_at_the_starts() -> None:
    first, second = _episode()
    assert [c.start_ms for c in first.rows] == [0, 10_000, 20_000]
    assert second.start_ms == 300_000
    assert len(second.episode) == 2


@pytest.mark.parametrize("name", sorted(titles.TITLERS))
def test_every_idea_obeys_the_rules(name: str) -> None:
    for section in _episode():
        title = titles.TITLERS[name](section)
        assert title is not None
        words = title.rstrip("?").split()
        assert MIN_TITLE_WORDS <= len(words) <= MAX_TITLE_WORDS
        assert title[0].isupper()
        assert words[-1].lower() not in {"and", "the", "of", "a", "to"}
        assert words[0].lower() not in titles.FILLER


def test_opening_skips_filler() -> None:
    assert titles.opening_title(_episode()[0]) == "Welcome to the show"


def test_tfidf_names_what_is_distinctive() -> None:
    title = titles.tfidf_title(_episode()[1])
    assert title is not None
    assert "soil" in title.lower()


def test_question_takes_a_short_question_at_the_break() -> None:
    assert titles.question_title(_episode()[1]) == "What makes good soil?"


def test_entity_takes_a_name_said_twice() -> None:
    assert titles.entity_title(_episode()[1]) == "Monty Don"
    assert titles.entity_title(_episode()[0]) == "Honey Bees"


# -- the harness, on the committed fixtures --------------------------------------


@pytest.mark.parametrize("name", sorted(titles.TITLERS))
def test_a_title_variant_moves_only_the_titles(name: str) -> None:
    from pathlib import Path

    from quill.core.podcasts import chapter_finders_experimental as finders
    from quill.core.podcasts.chapter_eval_cases import load_corpus

    fixtures = Path(__file__).parent / "fixtures" / "chapter_eval"
    for case in load_corpus(fixtures).cases:
        shipped = finders.FINDERS["transcript"](case) or []
        titled = finders.FINDERS[f"title-{name}"](case) or []
        assert [m.start_ms for m in titled] == [m.start_ms for m in shipped]
        for mark in titled:
            words = mark.title.rstrip("?").split()
            assert MIN_TITLE_WORDS <= len(words) <= MAX_TITLE_WORDS, mark.title
