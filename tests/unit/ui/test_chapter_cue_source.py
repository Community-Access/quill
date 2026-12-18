"""One transcript per episode, fetched or made at most once.

Three tiers read the same words -- the show-note anchors, the lexical
segmentation, and the fetch that feeds it -- so the thing worth testing is that
they share, and that the expensive ways of getting a transcript stay behind the
budget that authorises them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.podcasts.chapter_inference import TimedCue
from quill.core.podcasts.inference_budget import for_budget
from quill.ui.podcasts import chapter_cues as ui

_VTT = """WEBVTT

00:00:00.000 --> 00:00:05.000
welcome to the programme

00:10:00.000 --> 00:10:05.000
and now the interview
"""


def _evidence() -> dict[str, Any]:
    return {"cohesion_margin": 0.0, "examined": {}}


def test_the_timed_cache_is_what_chapters_read(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda _s, _g: _VTT
    )
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript", lambda _s, _g: "flat words"
    )
    cues_for = ui._cue_source(None, None, "s", "g", for_budget("thorough"), _evidence(), False)
    cues = cues_for(allow_fetch=False)
    assert [cue.start_ms for cue in cues] == [0, 600_000]


def test_a_transcript_whose_timings_were_dropped_is_no_use_here(monkeypatch: Any) -> None:
    """The bug this cache exists to fix: flat text cannot be segmented."""
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda _s, _g: ""
    )
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript",
        lambda _s, _g: "welcome to the programme and now the interview",
    )
    cues_for = ui._cue_source(None, None, "s", "g", for_budget("thorough"), _evidence(), False)
    assert cues_for(allow_fetch=False) == []


def test_one_fetch_serves_every_tier(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda _s, _g: ""
    )
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript", lambda _s, _g: "")
    fetches: list[str] = []

    def _fetch(_show: Any, _episode: Any, _show_id: str, _guid: str, _safe: bool) -> list[TimedCue]:
        fetches.append("fetch")
        return [TimedCue(0, "one"), TimedCue(600_000, "two")]

    monkeypatch.setattr(ui, "_fetch_cues", _fetch)
    evidence = _evidence()
    cues_for = ui._cue_source(None, object(), "s", "g", for_budget("thorough"), evidence, False)
    assert len(cues_for(allow_fetch=True)) == 2
    assert len(cues_for(allow_fetch=True)) == 2
    assert len(cues_for(allow_fetch=False)) == 2
    assert fetches == ["fetch"]
    assert evidence["transcript"]["fetched"] is True


def test_a_tier_that_may_not_fetch_does_not(monkeypatch: Any) -> None:
    """Tier 3 is 'a transcript already here'. If it fetched, tier 3b could never run."""
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda _s, _g: ""
    )
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript", lambda _s, _g: "")

    def _never(*_args: object, **_kwargs: object) -> list[TimedCue]:
        raise AssertionError("tier 3 must not fetch")

    monkeypatch.setattr(ui, "_fetch_cues", _never)
    cues_for = ui._cue_source(None, object(), "s", "g", for_budget("thorough"), _evidence(), False)
    assert cues_for(allow_fetch=False) == []


def test_thorough_never_transcribes_and_deep_does(monkeypatch: Any, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda _s, _g: ""
    )
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript", lambda _s, _g: "")
    monkeypatch.setattr(ui, "_fetch_cues", lambda *_a, **_k: [])
    made: list[str] = []

    def _transcribe(
        _path: Path | None, _show: str, _guid: str, _progress: object
    ) -> list[TimedCue]:
        made.append("transcribe")
        return [TimedCue(0, "one"), TimedCue(600_000, "two")]

    monkeypatch.setattr(ui, "_transcribe_cues", _transcribe)
    audio = tmp_path / "episode.mp3"
    audio.write_bytes(b"x")

    thorough = ui._cue_source(
        None,
        object(),
        "s",
        "g",
        for_budget("thorough"),
        _evidence(),
        False,
        audio_path=audio,
    )
    assert thorough(allow_fetch=True) == []
    assert made == []

    evidence = _evidence()
    deep = ui._cue_source(
        None, object(), "s", "g", for_budget("deep"), evidence, False, audio_path=audio
    )
    assert len(deep(allow_fetch=True)) == 2
    assert made == ["transcribe"]
    assert evidence["transcript"]["transcribed"] is True


def test_the_report_says_how_the_transcript_was_obtained() -> None:
    evidence = _evidence()
    cues = [TimedCue(0, "one"), TimedCue(600_000, "two")]
    ui._segment_cues(cues, for_budget("thorough"), 3_600_000, evidence)
    assert "transcript lines" in evidence["examined"]["transcript"]
    assert "fetched" not in evidence["examined"]["transcript"]

    evidence = _evidence()
    evidence["transcript"] = {"cues": cues, "fetched": True}
    ui._segment_cues(cues, for_budget("thorough"), 3_600_000, evidence)
    assert evidence["examined"]["transcript"].endswith(", fetched")

    evidence = _evidence()
    evidence["transcript"] = {"cues": cues, "transcribed": True}
    ui._segment_cues(cues, for_budget("thorough"), 3_600_000, evidence)
    assert evidence["examined"]["transcript"].endswith(", transcribed on this machine")


def test_deep_chapter_run_does_not_repeat_an_empty_transcription(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.ui.podcasts import chapter_inference_ui

    monkeypatch.setattr(chapter_inference_ui, "_cached_answer", lambda *_args: None)
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda *_: "")
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript", lambda *_: "")
    transcribe = Mock(return_value=[])
    monkeypatch.setattr(ui, "_transcribe_cues", transcribe)
    episode = SimpleNamespace(description="Topics for this week", transcript_url="")
    for attempt in (1, 2):
        chapter_inference_ui.infer_chapters(
            "s", "g", episode=episode, audio_path=None, total_ms=600_000, budget=for_budget("deep")
        )
        # No reuse across explicit runs. Within each run every tier shares the miss.
        assert transcribe.call_count == attempt


def test_failed_published_transcript_is_tried_once_even_after_a_cache_miss(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.core.podcasts import transcripts
    from quill.ui.podcasts import chapter_inference_ui

    monkeypatch.setattr(chapter_inference_ui, "_cached_answer", lambda *_args: None)
    monkeypatch.setattr(transcripts, "load_cached_transcript_vtt", lambda *_: "")
    monkeypatch.setattr(transcripts, "load_cached_transcript", lambda *_: "")
    fetch = Mock(side_effect=transcripts.TranscriptError("unavailable"))
    monkeypatch.setattr(transcripts, "fetch_transcript_cues", fetch)
    episode = SimpleNamespace(description="Topics", transcript_url="https://example.invalid/t.vtt")
    chapter_inference_ui.infer_chapters(
        "s", "g", episode=episode, audio_path=None, total_ms=600_000, budget=for_budget("thorough")
    )
    fetch.assert_called_once()
    # No description means the cache-only tier runs before the permitted fetch.
    episode.description = ""
    chapter_inference_ui.infer_chapters(
        "s", "g", episode=episode, audio_path=None, total_ms=600_000, budget=for_budget("thorough")
    )
    assert fetch.call_count == 2


def test_find_chapters_uses_the_pause_in_a_cached_transcript(monkeypatch: Any) -> None:
    """Run the Cast command, including tier selection and the cache write."""
    import json
    from types import SimpleNamespace

    from quill.ui.podcasts import chapter_inference_ui as command

    rows = []
    for i in range(240):
        # The topic changes just before the pause. The finder should choose
        # the pause, even though the vocabulary alone would cut earlier.
        words = "bees hive honey queen" if i < 119 else "soil clay drainage lime"
        rows.append({"start": i * 5, "end": i * 5 + (2 if i == 119 else 4.8), "text": words})
    timed = json.dumps({"segments": rows})
    monkeypatch.setattr(
        "quill.core.podcasts.transcripts.load_cached_transcript_vtt", lambda *_: timed
    )
    monkeypatch.setattr("quill.core.podcasts.transcripts.load_cached_transcript", lambda *_: "")
    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "")
    monkeypatch.setattr(command, "local_audio_path", lambda *_: None)
    monkeypatch.setattr(command, "_cached_answer", lambda *_: None)
    saved = []

    def save(show_id: str, guid: str, chapters: Any, source: str, **kwargs: Any) -> None:
        saved.append((show_id, guid, [row.start_ms for row in chapters], source))

    monkeypatch.setattr(command, "save_cached_inference", save)
    episode = SimpleNamespace(guid="ep", duration_seconds=1200)
    show = SimpleNamespace(id="show", find_episode=lambda _: episode)
    spoken: list[str] = []
    host = SimpleNamespace(
        _announce=spoken.append,
        _safe_mode=True,
        _podcast_library=SimpleNamespace(find_show=lambda _: show),
        _wx=SimpleNamespace(CallAfter=lambda fn, *args: fn(*args)),
        _task_manager=SimpleNamespace(
            submit=lambda name, work, **kw: kw["on_success"](name, work())
        ),
    )
    command.find_chapters_for_episode(host, show, episode)
    assert saved == [("show", "ep", [0, 600_000], command.SOURCE_TRANSCRIPT)], spoken
    assert len(spoken) == 2
