"""The chapter-eval harness and corpus builder, offline (no network is touched)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.podcasts.chapter_eval_cases import load_corpus
from quill.core.podcasts.chapters import PodcastChapter
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.transcripts import TranscriptCue
from quill.tools import chapter_eval, chapter_eval_corpus

FIXTURES = Path(__file__).parents[1] / "core" / "podcasts" / "fixtures" / "chapter_eval"


def _run(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    parsed = list(args)
    code = chapter_eval.run(
        FIXTURES,
        tier=parsed[0] if parsed else "transcript",
        candidates=parsed[1:],
        out=out,
    )
    return code, out.getvalue()


def test_harness_scores_the_synthetic_corpus() -> None:
    code, text = _run("transcript")
    assert code == 0
    assert "Chapter finding, 3 episodes in the corpus." in text
    for show in ("Garden Hour", "Tech Table", "Weekly Roundup"):
        assert f"  {show}: 1 episodes" in text
    assert "Within 30 seconds: micro precision 100.0, recall 100.0, F1 100.0" in text
    assert "Pk 0.000, WindowDiff 0.000" in text


def test_report_is_plain_text_without_box_drawing() -> None:
    _, text = _run("transcript", "even")
    assert not any("─" <= ch <= "╿" for ch in text)
    assert "|" not in text


def test_candidates_print_beside_the_baseline_with_deltas() -> None:
    _, text = _run("transcript", "even")
    assert "even against transcript, 3 episodes both could run on:" in text
    assert "F1 within 30 s: transcript 100.0, even 40.0, change -60.0 points" in text


def test_a_finder_that_cannot_run_is_reported_not_scored() -> None:
    code, text = _run("silence")
    assert code == 0
    assert "3 episodes could not be run" in text


def test_json_output_carries_totals_and_cases() -> None:
    out = io.StringIO()
    chapter_eval.run(FIXTURES, candidates=["pause"], as_json=True, out=out)
    data = json.loads(out.getvalue())
    assert set(data) == {"transcript", "pause"}
    assert data["transcript"]["total"]["by_tolerance_s"]["30"]["micro_f1"] == 1.0
    assert len(data["transcript"]["cases"]) == 3


def test_unknown_finder_is_refused() -> None:
    out = io.StringIO()
    assert chapter_eval.run(FIXTURES, candidates=["nonsense"], out=out) == 2
    assert "Unknown finder: nonsense" in out.getvalue()


def test_empty_corpus_says_so(tmp_path: Path) -> None:
    out = io.StringIO()
    assert chapter_eval.run(tmp_path, out=out) == 1


def test_cli_list_names_every_finder(capsys: pytest.CaptureFixture[str]) -> None:
    assert chapter_eval.main(["list"]) == 0
    names = capsys.readouterr().out.split()
    assert names[0] == "transcript" and "pause" in names and "signposts" in names


# -- the builder, with Cast's fetchers replaced ----------------------------------


def _episode(n: int, **over: Any) -> PodcastEpisode:
    fields: dict[str, Any] = {
        "guid": f"g{n}",
        "title": f"Episode {n}",
        "audio_url": f"https://example.test/{n}.mp3",
        "duration_seconds": 1200,
        "chapters_url": f"https://example.test/{n}.json",
        "transcript_url": f"https://example.test/{n}.vtt",
        "transcript_type": "text/vtt",
    }
    fields.update(over)
    return PodcastEpisode(**fields)


def test_builder_keeps_episodes_with_both_tags_and_enough_chapters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    episodes = [
        _episode(1, chapters_url=""),  # no chapters tag
        _episode(2, transcript_type="text/html"),  # untimed transcript
        _episode(3),  # too few chapters
        _episode(4),
        _episode(5),
    ]
    monkeypatch.setattr(chapter_eval_corpus, "_feed_episodes", lambda entry: ("Feed", episodes))

    def fake_chapters(url: str) -> list[PodcastChapter]:
        count = 2 if url.endswith("/3.json") else 4
        return [PodcastChapter(i * 200_000, f"C{i}") for i in range(count)]

    def fake_cues(url: str, kind: str) -> list[TranscriptCue]:
        return [TranscriptCue(i * 10_000, i * 10_000 + 9_000, f"words {i}") for i in range(100)]

    monkeypatch.setattr("quill.core.podcasts.chapters.fetch_and_parse_chapters", fake_chapters)
    monkeypatch.setattr("quill.core.podcasts.transcripts.fetch_transcript_cues", fake_cues)

    log = io.StringIO()
    reports = chapter_eval_corpus.build(
        [chapter_eval_corpus.FeedEntry("My Show", "https://example.test/feed")],
        tmp_path,
        per_feed=3,
        log=log,
    )
    assert reports[0].kept == 2
    assert reports[0].with_both == 3
    assert "too few chapters: 1" in reports[0].notes
    corpus = load_corpus(tmp_path)
    assert [c.episode_title for c in corpus.cases] == ["Episode 4", "Episode 5"]
    assert corpus.cases[0].duration_ms == 1_200_000
    assert corpus.cases[0].feed_url == "https://example.test/feed"


def test_feed_list_reads_only_https_rows(tmp_path: Path) -> None:
    path = tmp_path / "feeds.json"
    path.write_text(
        json.dumps({
            "feeds": [
                {"show": "A", "feed_url": "https://a.test/feed"},
                {"show": "B", "feed_url": "http://b.test/feed"},
                {"show": "C"},
            ]
        }),
        encoding="utf-8",
    )
    assert [f.show for f in chapter_eval_corpus.read_feed_list(path)] == ["A"]


def test_committed_feed_list_is_well_formed() -> None:
    feeds = chapter_eval_corpus.read_feed_list(chapter_eval_corpus.DEFAULT_FEEDS)
    assert 8 <= len(feeds) <= 15
    assert len({f.feed_url for f in feeds}) == len(feeds)
    assert all(f.show for f in feeds)


def test_case_paths_are_safe_slugs(tmp_path: Path) -> None:
    path = chapter_eval_corpus.case_path(tmp_path, "Show: ../../etc", "Ep #1 / ..", "guid")
    assert path.parent.parent == tmp_path
    assert ".." not in path.relative_to(tmp_path).as_posix()
