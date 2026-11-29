"""Chapter AI prompts, parsing and cache (Podcast PR 7); nothing is sent anywhere."""

from __future__ import annotations

from quill.core.podcasts import chapter_ai as ai
from quill.core.podcasts.chapter_list import ChapterRow
from quill.core.podcasts.transcripts import TranscriptCue

ROWS = [ChapterRow(0, "Intro", 0, 60_000, 3), ChapterRow(1, "", 60_000, 120_000, 3)]
CUES = [
    TranscriptCue(1_000, 2_000, "Welcome"),
    TranscriptCue(61_000, 62_000, "Dear host"),
    TranscriptCue(125_000, 126_000, "Later"),
]


def test_each_cue_belongs_to_the_chapter_it_starts_in_and_can_be_stamped() -> None:
    texts = ai.chapter_texts(ROWS, CUES, stamps=True)
    assert texts[0].text == "[0:01] Welcome" and texts[1].text == "[1:01] Dear host"


def test_summary_prompt_uses_title_first_headers_and_the_length() -> None:
    prompt = ai.summary_prompt("Pod", "Ep", ai.chapter_texts(ROWS, CUES), length="medium")
    assert "Intro, 0:00" in prompt and "Untitled, 1:00" in prompt
    assert "three or four sentences" in prompt


def test_question_prompt_limits_the_answer_to_the_transcript() -> None:
    prompt = ai.question_prompt("Who wrote?", ai.chapter_texts(ROWS, CUES, stamps=True)[1])
    assert "only the transcript" in prompt and "[1:01] Dear host" in prompt


def test_times_in_answer_become_milliseconds_without_repeats() -> None:
    assert ai.times_in_answer("At [1:01] and [1:02:03], again [1:01].") == [61_000, 3_723_000]


def test_title_suggestions_drop_anything_malformed_and_find_untitled_chapters() -> None:
    assert [r.index for r in ai.untitled_rows(ROWS)] == [1]
    texts = ai.chapter_texts(ai.untitled_rows(ROWS), CUES)
    answer = (
        'Here: {"titles": [{"chapter": 1, "title": " Listener  mail "},'
        ' {"chapter": 9, "title": "x"}, {"chapter": "z", "title": "y"}]}'
    )
    found = ai.parse_suggestions(answer, texts)
    assert [(s.index, s.new) for s in found] == [(1, "Listener mail")]
    assert ai.parse_suggestions("no json", texts) == []


def test_results_are_cached_per_episode_and_question(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    key = ai.summary_key("ask", ROWS[:1], "why?")
    assert ai.load_cached("s", "g", key) == ""
    ai.save_cached("s", "g", key, "Because.")
    assert ai.load_cached("s", "g", key) == "Because."
    assert ai.load_cached("s", "g", ai.summary_key("ask", ROWS[:1], "how?")) == ""
