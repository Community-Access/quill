"""Video through Process with Auphonic, wx-free (#2200, 2026-12-21).

Every run drives :class:`Runner` -- the Converter's real lifecycle -- through the
real client against :mod:`tests.unit.core.auphonic_fake`. No network, no
account, no token and no real video: a "video" here is a file with a video
ending, and the large one is mostly a hole.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.publish import auphonic_video
from quill.core.publish.auphonic_history import load_history
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    AuphonicChoices,
    PendingProduction,
    check_inputs,
    confirmation_text,
    load_pending,
    problem,
    production_body,
)
from quill.core.publish.auphonic_run import NOT_SENT, SAVED, STOPPED, WAITING, Runner
from quill.core.publish.auphonic_video import VIDEO, VIDEO_FORMAT, VideoInput
from tests.unit.core.auphonic_fake import KEPT_BODY_BYTES, FakeAuphonic

MIB = 1024 * 1024


def _file(folder: Path, name: str, size: int = 8) -> Path:
    """*name* of *size* bytes without writing them: one byte at the end."""
    path = folder / name
    with path.open("wb") as handle:
        handle.seek(size - 1)
        handle.write(b"\0")
    return path


def _choices(*videos: Path, seconds: float | None = 600.0, **kwargs: object) -> AuphonicChoices:
    found = tuple(VideoInput(path, path.stat().st_size, seconds) for path in videos)
    return AuphonicChoices(videos=found, **kwargs)  # type: ignore[arg-type]


def _runner(tmp_path: Path, **kwargs: object) -> Runner:
    return Runner(
        "tok",
        tmp_path / "pending.json",
        sleep=lambda _s: None,
        poll_seconds=1.0,
        history=tmp_path / "history.json",
        **kwargs,  # type: ignore[arg-type]
    )


# -- which files -------------------------------------------------------------------


def test_a_video_is_eligible_only_where_videos_are_sent(tmp_path: Path) -> None:
    film, old, talk = (_file(tmp_path, name) for name in ("film.mp4", "old.wmv", "talk.wav"))
    eligible, skipped = check_inputs([film, old, talk], videos=True)
    assert eligible == [film, talk]
    assert [(s.path, s.reason) for s in skipped] == [
        (old, "this does not send .wmv video; convert it to MP4 first")
    ]
    # A multitrack track (the default) is a sound file, and the words say so:
    # "this sends sound only" is gone.
    eligible, skipped = check_inputs([film, talk])
    assert eligible == [talk]
    assert skipped[0].reason == "it is a video file, and only sound files can be tracks"


def test_a_file_over_the_limit_is_refused_with_both_sizes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(auphonic_video, "UPLOAD_LIMIT_BYTES", 2 * MIB)
    big, small = _file(tmp_path, "big.mp4", 3 * MIB), _file(tmp_path, "small.mp4", MIB)
    eligible, skipped = check_inputs([big, small], videos=True)
    assert eligible == [small]
    assert skipped[0].reason == (
        "it is 3 MB, and Quill Converter sends at most 2 MB in one upload "
        "(File, Preferences changes that limit)"
    )


def test_the_limit_is_quills_own_eight_gigabytes() -> None:
    assert auphonic_video.UPLOAD_LIMIT_BYTES == 8 * 1024**3
    assert auphonic_video.too_large(8 * 1024**3) == ""
    assert "8.0 GB" in auphonic_video.too_large(8 * 1024**3 + 1)


def test_multitrack_takes_sound_only_and_video_output_takes_video_only(tmp_path: Path) -> None:
    film, talk = _file(tmp_path, "film.mp4"), _file(tmp_path, "talk.wav")
    both = [film, talk]
    reason = problem(_choices(film, mode=MULTITRACK, title="Panel"), both)
    assert "takes sound files only" in reason and "film.mp4 is a video" in reason
    # A video added in the track editor is not in the probed list: its ending decides.
    assert "film.mp4 is a video" in problem(
        AuphonicChoices(mode=MULTITRACK, title="Panel", track_files=(talk, film)), [talk]
    )
    reason = problem(_choices(film, output_format=VIDEO_FORMAT), both)
    assert "needs every file to be a video" in reason and "talk.wav is a sound file" in reason
    assert problem(_choices(film, output_format=VIDEO_FORMAT), [film]) == ""
    assert problem(_choices(film), both) == ""  # a mixed batch, each as itself
    # With no video queued the video output is not a format at all.
    assert problem(AuphonicChoices(output_format=VIDEO_FORMAT), [talk]) != ""


def test_only_the_format_name_is_sent_for_a_video_output(tmp_path: Path) -> None:
    film = _file(tmp_path, "film.mp4")
    body = production_body(_choices(film, output_format=VIDEO_FORMAT), title="Film")
    assert body["output_files"] == [{"format": "video"}]  # no guessed ending or bit rate
    assert "output_files" not in production_body(_choices(film), title="Film")


def test_the_video_row_is_offered_only_with_a_video_queued(tmp_path: Path) -> None:
    film = _file(tmp_path, "film.mp4")
    keys = [key for key, _label in auphonic_video.format_rows(())]
    assert keys == ["", "mp3", "aac", "aac-mp4", "opus", "flac", "wav", "wav-24bit"]
    rows = auphonic_video.format_rows((VideoInput(film),))
    assert rows[-1] == (VIDEO_FORMAT, "Video, with the processed sound")
    assert auphonic_video.list_names((VideoInput(film),), [film, tmp_path / "a.wav"]) == [
        "film.mp4 (video)",
        "a.wav",
    ]


# -- the consent ---------------------------------------------------------------------


def test_the_confirmation_says_the_video_its_size_its_credit_and_who_keeps_it(
    tmp_path: Path,
) -> None:
    film, talk = _file(tmp_path, "film.mp4", 5 * MIB), _file(tmp_path, "talk.wav")
    text = confirmation_text(_choices(film, seconds=2520.0), [film, talk], [], tmp_path / "out")
    assert "Video: 1 of these files is a video." in text
    assert "The whole video file is uploaded, the picture as well as the sound" in text
    assert "film.mp4: 5 MB to upload, at least 42 minutes of Auphonic credit." in text
    assert "Auphonic's own terms decide how long it keeps the video." in text
    assert "up to the preset" in text  # what comes back, when no format is chosen
    assert "no existing file is replaced" in text
    # A sound-only batch reads exactly as it did.
    assert "Video" not in confirmation_text(AuphonicChoices(), [talk], [], tmp_path / "out")


def test_the_credit_words_never_promise_less_than_the_minimum(tmp_path: Path) -> None:
    assert auphonic_video.credit_words(20.0) == "at least 3 minutes of Auphonic credit"
    assert auphonic_video.credit_words(601.0) == "at least 11 minutes of Auphonic credit"
    unknown = auphonic_video.credit_words(None)
    assert "at least 3 minutes" in unknown and "could not be read" in unknown
    one, two = _file(tmp_path, "one.mp4", 2 * MIB), _file(tmp_path, "two.mov", 3 * MIB)
    text = confirmation_text(
        _choices(one, two, seconds=None, output_format=VIDEO_FORMAT), [one, two], [], tmp_path
    )
    assert "Video: 2 of these files are videos." in text
    assert "Video to upload in all: 5 MB." in text
    assert "Each video comes back as a video with the processed sound in it." in text
    sound = confirmation_text(_choices(one, output_format="mp3"), [one], [], tmp_path)
    assert "Only sound comes back" in sound and "not returned" in sound


def test_sizes_are_said_in_units_a_person_can_weigh() -> None:
    words = auphonic_video.size_words
    assert words(512) == "512 bytes" and words(2048) == "2 KB"
    assert words(340 * MIB) == "340 MB" and words(1288490188) == "1.2 GB"


# -- the run -------------------------------------------------------------------------


def test_a_large_video_is_streamed_whole_and_its_video_is_saved(
    tmp_path: Path, auphonic_fake: FakeAuphonic, monkeypatch
) -> None:
    size = 48 * MIB
    film = _file(tmp_path, "film.mp4", size)

    def never(_self: Path) -> bytes:
        raise AssertionError("the upload must be streamed, not read into memory")

    monkeypatch.setattr(Path, "read_bytes", never)
    said: list[str] = []
    runner = _runner(tmp_path, on_progress=lambda text, _f: said.append(text))
    result = runner.send(_choices(film, output_format=VIDEO_FORMAT), [film], tmp_path / "out")
    outcome = result.outcomes[0]
    assert outcome.state == SAVED, outcome.message
    (upload,) = auphonic_fake.posts("/upload.json")
    assert upload.size > size  # the whole file went, plus the form's few lines
    assert len(upload.body or b"") <= KEPT_BODY_BYTES
    assert 0 < auphonic_fake.largest_read <= 64 * 1024  # a block at a time
    production = auphonic_fake.productions["Fake1"]
    assert production.uploads == ["input_file"] and production.filenames == ["film.mp4"]
    assert production.body["output_files"] == [{"format": "video"}]
    assert [path.name for path in outcome.files] == ["Fake1.mp4"]
    assert outcome.files[0].parent == tmp_path / "out" / "film"
    assert any(text.startswith("Uploading film.mp4: ") for text in said)
    assert film.stat().st_size == size  # the original is untouched


def test_a_video_result_never_replaces_a_file_already_there(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film = _file(tmp_path, "film.mp4")
    folder = tmp_path / "out" / "film"
    folder.mkdir(parents=True)
    (folder / "Fake1.mp4").write_bytes(b"mine")
    outcome = (
        _runner(tmp_path)
        .send(_choices(film, output_format=VIDEO_FORMAT), [film], tmp_path / "out")
        .outcomes[0]
    )
    assert [path.name for path in outcome.files] == ["Fake1 (2).mp4"]
    assert (folder / "Fake1.mp4").read_bytes() == b"mine"
    assert (folder / "Fake1 (2).mp4").read_bytes() == b"fake-video-bytes"


def test_a_preset_that_makes_video_returns_it_and_a_sound_one_returns_sound(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film = _file(tmp_path, "film.mov")
    # The preset's own outputs: sound only, so the sound is what is saved.
    outcome = _runner(tmp_path).send(_choices(film), [film], tmp_path / "out").outcomes[0]
    assert [path.name for path in outcome.files] == ["Fake1.mp3"]
    auphonic_fake.preset_video = True
    outcome = _runner(tmp_path).send(_choices(film), [film], tmp_path / "out").outcomes[0]
    assert sorted(path.name for path in outcome.files) == ["Fake2.mov", "Fake2.mp3"]
    assert outcome.left_out == 0


def test_a_sound_production_still_leaves_a_video_result_out(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    talk = _file(tmp_path, "talk.mp4")  # an MP4 with no picture: sound, by the probe
    auphonic_fake.preset_video = True
    outcome = _runner(tmp_path).send(AuphonicChoices(), [talk], tmp_path / "out").outcomes[0]
    assert [path.name for path in outcome.files] == ["Fake1.mp3"]
    assert outcome.left_out == 1 and "was not downloaded" in outcome.message


def test_stopping_mid_upload_starts_nothing_and_leaves_nothing_waiting(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film = _file(tmp_path, "film.mp4", 8 * MIB)
    stop: list[bool] = []

    def on_progress(text: str, _fraction: float) -> None:
        if text.startswith("Uploading film.mp4: 2"):  # part of the way up
            stop.append(True)

    runner = _runner(tmp_path, on_progress=on_progress, is_cancelled=lambda: bool(stop))
    outcome = runner.send(_choices(film), [film], tmp_path / "out").outcomes[0]
    assert outcome.state == STOPPED
    assert "Stopped while uploading film.mp4" in outcome.message
    assert "used no credits" in outcome.message
    assert not auphonic_fake.productions["Fake1"].started
    assert auphonic_fake.posts("/start.json") == []
    assert load_pending(tmp_path / "pending.json") == []
    assert not [p for p in (tmp_path / "out").rglob("*") if p.is_file()]  # nothing saved


def test_a_video_production_is_resumed_as_a_video(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film = _file(tmp_path, "film.mp4")
    auphonic_fake.processing_polls = 2
    waiting: list[bool] = []

    def on_progress(text: str, _fraction: float) -> None:
        if text.startswith("Auphonic is processing"):
            waiting.append(True)

    first = _runner(tmp_path, on_progress=on_progress, is_cancelled=lambda: bool(waiting))
    choices = _choices(film, output_format=VIDEO_FORMAT)
    outcome = first.send(choices, [film], tmp_path / "out").outcomes[0]
    assert outcome.state == WAITING
    (record,) = load_pending(tmp_path / "pending.json")
    assert record.kind == VIDEO and "video production of 1 file" in record.describe()
    # The app closed; later, Auphonic Work Waiting resumes from the file alone.
    outcome = _runner(tmp_path).resume(load_pending(tmp_path / "pending.json")).outcomes[0]
    assert outcome.state == SAVED and [p.name for p in outcome.files] == ["Fake1.mp4"]
    assert load_pending(tmp_path / "pending.json") == []
    assert len(auphonic_fake.posts("/upload.json")) == 1  # resumed, never sent twice


def test_pending_work_written_before_video_reads_as_sound(tmp_path: Path) -> None:
    from quill.core.storage import write_json_atomic

    store = tmp_path / "pending.json"
    row = {"uuid": "U1", "mode": "separate", "title": "Talk", "inputs": ["talk.wav"]}
    write_json_atomic(store, {"schema": 1, "pending": [row, {**row, "uuid": "U2", "kind": "x"}]})
    assert [record.kind for record in load_pending(store)] == ["audio", "audio"]
    assert PendingProduction("U", "separate", "T", [], "", "").kind == "audio"


def test_the_history_says_which_productions_were_videos(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film, talk = _file(tmp_path, "film.mp4"), _file(tmp_path, "talk.wav")
    _runner(tmp_path).send(_choices(film), [film, talk], tmp_path / "out")
    newest, older = load_history(tmp_path / "history.json")
    assert (older.title, older.kind) == ("film", "video")
    assert (newest.title, newest.kind) == ("talk", "audio")
    assert older.describe().startswith("film: video, results saved")
    assert older.details().startswith("Video production: film")
    assert "video" not in newest.describe()
    assert older.as_pending().kind == VIDEO  # Download Again fetches the video too


def test_a_file_that_grew_past_the_limit_is_stopped_before_any_request(
    tmp_path: Path, auphonic_fake: FakeAuphonic, monkeypatch
) -> None:
    film = _file(tmp_path, "film.mp4", 3 * MIB)
    choices = _choices(film)
    monkeypatch.setattr(auphonic_video, "UPLOAD_LIMIT_BYTES", 2 * MIB)
    outcome = _runner(tmp_path).send(choices, [film], tmp_path / "out").outcomes[0]
    assert outcome.state == NOT_SENT
    assert "film.mp4 was not uploaded: it is 3 MB" in outcome.message
    assert "Nothing was uploaded" in outcome.message and "QUILL-" not in outcome.message
    assert auphonic_fake.requests == []
    assert auphonic_video.size_refusal([tmp_path / "gone.mp4"]) == ""


def test_the_credit_gate_measures_a_video_before_uploading_it(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    film = _file(tmp_path, "film.mp4")
    auphonic_fake.credits = 0.5
    runner = _runner(tmp_path, check_credits=True, measure=lambda _path: 7200.0)
    outcome = runner.send(_choices(film), [film], tmp_path / "out").outcomes[0]
    assert outcome.state == NOT_SENT and "120 minutes" in outcome.message
    assert auphonic_fake.posts() == []  # the balance was read; nothing was sent
