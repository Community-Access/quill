"""QUILL Player's verbosity table and the braille status line: pure rules."""

from __future__ import annotations

import pytest

from quill.core.announce.levels import LEVELS, normalize_level, rank
from quill.core.media import braille_status_line as bsl
from quill.core.media.deck_settings import SPOKEN_KINDS
from quill.core.media.player_verbosity import (
    SHAPED_KINDS,
    VERBOSITY_TABLE,
    PlayFacts,
    shape,
)

BOOK = PlayFacts(
    state="Paused",
    position_ms=12 * 60_000,
    length_ms=60 * 60_000,
    speed=2.0,
    chapter_index=2,
    chapter_count=14,
    chapter_title="The Return",
    title="Dracula",
    item_format="M4B",
)


def test_the_family_has_one_vocabulary_of_three_levels() -> None:
    assert LEVELS == ("minimal", "normal", "verbose")
    assert normalize_level("VERBOSE") == "verbose"
    assert normalize_level("chatty") == "normal"
    assert [rank(level) for level in LEVELS] == [0, 1, 2]


def test_beacon_reads_the_same_order() -> None:
    from quill.apps.beacon import announce

    assert announce._VERBOSITY_ORDER == {"minimal": 0, "normal": 1, "verbose": 2}


def test_every_kind_a_key_can_say_has_a_row_in_the_table() -> None:
    rows = {row.kind for row in VERBOSITY_TABLE}
    assert {kind.kind for kind in SPOKEN_KINDS} <= rows
    assert SHAPED_KINDS <= rows
    assert {"failure", "asked", "outcome"} <= rows


@pytest.mark.parametrize("kind", sorted({kind.kind for kind in SPOKEN_KINDS}))
def test_normal_is_exactly_what_the_player_said_before(kind: str) -> None:
    assert shape(kind, "normal", "Bravo, track 2 of 3", BOOK).speech == "Bravo, track 2 of 3"


def test_minimal_keeps_the_title_and_drops_the_count() -> None:
    assert shape("track", "minimal", "Bravo, track 2 of 3").speech == "Bravo"
    assert shape("track", "minimal", "Next: Bravo, track 2 of 3.").speech == "Next: Bravo."


def test_minimal_seek_says_the_position_only() -> None:
    assert shape("seek", "minimal", "12 minutes of 1 hour").speech == "12 minutes"
    assert shape("seek", "minimal", "48 minutes remaining").speech == "48 minutes left"
    assert shape("jump", "minimal", "Start, 0 seconds of 1 hour").speech == "Start, 0 seconds"


def test_minimal_speed_keeps_the_engine_limit() -> None:
    assert shape("speed", "minimal", "Speed 1.5.").speech == "Speed 1.5"
    limited = "Speed 5. The Windows playback engine plays up to 4 times; the mpv goes faster."
    assert shape("speed", "minimal", limited).speech == limited


def test_minimal_never_touches_what_is_not_shaped() -> None:
    for text in ("Nothing is playing.", "Volume 50", "Stopped"):
        assert shape("failure", "minimal", text).speech == text
        assert shape("volume", "minimal", text).speech == text
        assert shape("stop", "minimal", text).speech == text


def test_verbose_adds_what_only_the_player_knows() -> None:
    assert shape("pause", "verbose", "Paused", BOOK).speech == "Paused, 48 minutes left"
    assert shape("play", "verbose", "Playing", BOOK).speech == "Playing, at 12 minutes of 1 hour"
    assert (
        shape("seek", "verbose", "12 minutes of 1 hour", BOOK).speech
        == "12 minutes of 1 hour, chapter 3 of 14"
    )
    assert shape("track", "verbose", "Bravo, track 2 of 3", BOOK).speech == (
        "Bravo, track 2 of 3, M4B"
    )
    spoken = shape("speed", "verbose", "Speed 2.", BOOK)
    assert spoken.speech == "Speed 2. About 24 minutes left at this speed."
    assert spoken.extra == "About 24 minutes left at this speed."


def test_verbose_with_nothing_to_add_is_normal() -> None:
    assert shape("pause", "verbose", "Paused", PlayFacts()).speech == "Paused"
    assert shape("stop", "verbose", "Stopped", BOOK).speech == "Stopped"


# -- the braille status line ------------------------------------------------------


def test_the_line_leads_with_what_changed_and_ends_with_the_place() -> None:
    line = bsl.compose(BOOK, bsl.DEFAULT_FIELDS, bsl.SPEED)
    assert line == "2x Paused 0:12:00/1:00:00 Ch 3/14 The Return"
    assert bsl.compose(BOOK, bsl.DEFAULT_FIELDS) == "Paused 0:12:00/1:00:00 2x Ch 3/14 The Return"


def test_hours_only_when_the_item_is_an_hour_or_more() -> None:
    short = PlayFacts(
        state="Playing",
        position_ms=75_000,
        length_ms=240_000,
        speed=1.5,
        track_index=1,
        track_count=9,
        title="Bravo",
    )
    assert bsl.compose(short, bsl.DEFAULT_FIELDS) == "Playing 1:15/4:00 1.5x Trk 2/9 Bravo"


def test_the_changed_field_is_shown_even_when_its_box_is_clear() -> None:
    assert bsl.compose(BOOK, {bsl.PLACE}, bsl.STATE) == "Paused Ch 3/14 The Return"
    assert bsl.compose(BOOK, set()) == ""


def test_the_saved_fields_read_back() -> None:
    assert bsl.fields_from_text("") == bsl.DEFAULT_FIELDS
    assert bsl.fields_from_text("speed,place") == {bsl.SPEED, bsl.PLACE}
    assert bsl.fields_from_text("none") == frozenset()
    assert bsl.fields_to_text({bsl.PLACE, bsl.STATE}) == "state,place"


def test_the_throttle_never_writes_for_the_clock_ticking() -> None:
    throttle = bsl.StatusLineThrottle()
    sig = bsl.signature(BOOK)
    assert throttle.offer("a", sig, 0.0) == ""  # the first tick is not a change
    for second in range(1, 30):
        assert throttle.offer(f"clock {second}", sig, float(second)) == ""


def test_a_new_chapter_is_written_once_after_a_quiet_moment() -> None:
    throttle = bsl.StatusLineThrottle()
    throttle.offer("one", ("Playing", 1.0, 0, -1, "x"), 0.0)
    throttle.note_written(10.0)  # a key's result was just on the display
    assert throttle.offer("two", ("Playing", 1.0, 1, -1, "x"), 10.5) == ""
    assert throttle.offer("two later", ("Playing", 1.0, 1, -1, "x"), 11.0) == ""
    assert throttle.offer("two newest", ("Playing", 1.0, 1, -1, "x"), 12.5) == "two newest"
    assert throttle.offer("again", ("Playing", 1.0, 1, -1, "x"), 20.0) == ""


def test_a_key_press_and_an_error_hold_the_display() -> None:
    throttle = bsl.StatusLineThrottle()
    throttle.offer("one", ("Playing", 1.0, 0, -1, "x"), 0.0)
    throttle.note_key(100.0)
    assert throttle.offer("two", ("Playing", 1.0, 1, -1, "x"), 102.0) == ""
    assert throttle.offer("two", ("Playing", 1.0, 1, -1, "x"), 103.5) == "two"
    throttle.note_error(200.0)
    assert throttle.offer("three", ("Playing", 1.0, 2, -1, "x"), 205.0) == ""
    assert throttle.offer("three", ("Playing", 1.0, 2, -1, "x"), 209.0) == "three"


def test_a_burst_of_changes_lands_as_the_newest() -> None:
    throttle = bsl.StatusLineThrottle()
    throttle.offer("zero", ("Playing", 1.0, 0, -1, "x"), 0.0)
    assert throttle.offer("one", ("Playing", 1.0, 1, -1, "x"), 5.0) == "one"
    assert throttle.offer("two", ("Playing", 1.0, 2, -1, "x"), 5.5) == ""
    assert throttle.offer("three", ("Playing", 1.0, 3, -1, "x"), 6.0) == ""
    assert throttle.offer("three", ("Playing", 1.0, 3, -1, "x"), 7.6) == "three"
