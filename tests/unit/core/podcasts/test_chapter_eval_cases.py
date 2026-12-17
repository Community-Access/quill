"""The chapter-eval corpus format and loader, and the experimental finders."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.podcasts import chapter_finders_experimental as finders
from quill.core.podcasts.chapter_eval import Mark
from quill.core.podcasts.chapter_eval_cases import (
    CASE_FORMAT,
    EvalCase,
    case_from_dict,
    case_to_dict,
    load_corpus,
    save_case,
)
from quill.core.podcasts.chapter_inference import TimedCue, segment_transcript
from quill.core.podcasts.transcripts import TranscriptCue

FIXTURES = Path(__file__).parent / "fixtures" / "chapter_eval"


def _case(**over: object) -> dict[str, object]:
    data: dict[str, object] = {
        "format": CASE_FORMAT,
        "episode_id": "ep1",
        "show_title": "Show",
        "episode_title": "Episode",
        "duration_ms": 600_000,
        "chapters": [{"start_ms": 0, "title": "Intro"}, {"start_ms": 300_000, "title": "Next"}],
        "cues": [{"start_ms": 0, "end_ms": 4_000, "text": "hello there", "speaker": "Host"}],
    }
    data.update(over)
    return data


# -- format ----------------------------------------------------------------------


def test_round_trip_through_dict(tmp_path: Path) -> None:
    case = case_from_dict(_case())
    path = tmp_path / "show" / "ep.json"
    save_case(case, path)
    again = load_case_file(path)
    assert again == case
    assert again.cues[0].speaker == "Host"
    assert again.source_file == path


def load_case_file(path: Path) -> EvalCase:
    from quill.core.podcasts.chapter_eval_cases import load_case

    return load_case(path)


def test_audio_path_is_stored_relative_to_the_case(tmp_path: Path) -> None:
    case = case_from_dict(_case())
    audio = tmp_path / "show" / "ep.mp3"
    with_audio = EvalCase(
        episode_id=case.episode_id,
        show_title=case.show_title,
        duration_ms=case.duration_ms,
        chapters=case.chapters,
        cues=case.cues,
        audio_path=audio,
    )
    assert case_to_dict(with_audio, base_dir=tmp_path / "show")["audio_path"] == "ep.mp3"
    path = tmp_path / "show" / "ep.json"
    save_case(with_audio, path)
    assert load_case_file(path).audio_path == audio


def test_untidy_input_is_cleaned_not_trusted() -> None:
    case = case_from_dict(
        _case(
            duration_ms=0,
            chapters=[
                {"start_ms": 300_000, "title": " B "},
                {"start_ms": -5, "title": "negative"},
                "junk",
                {"start_ms": 0, "title": "A"},
            ],
            cues=[
                {"start_ms": 9_000, "end_ms": 2_000, "text": "end before start"},
                {"start_ms": 1_000, "end_ms": 3_000, "text": "   "},
                {"start_ms": True, "text": "a boolean is not a time"},
                {"start_ms": 0, "end_ms": 1_500.0, "text": "first"},
            ],
        )
    )
    assert [m.title for m in case.chapters] == ["A", "B"]
    assert [c.text for c in case.cues] == ["first", "end before start"]
    assert case.cues[1].end_ms == 9_000  # an end before the start is clamped
    assert case.duration_ms == 300_000  # recovered from the content


@pytest.mark.parametrize(
    "bad",
    [[], {"format": "something-else/9", "chapters": [], "cues": []}, {"chapters": "x", "cues": []}],
)
def test_unusable_case_raises_value_error(bad: object) -> None:
    with pytest.raises(ValueError):
        case_from_dict(bad)


def test_load_corpus_skips_bad_files_with_reasons(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "good.json").write_text(json.dumps(_case()), encoding="utf-8")
    (tmp_path / "a" / "broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "a" / "nocues.json").write_text(json.dumps(_case(cues=[])), encoding="utf-8")
    (tmp_path / "_manifest.json").write_text("{}", encoding="utf-8")
    corpus = load_corpus(tmp_path)
    assert [c.episode_id for c in corpus.cases] == ["ep1"]
    reasons = {p.name: why for p, why in corpus.skipped}
    assert set(reasons) == {"broken.json", "nocues.json"}
    assert reasons["nocues.json"] == "no transcript cues"


def test_load_corpus_applies_the_chapter_floor(tmp_path: Path) -> None:
    (tmp_path / "c.json").write_text(json.dumps(_case()), encoding="utf-8")
    corpus = load_corpus(tmp_path, min_chapters=3)
    assert corpus.cases == ()
    assert "fewer than 3" in corpus.skipped[0][1]


def test_missing_corpus_is_empty_not_an_error(tmp_path: Path) -> None:
    assert load_corpus(tmp_path / "absent").cases == ()


def test_the_synthetic_fixture_corpus_loads() -> None:
    corpus = load_corpus(FIXTURES, min_chapters=3)
    assert len(corpus.cases) == 3
    assert not corpus.skipped
    assert {c.show_title for c in corpus.cases} == {"Garden Hour", "Tech Table", "Weekly Roundup"}


# -- finders ---------------------------------------------------------------------


def _blind(case: EvalCase) -> EvalCase:
    """The case with its answer removed."""
    return EvalCase(
        episode_id=case.episode_id,
        show_title=case.show_title,
        duration_ms=case.duration_ms,
        chapters=(),
        cues=case.cues,
    )


@pytest.mark.parametrize("name", [n for n in finders.FINDERS if n != "even"])
def test_finders_never_read_the_answer(name: str) -> None:
    # ``even`` is the documented exception: it reads the chapter *count*.
    for case in load_corpus(FIXTURES).cases:
        assert finders.FINDERS[name](case) == finders.FINDERS[name](_blind(case))


def test_the_pause_variant_is_the_shipped_finder() -> None:
    # #4464 promoted ``pause`` into tier 3, so the two must never drift apart.
    for case in load_corpus(FIXTURES).cases:
        shipped = segment_transcript(
            [TimedCue(c.start_ms, c.text, c.end_ms) for c in case.cues],
            total_ms=case.duration_ms,
        )
        pause = finders.FINDERS["pause"](case) or []
        assert [(m.start_ms, m.title) for m in pause] == [(c.start_ms, c.title) for c in shipped]
        assert finders.FINDERS["transcript"](case) == pause


def test_with_no_clues_and_earliest_wins_the_old_finder_is_kept() -> None:
    for case in load_corpus(FIXTURES).cases:
        rows = list(case.cues)
        old = finders.FINDERS["transcript-old"](case)
        plain = finders.segment_with_clues(rows, [0.0] * len(rows), total_ms=case.duration_ms)
        assert old == plain
        assert old


def test_pause_clues_fire_at_a_gap_of_two_seconds() -> None:
    cues = [
        TranscriptCue(0, 4_000, "one"),
        TranscriptCue(5_000, 9_000, "two"),
        TranscriptCue(11_000, 12_000, "three"),
        TranscriptCue(12_500, 13_000, "  "),
    ]
    assert finders.pause_clues(cues) == [0.0, 0.0, 1.0]


def test_signpost_clues_fire_where_the_phrase_starts() -> None:
    cues = [
        TranscriptCue(0, 1_000, "we talked about bees"),
        TranscriptCue(1_000, 2_000, "okay so moving"),
        TranscriptCue(2_000, 3_000, "on to compost"),
        TranscriptCue(30_000, 31_000, "Welcome back everybody"),
        TranscriptCue(40_000, 41_000, "removing onions"),
    ]
    assert finders.signpost_clues(cues) == [0.0, 1.0, 0.0, 1.0, 0.0]


def test_snap_moves_a_boundary_to_the_nearest_clue_within_reach() -> None:
    cues = [TranscriptCue(t, t + 1_000, "x") for t in (0, 100_000, 130_000, 400_000)]
    clues = [0.0, 1.0, 1.0, 1.0]
    marks = [Mark(0, "open"), Mark(120_000, "a"), Mark(300_000, "b")]
    snapped = finders.snap_to_clues(marks, cues, clues, snap_ms=45_000)
    assert [m.start_ms for m in snapped] == [0, 130_000, 300_000]


def test_snapping_two_boundaries_onto_one_clue_keeps_one() -> None:
    cues = [TranscriptCue(t, t + 1_000, "x") for t in (0, 100_000)]
    marks = [Mark(0), Mark(90_000), Mark(110_000)]
    snapped = finders.snap_to_clues(marks, cues, [0.0, 1.0])
    assert [m.start_ms for m in snapped] == [0, 100_000]


def test_a_signpost_pulls_a_boundary_onto_itself() -> None:
    # Two topics with a soft hand-over: the baseline cuts somewhere in the
    # valley; a signpost at 600 s should land the cut exactly there.
    bees = "bees hive honey queen pollen nectar swarm colony".split()
    soil = "soil clay loam drainage lime humus texture tilth".split()
    cues: list[TranscriptCue] = []
    for i in range(240):
        t = i * 5_000
        words = bees if t < 600_000 else soil
        if 560_000 <= t < 640_000:  # the hand-over mixes both
            words = bees[:4] + soil[:4]
        text = " ".join(words[(i + k) % len(words)] for k in range(5))
        if t == 600_000:
            text = "moving on " + text
        cues.append(TranscriptCue(t, t + 4_800, text))
    case = EvalCase("e", "s", 1_200_000, (Mark(0), Mark(600_000)), tuple(cues))
    found = finders.FINDERS["signposts"](case) or []
    assert 600_000 in [m.start_ms for m in found]


def test_silence_finder_declines_without_audio() -> None:
    case = load_corpus(FIXTURES).cases[0]
    assert case.audio_path is None
    assert finders.FINDERS["silence"](case) is None


def test_even_slices_by_the_published_count() -> None:
    case = EvalCase("e", "s", 1_000_000, (Mark(0), Mark(1), Mark(2), Mark(3)), ())
    assert [m.start_ms for m in finders.FINDERS["even"](case) or []] == [
        0,
        250_000,
        500_000,
        750_000,
    ]
