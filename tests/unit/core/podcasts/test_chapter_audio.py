"""Chapter audio and chapter transcripts (Podcast PR 6), with ffmpeg and the engine faked."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts import chapter_audio as ca
from quill.core.podcasts.transcripts import TranscriptCue


class _Runner:
    """Records command lines; writes the last argument as an empty file, like ffmpeg."""

    def __init__(self, returncode: int = 0) -> None:
        self.calls: list[list[str]] = []
        self.returncode = returncode

    def __call__(self, args, timeout_seconds=0):  # noqa: ANN001
        self.calls.append(list(args))
        if self.returncode == 0:
            Path(args[-1]).write_bytes(b"x")
        return SimpleNamespace(returncode=self.returncode, stderr="boom", stdout="")


def test_file_names_follow_the_pattern_and_are_safe_for_windows() -> None:
    name = ca.chapter_file_name(
        ca.DEFAULT_PATTERN, podcast="The Daily", episode="Ep: 1?", chapter="A/B", ext="mp3"
    )
    assert name == "The Daily - Ep 1 - A B.mp3"
    assert ca.chapter_file_name(
        "{chapter}", podcast="p", episode="e", chapter="CON", ext=".mp3"
    ) == ("CON_.mp3")
    assert ca.chapter_file_name("{nope}", podcast="p", episode="e", chapter="c", ext="mp3") == (
        "p - e - c.mp3"
    )
    assert (
        len(
            ca.chapter_file_name(
                "{chapter}", podcast="p", episode="e", chapter="x" * 400, ext="mp3"
            )
        )
        <= 125
    )


def test_mp3_is_lame_with_tags_and_original_copies_the_stream() -> None:
    tags = ca.ChapterTags("Pod", "Ep", "Mail", 2, 5)
    mp3 = ca.cut_args("ffmpeg", Path("in.mp3"), Path("out.mp3"), 1500, 9000, fmt="mp3", tags=tags)
    assert mp3[mp3.index("-c:a") + 1] == "libmp3lame"
    assert mp3[mp3.index("-ss") + 1] == "1.500" and mp3[mp3.index("-to") + 1] == "9.000"
    assert "title=Mail" in mp3 and "artist=Pod" in mp3 and "album=Ep" in mp3 and "track=2/5" in mp3
    original = ca.cut_args("ffmpeg", Path("in.m4a"), Path("o.m4a"), 0, 0, fmt="original", tags=tags)
    assert original[original.index("-c:a") + 1] == "copy" and "-to" not in original


def test_cut_chapter_runs_ffmpeg_and_reports_failures_in_words(tmp_path: Path) -> None:
    runner = _Runner()
    out = ca.cut_chapter(
        tmp_path / "in.mp3", tmp_path / "sub" / "o.mp3", 0, 1000, ffmpeg="ffmpeg", runner=runner
    )
    assert out.is_file() and runner.calls[0][0] == "ffmpeg"
    with pytest.raises(ca.ChapterAudioError, match="could not cut"):
        ca.cut_chapter(
            tmp_path / "in.mp3", tmp_path / "x.mp3", 0, 1000, ffmpeg="ffmpeg", runner=_Runner(1)
        )


def test_join_lists_the_files_in_order_and_cleans_up(tmp_path: Path) -> None:
    parts = [tmp_path / "a.mp3", tmp_path / "b's.mp3"]
    runner = _Runner()
    out = ca.join_files(parts, tmp_path / "all.mp3", ffmpeg="ffmpeg", runner=runner)
    assert out.is_file()
    args = runner.calls[0]
    assert args[args.index("-f") + 1] == "concat"
    with pytest.raises(ca.ChapterAudioError):
        ca.join_files([], tmp_path / "none.mp3", ffmpeg="ffmpeg", runner=runner)


def test_cues_between_uses_the_chapter_it_starts_in_and_can_rebase() -> None:
    cues = [
        TranscriptCue(0, 900, "a"),
        TranscriptCue(1000, 1900, "b"),
        TranscriptCue(2000, 2900, "c"),
    ]
    assert [c.text for c in ca.cues_between(cues, 1000, 2000)] == ["b"]
    assert [c.text for c in ca.cues_between(cues, 1000, 0)] == ["b", "c"]
    assert ca.cues_between(cues, 1000, 2000, rebase=True)[0].start_ms == 0


def test_transcribing_a_chapter_is_cached_in_episode_time_and_says_its_steps(
    tmp_path: Path,
) -> None:
    steps: list[str] = []
    segments = (
        SimpleNamespace(start_seconds=0.0, end_seconds=2.0, text="Hello there", speaker=""),
        SimpleNamespace(start_seconds=2.0, end_seconds=4.0, text="  ", speaker=""),
    )
    calls: list[Path] = []

    def engine(wav, language=None, output_timestamps=False):  # noqa: ANN001
        calls.append(wav)
        return SimpleNamespace(segments=segments, full_text="Hello there")

    kwargs = {
        "show_id": "show-chapter-test",
        "episode_guid": "guid-chapter-test",
        "progress": steps.append,
        "cancelled": lambda: False,
        "transcriber": engine,
        "ffmpeg": "ffmpeg",
        "runner": _Runner(),
    }
    cues = ca.transcribe_chapter(tmp_path / "in.mp3", 60_000, 120_000, **kwargs)
    assert [(c.start_ms, c.end_ms, c.text) for c in cues] == [(60_000, 62_000, "Hello there")]
    assert steps[0].startswith("Cutting") and steps[-1] == "Transcript ready: 2 words."
    again = ca.transcribe_chapter(tmp_path / "in.mp3", 60_000, 120_000, **kwargs)
    assert [c.text for c in again] == ["Hello there"] and len(calls) == 1


def test_a_cancel_between_steps_stops_and_says_so(tmp_path: Path) -> None:
    with pytest.raises(ca.ChapterAudioError, match="Cancelled"):
        ca.transcribe_chapter(
            tmp_path / "in.mp3",
            0,
            1000,
            show_id="show-cancel-test",
            episode_guid="guid-cancel-test",
            progress=lambda _t: None,
            cancelled=lambda: True,
            transcriber=lambda *a, **k: SimpleNamespace(segments=(), full_text=""),
            ffmpeg="ffmpeg",
            runner=_Runner(),
        )


def test_a_fade_filter_is_applied_and_forces_a_re_encode_in_the_original_format() -> None:
    tags = ca.NO_TAGS
    mp3 = ca.cut_args(
        "f", Path("i.mp3"), Path("o.mp3"), 0, 9000, fmt="mp3", tags=tags, audio_filter="afade=t=in"
    )
    assert mp3[mp3.index("-af") + 1] == "afade=t=in" and "libmp3lame" in mp3
    original = ca.cut_args(
        "f",
        Path("i.m4a"),
        Path("o.m4a"),
        0,
        9000,
        fmt="original",
        tags=tags,
        audio_filter="afade=t=in",
    )
    assert "-af" in original and "copy" not in original
