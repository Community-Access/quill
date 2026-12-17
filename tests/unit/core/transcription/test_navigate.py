import pytest

from quill.core.transcription import Paragraph, Section, Speaker, TranscriptDocument, Turn
from quill.core.transcription import navigate as nav


def turn(who, ms, *texts):
    return Turn(
        who,
        ms,
        ms + len(texts) * 1000,
        tuple(Paragraph(ms + i * 1000, ms + (i + 1) * 1000, t) for i, t in enumerate(texts)),
    )


DOC = TranscriptDocument(
    speakers={x: Speaker(x, name=x) for x in ["Nia", "Jo", "Sam"]},
    sections=(Section("Opening", 0), Section("Pricing", 749999)),
    turns=(
        turn("Nia", 0, "Cost?", "More."),
        turn("Jo", 600000, "Low."),
        turn("Nia", 750000, "Cost again."),
        turn("Sam", 3750000, "Done."),
    ),
)


@pytest.mark.parametrize(
    ("move", "pos", "target"),
    [
        (nav.next_paragraph, (0, 0), (0, 1)),
        (nav.previous_paragraph, (1, 0), (0, 1)),
        (nav.previous_paragraph, (0, 0), None),
        (nav.next_paragraph, (3, 0), None),
        (nav.next_turn, (0, 1), (1, 0)),
        (nav.previous_turn, (1, 0), (0, 0)),
        (nav.next_speaker_change, (0, 0), (1, 0)),
        (nav.previous_speaker_change, (0, 1), None),
        (nav.next_turn_by_same_speaker, (0, 1), (2, 0)),
        (nav.previous_turn_by_same_speaker, (2, 0), (0, 0)),
        (nav.next_section, (0, 1), (2, 0)),
        (nav.previous_section, (3, 0), (2, 0)),
        (nav.previous_section, (2, 0), (0, 0)),
        (nav.previous_section, (1, 0), (0, 0)),
        (nav.previous_section, (0, 0), None),
        (nav.next_section, (2, 0), None),
    ],
)
def test_move(move, pos, target):
    assert move(DOC, pos) == target


def test_inverse_on_every_position():
    for i, t in enumerate(DOC.turns):
        for j in range(len(t.paragraphs)):
            after = nav.next_paragraph(DOC, (i, j))
            if after is not None:
                assert nav.previous_paragraph(DOC, after) == (i, j)
        for forward, back in [
            (nav.next_turn, nav.previous_turn),
            (nav.next_speaker_change, nav.previous_speaker_change),
            (nav.next_turn_by_same_speaker, nav.previous_turn_by_same_speaker),
        ]:
            dest = forward(DOC, (i, 0))
            if dest is not None:
                assert back(DOC, dest) == (i, 0)


def test_section_moves_invert_and_back_finds_the_heading_above():
    for target in nav.sections(DOC):
        dest = nav.next_section(DOC, target.position)
        if dest is not None:
            assert nav.previous_section(DOC, dest) == target.position
    # Partway through a section, going back lands on that section's own start.
    for i, t in enumerate(DOC.turns):
        for j in range(len(t.paragraphs)):
            above = [s.position for s in nav.sections(DOC) if s.position < (i, j)]
            assert nav.previous_section(DOC, (i, j)) == (above[-1] if above else None)


@pytest.mark.parametrize("bad", ["-1", "1:60", "1:61:20", "abc", "1:2", "", ":", "1:01:00:00"])
def test_bad_time(bad):
    with pytest.raises(nav.TranscriptTimeError):
        nav.go_to_time(DOC, bad)


def test_time_and_context():
    assert nav.sections(DOC) == [("Opening", 0, (0, 0)), ("Pricing", 749999, (2, 0))]
    assert nav.go_to_time(DOC, "10") == nav.go_to_time(DOC, "10:00") == (1, 0)
    assert nav.go_to_time(DOC, "1:02:30") == (3, 0)
    assert nav.position_for_time(DOC, 1200) == (0, 1)
    assert nav.position_for_time(TranscriptDocument(), 100) is None
    assert nav.where_am_i(DOC, (2, 0)) == (
        "Nia, section Pricing, 12 minutes 30 seconds, turn 3 of 4, 1 second long"
    )
    assert (
        nav.where_am_i(TranscriptDocument(turns=(turn("", 0, "Hello"),)), (0, 0))
        == "0 seconds, turn 1 of 1, 1 second long"
    )


def test_find_wraps():
    assert nav.find(DOC, "cost") == ((0, 0), 0, "Nia")
    assert nav.find_next(DOC, (2, 0), "COST") == nav.find(DOC, "cost")
    assert nav.find_previous(DOC, (0, 0), "cost") == ((2, 0), 750000, "Nia")
    assert nav.find(DOC, "nope") is None
    assert nav.filter_by_speaker(DOC, "Nia") == [(0, 0), (2, 0)]
