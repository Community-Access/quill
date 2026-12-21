"""#2200 PR 5: audition -- three minutes of every track as its own billable job.

ffmpeg is replaced by a fake runner that writes the sample the argv names, and
Auphonic by the shared fake (tests/unit/core/auphonic_fake.py): no ffmpeg, no
network, no account, nothing uploaded. The audition's request shapes are
UNVERIFIED against a live account.
"""

# ruff: noqa: F811 -- the shared fixture is imported, then named as a parameter

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pytest

from quill.core.publish import auphonic_audition as aud
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_run import FAILED, NOT_SENT, SAVED, STOPPED, Runner
from quill.core.publish.auphonic_tracks import MasterSettings, MultitrackPlan, TrackPlan
from tests.unit.core.auphonic_fake import (  # noqa: F401
    FakeAuphonic,
    auphonic_fake,
    sync_statistics,
)


@dataclass
class _Done:
    returncode: int = 0
    stderr: str = ""


class _Ffmpeg:
    """A stand-in for the ffmpeg runner: writes the output file the argv names."""

    def __init__(self, *, fail_on: str = "", empty: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.fail_on = fail_on
        self.empty = empty

    def __call__(self, argv: list[str]) -> _Done:
        self.calls.append(argv)
        source = argv[argv.index("-i") + 1]
        if self.fail_on and self.fail_on in source:
            return _Done(1, "Invalid data found when processing input")
        Path(argv[-1]).write_bytes(b"" if self.empty else b"RIFF-sample")
        return _Done()


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 16)
        out.append(path)
    return out


def _runner(tmp_path: Path, **kwargs: object) -> Runner:
    return Runner(
        "tok",
        tmp_path / "pending.json",
        sleep=lambda _s: None,
        poll_seconds=1.0,
        **kwargs,  # type: ignore[arg-type]
    )


def _multitrack(files: list[Path], **kwargs: object) -> AuphonicChoices:
    return AuphonicChoices(mode=MULTITRACK, title="Panel", **kwargs)  # type: ignore[arg-type]


# -- the trim ---------------------------------------------------------------------------------


def test_the_trim_is_an_argv_list_that_cuts_the_first_three_minutes() -> None:
    argv = aud.trim_command("ffmpeg.exe", Path('C:/a b/it\'s "x".wav'), Path("out.wav"))
    assert isinstance(argv, list)
    assert argv[0] == "ffmpeg.exe"
    assert argv[argv.index("-t") + 1] == "180"
    assert "-ss" not in argv  # from the start: leading silence and the shared start are kept
    assert argv[argv.index("-i") + 1] == str(Path('C:/a b/it\'s "x".wav'))  # one argument, no shell
    assert argv[-1] == "out.wav"
    assert argv[argv.index("-c:a") + 1] == "pcm_s16le"


def test_every_sample_is_prepared_in_order_before_anything_else(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "b.mp3", "c.flac")
    ffmpeg = _Ffmpeg()
    samples = aud.prepare_samples("ff", files, tmp_path, run=ffmpeg)
    assert [s.name for s in samples] == ["01.wav", "02.wav", "03.wav"]
    assert all(s.exists() for s in samples)
    assert [c[c.index("-i") + 1] for c in ffmpeg.calls] == [str(f) for f in files]


def test_one_failed_sample_removes_every_sample_and_raises(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "bad.wav", "c.wav")
    work = tmp_path / "work"
    work.mkdir()
    with pytest.raises(aud.AuphonicAuditionError, match=r"sample of bad\.wav"):
        aud.prepare_samples("ff", files, work, run=_Ffmpeg(fail_on="bad"))
    assert list(work.iterdir()) == []  # all-or-nothing: not even the first one is left


def test_an_empty_sample_is_a_failure_not_an_upload(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    work = tmp_path / "work"
    work.mkdir()
    with pytest.raises(aud.AuphonicAuditionError, match="no sound to cut"):
        aud.prepare_samples("ff", files, work, run=_Ffmpeg(empty=True))
    assert list(work.iterdir()) == []


def test_ffmpeg_that_cannot_start_is_a_sentence_and_cleans_up(tmp_path: Path) -> None:
    def boom(_argv: list[str]) -> None:
        raise OSError("ffmpeg is missing")

    work = tmp_path / "work"
    work.mkdir()
    with pytest.raises(aud.AuphonicAuditionError, match="ffmpeg is missing"):
        aud.prepare_samples("ff", _files(tmp_path, "a.wav"), work, run=boom)  # type: ignore[arg-type]


def test_stopping_between_samples_removes_the_ones_made(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    work = tmp_path / "work"
    work.mkdir()
    ffmpeg = _Ffmpeg()
    flags = iter([False, True])
    with pytest.raises(aud.AuphonicAuditionError, match="Stopped"):
        aud.prepare_samples("ff", files, work, run=ffmpeg, is_cancelled=lambda: next(flags))
    assert list(work.iterdir()) == []


# -- consent -----------------------------------------------------------------------------------


def test_the_cost_is_never_less_than_the_three_minute_minimum() -> None:
    assert aud.cost_words([40.0], multitrack=False) == (
        "about 3 minutes of your Auphonic credit (Auphonic bills at least three minutes "
        "for any production)"
    )
    assert aud.cost_words([4000.0], multitrack=False) == "about 3 minutes of your Auphonic credit"
    assert aud.cost_words([None], multitrack=False).startswith("about 3 minutes")


def test_a_multitrack_audition_costs_the_longest_sample_not_the_sum() -> None:
    assert aud.sample_seconds([4000.0, 100.0, None, 0]) == [180.0, 100.0, None, None]
    assert aud.cost_words([4000.0, 4000.0, 4000.0], multitrack=True) == (
        "about 3 minutes of your Auphonic credit"
    )


def test_the_consent_names_it_a_separate_billable_job_and_every_track(tmp_path: Path) -> None:
    files = _files(tmp_path, "host.wav", "guest.wav")
    text = aud.consent_text(
        _multitrack(files), files, [600.0, 600.0], account="fake-user", names=["Host", "Guest"]
    )
    assert "separate Auphonic production that is billed on its own" in text
    assert "It is not free" in text
    assert "  1. Host" in text and "  2. Guest" in text
    assert "(fake-user)" in text
    assert "If any one cannot be prepared, nothing is uploaded" in text
    assert "separate step with its own confirmation" in text
    assert "temporary folder" in text


# -- the choices an audition sends ----------------------------------------------------------------


def test_an_audition_asks_for_one_wav_and_nothing_else(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    full = _multitrack(
        files,
        output_format="mp3",
        second_format="flac",
        transcript=True,
        shownotes=True,
        tracks_zip="flac.zip",
        cover="cover.png",
        artist="X",
        album="Y",
        chapters=((0.0, "One"),),
    )
    made = aud.audition_choices(full, [tmp_path / "01.wav", tmp_path / "02.wav"], files)
    assert made.output_format == "wav"
    assert (made.second_format, made.transcript, made.tracks_zip, made.cover) == ("", False, "", "")
    assert made.title == "Panel (audition)"
    assert made.tracks is not None and made.tracks.ids == ["a", "b"]


def test_an_audition_keeps_the_real_tracks_names_order_and_settings(tmp_path: Path) -> None:
    from quill.core.publish.auphonic_tracks import TrackSettings

    files = _files(tmp_path, "a.wav", "b.wav")
    plan = MultitrackPlan(
        (TrackPlan("Voice B", TrackSettings(gain=3)), TrackPlan("Voice A")),
        MasterSettings(loudness_target=-16, normalize=True),
    )
    made = aud.audition_choices(
        _multitrack(files, tracks=plan), [Path("1.wav"), Path("2.wav")], files
    )
    assert made.tracks is plan


# -- a full run against the fake -----------------------------------------------------------------


def test_a_single_audition_is_its_own_production_and_saves_one_wav(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    (source,) = _files(tmp_path, "talk.mp3")
    out = tmp_path / "out"
    outcome = aud.run_audition(
        _runner(tmp_path), AuphonicChoices(), [source], out, ffmpeg="ff", run=_Ffmpeg()
    )
    assert outcome.state == SAVED
    assert [p.suffix for p in outcome.files] == [".wav"]
    assert outcome.files[0].parent.parent == out
    (production,) = auphonic_fake.productions.values()
    assert production.body["metadata"] == {"title": "talk (audition)"}
    assert production.body["output_files"] == [{"format": "wav"}]
    assert production.uploads == ["input_file"] and production.started
    assert len(auphonic_fake.posts("/productions.json")) == 1  # one production, only the sample


def test_a_multitrack_audition_uploads_every_samples_under_its_track_name(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "host.wav", "guest.wav", "music.wav")
    outcome = aud.run_audition(
        _runner(tmp_path),
        _multitrack(files),
        files,
        tmp_path / "out",
        ffmpeg="ff",
        run=_Ffmpeg(),
    )
    assert outcome.state == SAVED
    (production,) = auphonic_fake.productions.values()
    assert production.uploads == ["host", "guest", "music"]
    assert production.body["metadata"] == {"title": "Panel (audition)"}
    assert production.body["is_multitrack"] is True
    assert [e["id"] for e in production.body["multi_input_files"]] == ["host", "guest", "music"]


def test_what_was_uploaded_is_the_sample_and_the_temp_samples_are_gone_after(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    work = tmp_path / "work"
    work.mkdir()
    aud.run_audition(
        _runner(tmp_path),
        _multitrack(files),
        files,
        tmp_path / "out",
        ffmpeg="ff",
        work_dir=work,
        run=_Ffmpeg(),
    )
    uploaded = b"".join(r.body or b"" for r in auphonic_fake.posts("/upload.json"))
    assert uploaded.count(b"RIFF-sample") == 2  # the cut samples, never the 16-byte originals
    assert b"xxxxxxxx" not in uploaded
    assert list(work.iterdir()) == []  # the temporary folder is removed


def test_a_failed_sample_means_no_account_request_at_all(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "a.wav", "bad.wav")
    work = tmp_path / "work"
    work.mkdir()
    outcome = aud.run_audition(
        _runner(tmp_path),
        _multitrack(files),
        files,
        tmp_path / "out",
        ffmpeg="ff",
        work_dir=work,
        run=_Ffmpeg(fail_on="bad"),
    )
    assert outcome.state == NOT_SENT
    assert "Nothing was uploaded, so nothing was used." in outcome.message
    assert auphonic_fake.requests == []  # not even a create: zero uploads, zero production
    assert list(work.iterdir()) == []


def test_stopping_while_preparing_is_a_stop_not_a_failure(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    outcome = aud.run_audition(
        Runner("tok", tmp_path / "p.json", is_cancelled=lambda: True),
        _multitrack(files),
        files,
        tmp_path / "out",
        ffmpeg="ff",
        run=_Ffmpeg(),
    )
    assert outcome.state == STOPPED
    assert "Nothing was uploaded" in outcome.message
    assert auphonic_fake.requests == []


def test_too_little_credit_stops_the_audition_before_any_upload(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.credits = 0.01  # well under the three-minute minimum
    (source,) = _files(tmp_path, "talk.wav")
    outcome = aud.run_audition(
        _runner(tmp_path, check_credits=True, measure=lambda _p: 180.0),
        AuphonicChoices(),
        [source],
        tmp_path / "out",
        ffmpeg="ff",
        run=_Ffmpeg(),
    )
    assert outcome.state == NOT_SENT and outcome.out_of_credit
    assert auphonic_fake.posts("/productions.json") == []


def test_the_credit_check_looks_at_the_sample_not_the_whole_file(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.credits = 0.06  # 3.6 minutes: enough for a sample, not for a 4-hour file
    (source,) = _files(tmp_path, "long.wav")
    seen: list[Path] = []

    def measure(path: Path) -> float:
        seen.append(path)
        return 180.0 if path.name == "01.wav" else 14400.0

    outcome = aud.run_audition(
        _runner(tmp_path, check_credits=True, measure=measure),
        AuphonicChoices(),
        [source],
        tmp_path / "out",
        ffmpeg="ff",
        run=_Ffmpeg(),
    )
    assert outcome.state == SAVED
    assert [p.name for p in seen] == ["01.wav"]


def test_a_multitrack_audition_reports_the_same_timing_words_as_a_production(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.statistics = sync_statistics({"a": ("reference", None), "b": ("synced", 1.5)})
    files = _files(tmp_path, "a.wav", "b.wav")
    outcome = aud.run_audition(
        _runner(tmp_path), _multitrack(files), files, tmp_path / "out", ffmpeg="ff", run=_Ffmpeg()
    )
    assert "Auphonic lined up the tracks. It shifted b by 1.5 seconds." in outcome.message
    assert "a was the reference and did not move." in outcome.message


def test_a_started_audition_is_recorded_in_history_as_its_own_job(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    from quill.core.publish.auphonic_history import load_history

    history = tmp_path / "history.json"
    (source,) = _files(tmp_path, "talk.wav")
    aud.run_audition(
        _runner(tmp_path, history=history),
        AuphonicChoices(),
        [source],
        tmp_path / "out",
        ffmpeg="ff",
        run=_Ffmpeg(),
    )
    entries = load_history(history)
    assert [e.title for e in entries] == ["talk (audition)"]
    assert entries[0].uuid == next(iter(auphonic_fake.productions))


def test_an_audition_the_service_refuses_is_a_failure_with_the_reason(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.fail("POST", r"/productions\.json", 400, "Bad preset.")
    (source,) = _files(tmp_path, "talk.wav")
    outcome = aud.run_audition(
        _runner(tmp_path), AuphonicChoices(), [source], tmp_path / "out", ffmpeg="ff", run=_Ffmpeg()
    )
    assert outcome.state == FAILED and "Bad preset." in outcome.message
    assert not os.path.exists(tmp_path / "out") or list((tmp_path / "out").rglob("*.wav")) == []


def test_seek_target_never_leaves_the_audition() -> None:
    from quill.core.publish.auphonic_audition import clock_words, seek_target

    assert seek_target(4_000, 180_000, -10_000) == 0
    assert seek_target(175_000, 180_000, 10_000) == 180_000
    assert seek_target(30_000, 0, 10_000) == 40_000  # length not known yet: no clamp
    assert clock_words(65_000) == "1:05" and clock_words(3_725_000) == "1:02:05"
